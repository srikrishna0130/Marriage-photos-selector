"""
Wedding Photo Selector — Flask Backend.

A deliberately small API: sessions, photos (scoped to folders within a session),
category tagging, and JSON / CSV import-export of those tags. Heavyweight
analysis (clustering, blur/face/quality, similarity, sampling) has been
removed; see ROADMAP.md if any of it should come back.
"""

import csv
import io
import json
import logging
import os
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_file
from flask_cors import CORS

from models.database import init_db, get_db, close_db
from models.session import (
    create_session,
    delete_session,
    get_session,
    list_sessions,
    update_session,
    SessionStatus,
)
from models.photo import get_photo
from services.photo_scanner import scan_directory
from services.thumbnail_generator import ThumbnailGenerator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

init_db()
logger.info("Database initialized")

thumbnail_generator = ThumbnailGenerator()

VALID_DECISIONS = {'YES', 'NO', 'MAYBE'}
VALID_SIDES = {'BRIDE', 'GROOM', 'COMMON'}
FILTER_DECISIONS = VALID_DECISIONS | {'UNTAGGED'}
FILTER_SIDES = VALID_SIDES | {'UNSIDED'}
# Legacy: ``category`` originally meant either thing. Tag-file imports may
# still send any of the six values via a single ``category`` field; we
# route side-values into ``side`` when that happens.
LEGACY_CATEGORIES = VALID_DECISIONS | VALID_SIDES


def _parse_multi_filter(name, allowed):
    """Parse a (possibly comma-separated) multi-value filter query param.

    The home-page filter is multi-select: e.g. ``?decision=YES,MAYBE`` asks
    for "Yes OR Maybe". Returns ``(values, error)`` where ``values`` is a
    de-duplicated, order-preserving list of upper-cased tokens (possibly
    empty) and ``error`` is a ready-to-return error response or ``None``.
    An empty / missing / ``all`` value means "no filter on this dimension".

    A single value (no comma) keeps working unchanged, so older callers and
    bookmarked URLs are unaffected.
    """
    raw = request.args.get(name)
    if raw in (None, '', 'all'):
        return [], None

    values = []
    for token in raw.split(','):
        token = token.strip().upper()
        if not token or token == 'ALL':
            continue
        if token not in allowed:
            return None, error_response(
                'VALIDATION_ERROR', f'Invalid {name}: {token}', 400
            )
        if token not in values:
            values.append(token)
    return values, None


def _validated_selection_filters():
    """Read & validate the ``decision`` and ``side`` filter query params.

    Returns ``(decisions, sides, error)`` where ``decisions``/``sides`` are
    lists (empty == unfiltered). On the first validation failure returns
    ``(None, None, error_response)``.
    """
    decisions, error = _parse_multi_filter('decision', FILTER_DECISIONS)
    if error:
        return None, None, error
    sides, error = _parse_multi_filter('side', FILTER_SIDES)
    if error:
        return None, None, error
    return decisions, sides, None


def _as_filter_list(value):
    """Coerce a filter value into a list (back-compat for scalar/None)."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [v for v in value if v]
    return [value]


def _dimension_or_clause(values, column, null_token):
    """Build a single parenthesised OR group for one filter dimension.

    ``values`` is a validated list (e.g. ``['YES', 'MAYBE']``). The special
    ``null_token`` (``UNTAGGED`` / ``UNSIDED``) maps to ``<column> IS NULL``.
    All selected values are OR-ed together. Returns ``(sql, params)`` — the
    SQL is wrapped in parentheses so it composes safely when AND-ed with the
    other dimension or embedded in a ``CASE WHEN`` — or ``(None, [])`` when
    there is nothing to filter.
    """
    if not values:
        return None, []

    ors = []
    params = []
    if null_token in values:
        ors.append(f'{column} IS NULL')

    concrete = [v for v in values if v != null_token]
    if concrete:
        placeholders = ','.join('?' for _ in concrete)
        ors.append(f'{column} IN ({placeholders})')
        params.extend(concrete)

    if not ors:
        return None, []
    return f"({' OR '.join(ors)})", params


def _selection_filter_clauses(decisions, sides, alias='ps'):
    """Translate decision/side filter lists into SQL WHERE clauses.

    Within a dimension the selected values are OR-ed ("Yes OR Maybe"); the
    decision and side groups are then AND-ed together by the caller (which
    joins the returned clauses with ``AND``). Each returned clause is a
    self-contained parenthesised group. Scalars/None are accepted for
    backward compatibility.
    """
    clauses = []
    params = []

    decision_sql, decision_params = _dimension_or_clause(
        _as_filter_list(decisions), f'{alias}.category', 'UNTAGGED'
    )
    if decision_sql:
        clauses.append(decision_sql)
        params.extend(decision_params)

    side_sql, side_params = _dimension_or_clause(
        _as_filter_list(sides), f'{alias}.side', 'UNSIDED'
    )
    if side_sql:
        clauses.append(side_sql)
        params.extend(side_params)

    return clauses, params


@app.teardown_appcontext
def teardown_db(exception=None):
    close_db()


def success_response(data, status_code=200):
    return jsonify({'success': True, 'data': data}), status_code


def error_response(code, message, status_code=400):
    return jsonify({
        'success': False,
        'error': {'code': code, 'message': message},
    }), status_code


def _count_session_photos(session_id: str) -> int:
    """Return the authoritative photo count currently indexed for a session."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM photos WHERE session_id = ?", (session_id,))
    return cursor.fetchone()[0]


