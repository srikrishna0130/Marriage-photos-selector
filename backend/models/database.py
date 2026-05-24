"""SQLite connection helpers and the (slim) schema initialisation."""

import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Optional


DEFAULT_DB_PATH = Path(__file__).parent.parent / "data" / "wedding_photos.db"

_thread_local = threading.local()


def get_db(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a thread-local SQLite connection with Row factory + FKs enabled."""
    if not hasattr(_thread_local, 'connection') or _thread_local.connection is None:
        if db_path is None:
            db_path = str(DEFAULT_DB_PATH)
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        _thread_local.connection = sqlite3.connect(db_path, check_same_thread=False)
        _thread_local.connection.row_factory = sqlite3.Row
        _thread_local.connection.execute("PRAGMA foreign_keys = ON")
    return _thread_local.connection


def close_db():
    if hasattr(_thread_local, 'connection') and _thread_local.connection is not None:
        _thread_local.connection.close()
        _thread_local.connection = None


@contextmanager
def db_transaction(db_path: Optional[str] = None):
    """Commit/rollback wrapper around a thread-local connection."""
    conn = get_db(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def init_db(db_path: Optional[str] = None, force: bool = False):
    """Create the schema if needed and apply lightweight migrations.

    Schema is intentionally tiny:
        sessions          – one row per review project
        photos            – one row per discovered photo file
        photo_selections  – one row per (session, photo) tagging (Yes/No/Maybe + Bride/Groom/Common)
    """
    conn = get_db(db_path)
    cursor = conn.cursor()

    if force:
        cursor.execute("DROP TABLE IF EXISTS photo_selections")
        cursor.execute("DROP TABLE IF EXISTS photos")
        cursor.execute("DROP TABLE IF EXISTS sessions")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id              TEXT PRIMARY KEY,
            name            TEXT NOT NULL,
            photo_dir       TEXT NOT NULL,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            status          TEXT DEFAULT 'created',
            total_photos    INTEGER DEFAULT 0,
            reviewed_count  INTEGER DEFAULT 0,
            last_position   INTEGER DEFAULT 0,
            settings_json   TEXT
        )
        """
    )
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_status  ON sessions(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_updated ON sessions(updated_at DESC)")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS photos (
            id              TEXT PRIMARY KEY,
            session_id      TEXT NOT NULL,
            file_path       TEXT NOT NULL,
            filename        TEXT NOT NULL,
            folder          TEXT,
            timestamp       DATETIME,
            file_size       INTEGER,
            width           INTEGER,
            height          INTEGER,
            camera_model    TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        )
        """
    )
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_photos_session   ON photos(session_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_photos_timestamp ON photos(timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_photos_folder    ON photos(session_id, folder)")
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_photos_path ON photos(session_id, file_path)")

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS photo_selections (
            id              TEXT PRIMARY KEY,
            session_id      TEXT NOT NULL,
            photo_id        TEXT NOT NULL,
            category        TEXT,
            side            TEXT,
            reviewed_at     DATETIME,
            notes           TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (photo_id)   REFERENCES photos(id)   ON DELETE CASCADE,
            UNIQUE(session_id, photo_id)
        )
        """
    )
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_selections_session  ON photo_selections(session_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_selections_category ON photo_selections(category)")

    # `side` is added by _migrate_schema on legacy DBs, so its index must
    # be created *after* the migration runs.
    _migrate_schema(conn)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_selections_side     ON photo_selections(side)")
    conn.commit()


def _migrate_schema(conn: sqlite3.Connection) -> None:
    """Apply idempotent column adds for databases that pre-date current columns."""
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(sessions)")
    cols = {row[1] for row in cursor.fetchall()}
    if 'last_position' not in cols:
        cursor.execute("ALTER TABLE sessions ADD COLUMN last_position INTEGER DEFAULT 0")

    # photo_selections.side was added when we split a single category into
    # two independent tags (decision = YES/NO/MAYBE, side = BRIDE/GROOM/COMMON).
    # Older rows might have a side value sitting in `category`; move it.
    cursor.execute("PRAGMA table_info(photo_selections)")
    sel_cols = {row[1] for row in cursor.fetchall()}
    if 'side' not in sel_cols:
        cursor.execute("ALTER TABLE photo_selections ADD COLUMN side TEXT")
        cursor.execute(
            """
            UPDATE photo_selections
            SET side = category, category = NULL
            WHERE category IN ('BRIDE', 'GROOM', 'COMMON')
            """
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_selections_side ON photo_selections(side)"
        )


def get_db_stats(db_path: Optional[str] = None) -> dict:
    """Return row counts and the DB file size."""
    conn = get_db(db_path)
    cursor = conn.cursor()
    stats = {}
    for table in ('sessions', 'photos', 'photo_selections'):
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        stats[f"{table}_count"] = cursor.fetchone()[0]

    if db_path is None:
        db_path = str(DEFAULT_DB_PATH)
    stats['db_size_bytes'] = os.path.getsize(db_path) if os.path.exists(db_path) else 0
    return stats