def _dedupe_session_photos(session_id: str) -> int:
    """Merge duplicate rows by (folder, filename), preserving existing tags.

    Returns:
        Number of duplicate photo rows removed.
    """
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            LOWER(COALESCE(folder, '')) AS folder_key,
            LOWER(filename) AS filename_key
        FROM photos
        WHERE session_id = ?
        GROUP BY folder_key, filename_key
        HAVING COUNT(*) > 1
        """,
        (session_id,),
    )
    duplicate_keys = cursor.fetchall()
    removed = 0

    for key in duplicate_keys:
        cursor.execute(
            """
            SELECT
                p.id,
                ps.category,
                ps.side,
                ps.reviewed_at
            FROM photos p
            LEFT JOIN photo_selections ps
              ON ps.session_id = p.session_id
             AND ps.photo_id = p.id
            WHERE p.session_id = ?
              AND LOWER(COALESCE(p.folder, '')) = ?
              AND LOWER(p.filename) = ?
            ORDER BY p.id
            """,
            (session_id, key['folder_key'], key['filename_key']),
        )
        rows = cursor.fetchall()
        if len(rows) < 2:
            continue

        # Prefer keeping a row that already has meaningful progress.
        keep_row = rows[0]
        for row in rows:
            if row['category'] is not None or row['side'] is not None:
                keep_row = row
                break
        keep_id = keep_row['id']

        for row in rows:
            drop_id = row['id']
            if drop_id == keep_id:
                continue

            if row['category'] is not None or row['side'] is not None:
                cursor.execute(
                    """
                    INSERT INTO photo_selections (id, session_id, photo_id, category, side, reviewed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(session_id, photo_id) DO UPDATE SET
                        category = COALESCE(photo_selections.category, excluded.category),
                        side = COALESCE(photo_selections.side, excluded.side),
                        reviewed_at = COALESCE(photo_selections.reviewed_at, excluded.reviewed_at)
                    """,
                    (
                        str(uuid.uuid4()),
                        session_id,
                        keep_id,
                        row['category'],
                        row['side'],
                        row['reviewed_at'] or datetime.now().isoformat(),
                    ),
                )

            cursor.execute(
                "DELETE FROM photo_selections WHERE session_id = ? AND photo_id = ?",
                (session_id, drop_id),
            )
            cursor.execute("DELETE FROM photos WHERE id = ?", (drop_id,))
            removed += 1

    if removed > 0:
        cursor.execute(
            "SELECT COUNT(*) FROM photo_selections WHERE session_id = ?",
            (session_id,),
        )
        reviewed_count = cursor.fetchone()[0]
        update_session(session_id, reviewed_count=reviewed_count)

    conn.commit()
    return removed


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy',
        'service': 'wedding-photo-selector-backend',
        'version': '2.0.0',
    }), 200


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    """List all sessions."""
    try:
        status_filter = request.args.get('status')
        limit = request.args.get('limit', default=50, type=int)
        offset = request.args.get('offset', default=0, type=int)

        status = None
        if status_filter and status_filter != 'all':
            try:
                status = SessionStatus(status_filter)
            except ValueError:
                return error_response('VALIDATION_ERROR', f'Invalid status: {status_filter}', 400)

        sessions = list_sessions(status=status, limit=limit, offset=offset)

        conn = get_db()
        cursor = conn.cursor()
        if status:
            cursor.execute("SELECT COUNT(*) FROM sessions WHERE status = ?", (status.value,))
        else:
            cursor.execute("SELECT COUNT(*) FROM sessions")
        total = cursor.fetchone()[0]

        return success_response({
            'sessions': [s.to_dict() for s in sessions],
            'total': total,
        })
    except Exception as e:
        logger.error(f"Error listing sessions: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions', methods=['POST'])
def create_new_session():
    """Create a new session. If auto_scan is true (default), kicks off a
    background scan of the photo directory immediately."""
    try:
        data = request.get_json() or {}

        name = (data.get('name') or '').strip()
        photo_dir = data.get('photo_dir')
        settings = data.get('settings', {})
        auto_scan = data.get('auto_scan', True)

        if not name or not photo_dir:
            return error_response('VALIDATION_ERROR', 'Missing required fields: name, photo_dir', 400)

        for session in list_sessions():
            if session.name.lower() == name.lower():
                return error_response(
                    'DUPLICATE_SESSION',
                    f'A session named "{session.name}" already exists. Please use a different name.',
                    409,
                )

        if not os.path.exists(photo_dir):
            return error_response('VALIDATION_ERROR', f'Photo directory does not exist: {photo_dir}', 400)
        if not os.path.isdir(photo_dir):
            return error_response('VALIDATION_ERROR', f'Path is not a directory: {photo_dir}', 400)

        session = create_session(name, photo_dir, settings)

        if auto_scan:
            import threading

            def run_scan():
                try:
                    update_session(session.id, status=SessionStatus.ANALYZING)
                    scan_directory(session.id, session.photo_dir)
                    deduped = _dedupe_session_photos(session.id)
                    total_photos = _count_session_photos(session.id)
                    update_session(
                        session.id,
                        status=SessionStatus.READY,
                        total_photos=total_photos,
                    )
                    logger.info(
                        f"Scan complete for session {session.id}: {total_photos} photos (deduped {deduped})"
                    )
                except Exception as scan_err:
                    logger.error(f"Background scan failed for {session.id}: {scan_err}", exc_info=True)
                    try:
                        update_session(session.id, status=SessionStatus.READY)
                    except Exception:
                        pass

            threading.Thread(target=run_scan, daemon=True).start()
            return success_response({
                'id': session.id,
                'name': session.name,
                'status': SessionStatus.ANALYZING.value,
                'message': 'Session created. Scanning photos in the background.',
            }, 201)

        return success_response({
            'id': session.id,
            'name': session.name,
            'status': session.status.value,
            'message': f'Session created. POST /api/sessions/{session.id}/scan to populate photos.',
        }, 201)
    except Exception as e:
        logger.error(f"Error creating session: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>', methods=['GET'])
def get_session_details(session_id):
    """Get details for a specific session."""
    try:
        session = get_session(session_id)
        if session is None:
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)
        return success_response(session.to_dict())
    except Exception as e:
        logger.error(f"Error getting session: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session_endpoint(session_id):
    """Delete a session."""
    try:
        if not delete_session(session_id):
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)
        return success_response({'message': 'Session deleted successfully'})
    except Exception as e:
        logger.error(f"Error deleting session: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/scan', methods=['POST'])
def scan_session(session_id):
    """Rescan the session's photo directory (synchronous)."""
    try:
        session = get_session(session_id)
        if session is None:
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)
        if session.status == SessionStatus.ANALYZING:
            return error_response('SESSION_BUSY', 'Session is already being scanned', 409)

        update_session(session_id, status=SessionStatus.ANALYZING)
        try:
            stats = scan_directory(session_id, session.photo_dir)
            _dedupe_session_photos(session_id)
            total_photos = _count_session_photos(session_id)
            update_session(
                session_id,
                status=SessionStatus.READY,
                total_photos=total_photos,
            )
            return success_response({
                'status': 'ready',
                'total_photos': total_photos,
                'scan_statistics': stats.to_dict(),
            })
        except Exception:
            update_session(session_id, status=SessionStatus.READY)
            raise
    except Exception as e:
        logger.error(f"Error scanning session: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/position', methods=['PUT'])
def update_session_position(session_id):
    """Persist the user's current photo index for the session."""
    try:
        session = get_session(session_id)
        if session is None:
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)

        data = request.get_json() or {}
        if 'last_position' not in data:
            return error_response('VALIDATION_ERROR', 'Missing required field: last_position', 400)

        last_position = int(data['last_position'])
        update_session(session_id, last_position=last_position)
        return success_response({'last_position': last_position})
    except Exception as e:
        logger.error(f"Error updating position: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


# ---------------------------------------------------------------------------
# Photos & folders
# ---------------------------------------------------------------------------

@app.route('/api/sessions/<session_id>/photos', methods=['GET'])
def get_session_photos(session_id):
    """List photos in a session, optionally scoped to filter params."""
    try:
        session = get_session(session_id)
        if session is None:
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)

        category = request.args.get('category')
        folder = request.args.get('folder')
        decisions, sides, filter_error = _validated_selection_filters()
        if filter_error:
            return filter_error
        page = request.args.get('page', default=1, type=int)
        per_page = request.args.get('per_page', default=50, type=int)
        offset = (page - 1) * per_page

        conn = get_db()
        cursor = conn.cursor()

        query = """
            SELECT p.*, ps.category, ps.side, ps.reviewed_at
            FROM photos p
            LEFT JOIN photo_selections ps ON p.id = ps.photo_id
            WHERE p.session_id = ?
        """
        params = [session_id]

        if folder is not None and folder != '':
            if folder == '__ROOT__':
                query += " AND (p.folder IS NULL OR p.folder = '')"
            else:
                query += " AND p.folder = ?"
                params.append(folder)

        if category and category != 'all':
            # `category` filter still accepts a side value for convenience
            # so callers can search by either tag dimension. `UNTAGGED`
            # selects photos with no decision *and* no side — matching the
            # `is_reviewed` definition used by /folders.
            if category == 'UNTAGGED':
                query += " AND ps.category IS NULL AND ps.side IS NULL"
            elif category in VALID_SIDES:
                query += " AND ps.side = ?"
                params.append(category)
            else:
                query += " AND ps.category = ?"
                params.append(category)

        filter_clauses, filter_params = _selection_filter_clauses(decisions, sides)
        for clause in filter_clauses:
            query += f" AND {clause}"
        params.extend(filter_params)

        count_query = f"SELECT COUNT(*) FROM ({query}) AS filtered"
        cursor.execute(count_query, params)
        total = cursor.fetchone()[0]

        query += " ORDER BY p.timestamp ASC, p.filename ASC LIMIT ? OFFSET ?"
        params.extend([per_page, offset])
        cursor.execute(query, params)

        photos = []
        for row in cursor.fetchall():
            photos.append({
                'id': row['id'],
                'filename': row['filename'],
                'folder': row['folder'],
                'timestamp': row['timestamp'],
                'thumbnail_url': f"/api/photos/{row['id']}/thumbnail",
                'selection': {
                    'category': row['category'],
                    'side': row['side'],
                    'is_reviewed': row['category'] is not None or row['side'] is not None,
                    'reviewed_at': row['reviewed_at'],
                },
            })

        return success_response({
            'photos': photos,
            'total': total,
            'page': page,
            'per_page': per_page,
        })
    except Exception as e:
        logger.error(f"Error listing photos: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/folders', methods=['GET'])
def get_session_folders(session_id):
    """List source-image folders for a session with per-folder tagging progress.

    Powers the home-page folder browser between session list and photo viewer.
    Query param ``sync=1`` triggers an additive rescan first so newly added
    files/folders under the session root appear without recreating the session.
    """
    try:
        session = get_session(session_id)
        if session is None:
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)

        should_sync = request.args.get('sync') in ('1', 'true', 'TRUE', 'yes', 'YES')
        if should_sync and session.status != SessionStatus.ANALYZING:
            update_session(session_id, status=SessionStatus.ANALYZING)
            try:
                scan_directory(session_id, session.photo_dir)
                _dedupe_session_photos(session_id)
                update_session(
                    session_id,
                    status=SessionStatus.READY,
                    total_photos=_count_session_photos(session_id),
                )
            except Exception:
                update_session(session_id, status=SessionStatus.READY)
                raise

        decisions, sides, filter_error = _validated_selection_filters()
        if filter_error:
            return filter_error
        matching_clauses, matching_params = _selection_filter_clauses(decisions, sides)
        matching_predicate = (
            ' AND '.join(matching_clauses) if matching_clauses else '1 = 1'
        )
        # Facet counts apply only the opposite dimension. This lets a
        # decision filter recalculate the Tags row, and a tag filter
        # recalculate the Decision row, without hiding alternative choices
        # within the row the user is currently editing.
        decision_facet_clauses, decision_facet_params = (
            _selection_filter_clauses([], sides)
        )
        decision_facet_predicate = (
            ' AND '.join(decision_facet_clauses)
            if decision_facet_clauses
            else '1 = 1'
        )
        side_facet_clauses, side_facet_params = _selection_filter_clauses(
            decisions, []
        )
        side_facet_predicate = (
            ' AND '.join(side_facet_clauses)
            if side_facet_clauses
            else '1 = 1'
        )

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            f"""
            WITH contextual_photos AS (
                SELECT
                    COALESCE(NULLIF(p.folder, ''), '__ROOT__') AS folder_key,
                    p.timestamp,
                    ps.category,
                    ps.side,
                    CASE WHEN {matching_predicate} THEN 1 ELSE 0 END AS is_matching,
                    CASE WHEN {decision_facet_predicate} THEN 1 ELSE 0 END
                        AS in_decision_facet,
                    CASE WHEN {side_facet_predicate} THEN 1 ELSE 0 END
                        AS in_side_facet
                FROM photos p
                LEFT JOIN photo_selections ps ON ps.photo_id = p.id
                WHERE p.session_id = ?
            )
            SELECT
                folder_key,
                COUNT(*) AS total,
                SUM(CASE WHEN category IS NOT NULL OR side IS NOT NULL
                    THEN 1 ELSE 0 END) AS reviewed,
                SUM(CASE WHEN category = 'YES'    THEN 1 ELSE 0 END) AS yes_count,
                SUM(CASE WHEN category = 'NO'     THEN 1 ELSE 0 END) AS no_count,
                SUM(CASE WHEN category = 'MAYBE'  THEN 1 ELSE 0 END) AS maybe_count,
                SUM(CASE WHEN side     = 'BRIDE'  THEN 1 ELSE 0 END) AS bride_count,
                SUM(CASE WHEN side     = 'GROOM'  THEN 1 ELSE 0 END) AS groom_count,
                SUM(CASE WHEN side     = 'COMMON' THEN 1 ELSE 0 END) AS common_count,
                SUM(is_matching) AS matching,
                SUM(in_decision_facet) AS decision_all_count,
                SUM(CASE WHEN in_decision_facet = 1 AND category IS NULL
                    THEN 1 ELSE 0 END) AS decision_untagged_count,
                SUM(CASE WHEN in_decision_facet = 1 AND category = 'YES'
                    THEN 1 ELSE 0 END) AS decision_yes_count,
                SUM(CASE WHEN in_decision_facet = 1 AND category = 'NO'
                    THEN 1 ELSE 0 END) AS decision_no_count,
                SUM(CASE WHEN in_decision_facet = 1 AND category = 'MAYBE'
                    THEN 1 ELSE 0 END) AS decision_maybe_count,
                SUM(in_side_facet) AS side_all_count,
                SUM(CASE WHEN in_side_facet = 1 AND side IS NULL
                    THEN 1 ELSE 0 END) AS side_unsided_count,
                SUM(CASE WHEN in_side_facet = 1 AND side = 'BRIDE'
                    THEN 1 ELSE 0 END) AS side_bride_count,
                SUM(CASE WHEN in_side_facet = 1 AND side = 'GROOM'
                    THEN 1 ELSE 0 END) AS side_groom_count,
                SUM(CASE WHEN in_side_facet = 1 AND side = 'COMMON'
                    THEN 1 ELSE 0 END) AS side_common_count,
                MIN(timestamp) AS first_taken,
                MAX(timestamp) AS last_taken
            FROM contextual_photos
            GROUP BY folder_key
            ORDER BY folder_key
            """,
            (
                *matching_params,
                *decision_facet_params,
                *side_facet_params,
                session_id,
            ),
        )

        folders = []
        for row in cursor.fetchall():
            folder_key = row['folder_key']
            folders.append({
                'name': '' if folder_key == '__ROOT__' else folder_key,
                'key': folder_key,
                'total': row['total'] or 0,
                'reviewed': row['reviewed'] or 0,
                'matching': row['matching'] or 0,
                'first_taken': row['first_taken'],
                'last_taken': row['last_taken'],
                'by_category': {
                    'YES':    row['yes_count']    or 0,
                    'NO':     row['no_count']     or 0,
                    'MAYBE':  row['maybe_count']  or 0,
                    'BRIDE':  row['bride_count']  or 0,
                    'GROOM':  row['groom_count']  or 0,
                    'COMMON': row['common_count'] or 0,
                },
                'by_decision': {
                    'ALL':      row['decision_all_count']      or 0,
                    'UNTAGGED': row['decision_untagged_count'] or 0,
                    'YES':      row['decision_yes_count']      or 0,
                    'NO':       row['decision_no_count']       or 0,
                    'MAYBE':    row['decision_maybe_count']    or 0,
                },
                'by_side': {
                    'ALL':     row['side_all_count']     or 0,
                    'UNSIDED': row['side_unsided_count'] or 0,
                    'BRIDE':   row['side_bride_count']   or 0,
                    'GROOM':   row['side_groom_count']   or 0,
                    'COMMON':  row['side_common_count']  or 0,
                },
            })

        total_photos = sum(f['total'] for f in folders)
        total_reviewed = sum(f['reviewed'] for f in folders)
        total_matching = sum(f['matching'] for f in folders)
        summary = {
            'total': total_photos,
            'matching': total_matching,
            'by_decision': {
                key: sum(f['by_decision'][key] for f in folders)
                for key in ('ALL', 'UNTAGGED', 'YES', 'NO', 'MAYBE')
            },
            'by_side': {
                key: sum(f['by_side'][key] for f in folders)
                for key in ('ALL', 'UNSIDED', 'BRIDE', 'GROOM', 'COMMON')
            },
        }
        return success_response({
            'folders': folders,
            'total_photos': total_photos,
            'total_reviewed': total_reviewed,
            'total_matching': total_matching,
            'summary': summary,
        })
    except Exception as e:
        logger.error(f"Error listing folders: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


# ---------------------------------------------------------------------------
# Photo files & category tagging
# ---------------------------------------------------------------------------

@app.route('/api/photos/<photo_id>/thumbnail', methods=['GET'])
def get_photo_thumbnail(photo_id):
    """Serve a cached thumbnail JPEG for the photo."""
    try:
        photo = get_photo(photo_id)
        if photo is None:
            return error_response('NOT_FOUND', f'Photo not found: {photo_id}', 404)
        if not os.path.exists(photo.file_path):
            return error_response('NOT_FOUND', f'Photo file not found: {photo.file_path}', 404)

        thumbnail_path = thumbnail_generator.generate_thumbnail(Path(photo.file_path))
        if thumbnail_path is None or not thumbnail_path.exists():
            return error_response('INTERNAL_ERROR', 'Failed to generate thumbnail', 500)
        return send_file(thumbnail_path, mimetype='image/jpeg', max_age=86400)
    except Exception as e:
        logger.error(f"Error serving thumbnail: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/photos/<photo_id>/full', methods=['GET'])
def get_photo_full(photo_id):
    """Serve the full-resolution photo file."""
    try:
        photo = get_photo(photo_id)
        if photo is None:
            return error_response('NOT_FOUND', f'Photo not found: {photo_id}', 404)
        if not os.path.exists(photo.file_path):
            return error_response('NOT_FOUND', f'Photo file not found: {photo.file_path}', 404)
        return send_file(
            photo.file_path,
            mimetype='image/jpeg',
            as_attachment=False,
            # Cache aggressively in the browser: the file behind a photo id is
            # effectively immutable, and a long max-age means that when the
            # user comes back to a previously-viewed photo after an idle
            # period it loads instantly instead of being re-downloaded.
            max_age=604800,  # 7 days
        )
    except Exception as e:
        logger.error(f"Error serving full photo: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/photos/<photo_id>/category', methods=['PUT'])
def update_photo_category(photo_id):
    """Set/clear the photo's tags.

    Body accepts the two tag dimensions independently:
        {"category": "YES" | "NO" | "MAYBE" | null}     – decision
        {"side":     "BRIDE" | "GROOM" | "COMMON" | null}

    Either or both may be present. A value of ``null`` (or omitted "_set"
    sentinel) clears that dimension. If both end up null, the
    photo_selections row is deleted.

    Business rule: a decision can only be set when a side is also present
    (either already on the row or supplied in the same request).
    """
    try:
        photo = get_photo(photo_id)
        if photo is None:
            return error_response('NOT_FOUND', f'Photo not found: {photo_id}', 404)

        data = request.get_json() or {}

        # Sentinel so we can tell "omitted" from "explicit null".
        omitted = object()
        new_category = data.get('category', omitted)
        new_side = data.get('side', omitted)

        if new_category is omitted and new_side is omitted:
            return error_response(
                'VALIDATION_ERROR',
                "Provide at least one of 'category' or 'side'.",
                400,
            )

        if new_category is not omitted and new_category not in (None, '') and new_category not in VALID_DECISIONS:
            return error_response('VALIDATION_ERROR', f'Invalid category: {new_category}', 400)
        if new_side is not omitted and new_side not in (None, '') and new_side not in VALID_SIDES:
            return error_response('VALIDATION_ERROR', f'Invalid side: {new_side}', 400)

        notes = data.get('notes')

        # Load existing row so partial updates merge cleanly.
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT category, side, notes FROM photo_selections WHERE session_id = ? AND photo_id = ?",
            (photo.session_id, photo_id),
        )
        existing = cursor.fetchone()
        current_category = existing['category'] if existing else None
        current_side = existing['side'] if existing else None
        current_notes = existing['notes'] if existing else None

        final_category = (
            (new_category or None) if new_category is not omitted else current_category
        )
        final_side = (
            (new_side or None) if new_side is not omitted else current_side
        )
        final_notes = notes if notes is not None else current_notes

        reviewed_at = datetime.now().isoformat() if (final_category or final_side) else None

        if final_category is None and final_side is None:
            cursor.execute(
                "DELETE FROM photo_selections WHERE session_id = ? AND photo_id = ?",
                (photo.session_id, photo_id),
            )
        else:
            cursor.execute(
                """
                INSERT INTO photo_selections (id, session_id, photo_id, category, side, reviewed_at, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id, photo_id) DO UPDATE SET
                    category = excluded.category,
                    side = excluded.side,
                    reviewed_at = excluded.reviewed_at,
                    notes = excluded.notes
                """,
                (
                    str(uuid.uuid4()),
                    photo.session_id,
                    photo_id,
                    final_category,
                    final_side,
                    reviewed_at,
                    final_notes,
                ),
            )
        conn.commit()

        cursor.execute(
            "SELECT COUNT(*) FROM photo_selections WHERE session_id = ?",
            (photo.session_id,),
        )
        reviewed_count = cursor.fetchone()[0]
        update_session(photo.session_id, reviewed_count=reviewed_count)

        return success_response({
            'photo_id': photo_id,
            'category': final_category,
            'side': final_side,
            'reviewed_at': reviewed_at,
        })
    except Exception as e:
        logger.error(f"Error updating photo category: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


# ---------------------------------------------------------------------------
# Tags import / export — lightweight JSON / CSV round-trip of categories
# ---------------------------------------------------------------------------

def _slugify(value: str) -> str:
    safe = ''.join(c if c.isalnum() else '-' for c in (value or 'session'))
    return safe.strip('-').lower() or 'session'


def _fetch_session_tags(session_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT p.folder, p.filename, ps.category, ps.side, ps.reviewed_at
        FROM photos p
        INNER JOIN photo_selections ps ON ps.photo_id = p.id
        WHERE p.session_id = ?
          AND (ps.category IS NOT NULL OR ps.side IS NOT NULL)
        ORDER BY p.folder, p.filename
        """,
        (session_id,),
    )
    return cursor.fetchall()


@app.route('/api/sessions/<session_id>/tags', methods=['GET'])
def export_session_tags(session_id):
    """Download the session's photo tags as JSON or CSV.

    Query params:
        format=json (default) | csv
    """
    try:
        session = get_session(session_id)
        if session is None:
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)

        fmt = (request.args.get('format') or 'json').lower()
        if fmt not in ('json', 'csv'):
            return error_response(
                'VALIDATION_ERROR', f"Unsupported format: {fmt}. Use 'json' or 'csv'.", 400
            )

        rows = _fetch_session_tags(session_id)
        timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        base_name = f"{_slugify(session.name)}-tags-{timestamp}"

        if fmt == 'csv':
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(['folder', 'filename', 'side', 'category'])
            for row in rows:
                writer.writerow([
                    row['folder'] or '',
                    row['filename'],
                    row['side'] or '',
                    row['category'] or '',
                ])
            return Response(
                buf.getvalue(),
                mimetype='text/csv; charset=utf-8',
                headers={
                    'Content-Disposition': f'attachment; filename="{base_name}.csv"',
                    'Cache-Control': 'no-store',
                },
            )

        payload = {
            'schema': 'wedding-photo-selector.tags.v2',
            'session': {
                'id': session.id,
                'name': session.name,
                'photo_dir': session.photo_dir,
            },
            'exported_at': datetime.now().isoformat(),
            'count': len(rows),
            'tags': [
                {
                    'folder': row['folder'] or '',
                    'filename': row['filename'],
                    'side': row['side'],
                    'category': row['category'],
                    'reviewed_at': row['reviewed_at'],
                }
                for row in rows
            ],
        }
        return Response(
            json.dumps(payload, indent=2),
            mimetype='application/json',
            headers={
                'Content-Disposition': f'attachment; filename="{base_name}.json"',
                'Cache-Control': 'no-store',
            },
        )
    except Exception as e:
        logger.error(f"Error exporting tags: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


def _parse_tag_rows(raw: bytes, filename: str):
    text = raw.decode('utf-8-sig')  # tolerate Excel's UTF-8 BOM
    is_json = (
        filename.lower().endswith('.json')
        or text.lstrip().startswith('{')
        or text.lstrip().startswith('[')
    )

    rows = []
    if is_json:
        payload = json.loads(text)
        tag_list = payload.get('tags') if isinstance(payload, dict) else payload
        if not isinstance(tag_list, list):
            raise ValueError("JSON payload must have a top-level 'tags' array.")
        for entry in tag_list:
            if not isinstance(entry, dict):
                continue
            rows.append({
                'folder': (entry.get('folder') or '').strip(),
                'filename': (entry.get('filename') or '').strip(),
                'category': (entry.get('category') or '').strip().upper(),
                'side': (entry.get('side') or '').strip().upper(),
            })
    else:
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames is None:
            raise ValueError("CSV file is empty or missing a header row.")
        normalized = {f.lower().strip(): f for f in reader.fieldnames}
        if 'filename' not in normalized:
            raise ValueError("CSV is missing required column: filename")
        if 'category' not in normalized and 'side' not in normalized:
            raise ValueError("CSV must have a 'category' or 'side' column (or both).")
        for entry in reader:
            rows.append({
                'folder': (entry.get(normalized.get('folder', 'folder'), '') or '').strip(),
                'filename': (entry.get(normalized['filename'], '') or '').strip(),
                'category': (entry.get(normalized.get('category', 'category'), '') or '').strip().upper(),
                'side': (entry.get(normalized.get('side', 'side'), '') or '').strip().upper(),
            })
    return rows


@app.route('/api/sessions/<session_id>/tags/import', methods=['POST'])
def import_session_tags(session_id):
    """Restore tags from a previously-exported JSON or CSV file.

    Accepts either:
        * multipart/form-data with a single 'file' field, or
        * application/json with a top-level 'tags' array.

    Photos are matched by (folder, filename) within the session. Unmatched
    rows are reported back but never abort the import.
    """
    try:
        session = get_session(session_id)
        if session is None:
            return error_response('NOT_FOUND', f'Session not found: {session_id}', 404)

        if 'file' in request.files:
            f = request.files['file']
            if not f or not f.filename:
                return error_response('VALIDATION_ERROR', 'Uploaded file is empty.', 400)
            try:
                rows = _parse_tag_rows(f.read(), f.filename)
            except (ValueError, json.JSONDecodeError) as parse_err:
                return error_response('VALIDATION_ERROR', f'Could not parse file: {parse_err}', 400)
        else:
            payload = request.get_json(silent=True) or {}
            tag_list = payload.get('tags')
            if not isinstance(tag_list, list):
                return error_response(
                    'VALIDATION_ERROR',
                    "Provide a 'file' upload or JSON body with a 'tags' array.",
                    400,
                )
            rows = [
                {
                    'folder': (entry.get('folder') or '').strip(),
                    'filename': (entry.get('filename') or '').strip(),
                    'category': (entry.get('category') or '').strip().upper(),
                    'side': (entry.get('side') or '').strip().upper(),
                }
                for entry in tag_list
                if isinstance(entry, dict)
            ]

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, folder, filename FROM photos WHERE session_id = ?",
            (session_id,),
        )
        index = {}
        for r in cursor.fetchall():
            key = ((r['folder'] or '').strip().lower(), r['filename'].strip().lower())
            index[key] = r['id']

        matched = 0
        cleared = 0
        unmatched = []
        invalid = []
        now = datetime.now().isoformat()

        for row in rows:
            filename = row['filename']
            if not filename:
                invalid.append({'reason': 'missing filename', 'row': row})
                continue

            raw_cat = row['category'] or None
            raw_side = row['side'] or None

            # Backward-compat: a v1 export only had a single ``category`` column.
            # If a side value showed up there, route it to ``side``.
            if raw_cat in VALID_SIDES and not raw_side:
                raw_side = raw_cat
                raw_cat = None

            if raw_cat is not None and raw_cat not in VALID_DECISIONS:
                invalid.append({'reason': f"unknown category '{raw_cat}'", 'row': row})
                continue
            if raw_side is not None and raw_side not in VALID_SIDES:
                invalid.append({'reason': f"unknown side '{raw_side}'", 'row': row})
                continue

            key = ((row['folder'] or '').strip().lower(), filename.strip().lower())
            photo_id = index.get(key)
            if photo_id is None:
                unmatched.append({'folder': row['folder'], 'filename': filename})
                continue

            if raw_cat is None and raw_side is None:
                cursor.execute(
                    "DELETE FROM photo_selections WHERE session_id = ? AND photo_id = ?",
                    (session_id, photo_id),
                )
                cleared += 1
            else:
                cursor.execute(
                    """
                    INSERT INTO photo_selections (id, session_id, photo_id, category, side, reviewed_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(session_id, photo_id) DO UPDATE SET
                        category = excluded.category,
                        side = excluded.side,
                        reviewed_at = excluded.reviewed_at
                    """,
                    (str(uuid.uuid4()), session_id, photo_id, raw_cat, raw_side, now),
                )
                matched += 1

        conn.commit()

        cursor.execute(
            "SELECT COUNT(*) FROM photo_selections WHERE session_id = ?",
            (session_id,),
        )
        reviewed_count = cursor.fetchone()[0]
        update_session(session_id, reviewed_count=reviewed_count)

        return success_response({
            'total_rows': len(rows),
            'matched': matched,
            'cleared': cleared,
            'unmatched': unmatched,
            'invalid': invalid,
        })
    except Exception as e:
        logger.error(f"Error importing tags: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
