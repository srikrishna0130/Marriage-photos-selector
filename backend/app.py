"""
Wedding Photo Selector - Flask Backend
Main application entry point with API routes.
"""

import os
import logging
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from models.database import init_db, get_db, close_db
from models.session import (
    create_session, get_session, update_session, delete_session,
    list_sessions, get_session_stats, SessionStatus
)
from models.photo import get_photo, get_photos_by_session
from models.cluster import get_clusters_by_session
from models.photo_analysis import (
    upsert_photo_analysis, get_analyses_by_session, update_photo_analysis
)
from services.photo_scanner import scan_directory, ScanStatistics
from services.thumbnail_generator import ThumbnailGenerator
from services.export_service import get_export_service
from services.clustering_service import cluster_session_photos
from services.quality_analyzer import analyze_photo
from services.similarity_detector import (
    group_similar_photos, get_similar_groups_with_best, 
    get_similarity_statistics
)
from services.quality_scorer import (
    calculate_quality_score, get_quality_distribution
)
from services.sampling_service import (
    smart_sample_session, get_sampling_statistics
)
from services.analysis_pipeline import get_analysis_pipeline
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Initialize database
init_db()
logger.info("Database initialized")

# Initialize services
thumbnail_generator = ThumbnailGenerator()
export_service = get_export_service()
analysis_pipeline = get_analysis_pipeline()


@app.teardown_appcontext
def teardown_db(exception=None):
    """Close database connection when request context ends."""
    close_db()


def success_response(data, status_code=200):
    """Create a standardized success response."""
    return jsonify({
        'success': True,
        'data': data
    }), status_code


def error_response(code, message, status_code=400):
    """Create a standardized error response."""
    return jsonify({
        'success': False,
        'error': {
            'code': code,
            'message': message
        }
    }), status_code


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'wedding-photo-selector-backend',
        'version': '1.0.0'
    }), 200


# ============================================================================
# Session Endpoints
# ============================================================================

@app.route('/api/sessions', methods=['GET'])
def get_sessions():
    """List all sessions with optional filtering."""
    try:
        # Get query parameters
        status_filter = request.args.get('status')
        limit = request.args.get('limit', default=50, type=int)
        offset = request.args.get('offset', default=0, type=int)
        
        # Parse status filter
        status = None
        if status_filter and status_filter != 'all':
            try:
                status = SessionStatus(status_filter)
            except ValueError:
                return error_response(
                    'VALIDATION_ERROR',
                    f'Invalid status: {status_filter}',
                    400
                )
        
        # Get sessions
        sessions = list_sessions(status=status, limit=limit, offset=offset)
        
        # Get total count
        conn = get_db()
        cursor = conn.cursor()
        if status:
            cursor.execute("SELECT COUNT(*) FROM sessions WHERE status = ?", (status.value,))
        else:
            cursor.execute("SELECT COUNT(*) FROM sessions")
        total = cursor.fetchone()[0]
        
        return success_response({
            'sessions': [s.to_dict() for s in sessions],
            'total': total
        })
    
    except Exception as e:
        logger.error(f"Error listing sessions: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions', methods=['POST'])
def create_new_session():
    """Create a new session."""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data or 'name' not in data or 'photo_dir' not in data:
            return error_response(
                'VALIDATION_ERROR',
                'Missing required fields: name, photo_dir',
                400
            )
        
        name = data['name'].strip()
        photo_dir = data['photo_dir']
        settings = data.get('settings', {})
        auto_analyze = data.get('auto_analyze', True)
        
        # Validate name is not empty
        if not name:
            return error_response(
                'VALIDATION_ERROR',
                'Session name cannot be empty',
                400
            )
        
        # Check for duplicate session name (case-insensitive)
        existing_sessions = list_sessions()
        for session in existing_sessions:
            if session.name.lower() == name.lower():
                return error_response(
                    'DUPLICATE_SESSION',
                    f'A session named "{session.name}" already exists. Please use a different name.',
                    409
                )
        
        # Validate photo directory exists
        if not os.path.exists(photo_dir):
            return error_response(
                'VALIDATION_ERROR',
                f'Photo directory does not exist: {photo_dir}',
                400
            )
        
        if not os.path.isdir(photo_dir):
            return error_response(
                'VALIDATION_ERROR',
                f'Path is not a directory: {photo_dir}',
                400
            )
        
        # Create session
        session = create_session(name, photo_dir, settings)
        
        # Trigger analysis in background thread if auto_analyze is True
        if auto_analyze:
            analysis_options = data.get('analysis_options', {})
            
            def run_analysis():
                analysis_pipeline.run_complete_analysis(
                    session.id,
                    options=analysis_options
                )
            
            thread = threading.Thread(target=run_analysis, daemon=True)
            thread.start()
            
            return success_response({
                'id': session.id,
                'name': session.name,
                'status': SessionStatus.ANALYZING.value,
                'message': 'Session created. Analysis started automatically.'
            }, 201)
        else:
            return success_response({
                'id': session.id,
                'name': session.name,
                'status': session.status.value,
                'message': f'Session created. Call /api/sessions/{session.id}/scan to start scanning.'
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
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Get session statistics
        stats = get_session_stats(session_id)
        
        # Get clusters for this session
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, auto_name, photo_count, sampled_count
            FROM clusters
            WHERE session_id = ?
            ORDER BY start_time ASC
        """, (session_id,))
        
        clusters = []
        for row in cursor.fetchall():
            clusters.append({
                'id': row['id'],
                'display_name': row['name'] or row['auto_name'] or f"Cluster {row['id'][:8]}",
                'photo_count': row['photo_count'],
                'sampled_count': row['sampled_count']
            })
        
        # Build response
        response_data = session.to_dict()
        response_data['clusters'] = clusters
        response_data['progress'] = {
            'total_photos': stats['total_photos'],
            'sampled_count': stats['sampled_count'],
            'reviewed_count': stats['reviewed_count'],
            'by_category': stats['by_category']
        }
        
        return success_response(response_data)
    
    except Exception as e:
        logger.error(f"Error getting session: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/analysis-progress', methods=['GET'])
def get_analysis_progress(session_id):
    """
    Get current analysis progress for a session.
    
    Returns:
        - phase: Current analysis phase (idle, scanning, clustering, etc.)
        - current_step: Current step number
        - total_steps: Total number of steps
        - percentage: Progress percentage (0-100)
        - message: Human-readable status message
        - error: Error message if analysis failed
        - started_at: When analysis started (ISO timestamp)
        - completed_at: When analysis completed (ISO timestamp)
        - eta_seconds: Estimated time remaining in seconds
    """
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Get progress from pipeline
        progress = analysis_pipeline.get_progress(session_id)
        
        if progress is None:
            # No progress tracked - return idle state based on session status
            return success_response({
                'session_id': session_id,
                'phase': 'idle' if session.status == SessionStatus.CREATED else 'complete',
                'current_step': 0,
                'total_steps': 0,
                'percentage': 0.0 if session.status == SessionStatus.CREATED else 100.0,
                'message': 'No analysis in progress',
                'error': None,
                'started_at': None,
                'completed_at': None,
                'eta_seconds': None
            })
        
        return success_response(progress.to_dict())
    
    except Exception as e:
        logger.error(f"Error getting analysis progress: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>', methods=['DELETE'])
def delete_session_endpoint(session_id):
    """Delete a session."""
    try:
        success = delete_session(session_id)
        
        if not success:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        return success_response({
            'message': 'Session deleted successfully'
        })
    
    except Exception as e:
        logger.error(f"Error deleting session: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/scan', methods=['POST'])
def scan_session(session_id):
    """Trigger photo scanning for a session."""
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Check if session is already being analyzed
        if session.status == SessionStatus.ANALYZING:
            return error_response(
                'SESSION_BUSY',
                'Session is already being analyzed',
                409
            )
        
        # Update session status
        update_session(session_id, status=SessionStatus.ANALYZING)
        
        # Start scanning
        logger.info(f"Starting photo scan for session {session_id}")
        stats = scan_directory(session_id, session.photo_dir)
        
        # Update session with results
        update_session(
            session_id,
            status=SessionStatus.READY,
            total_photos=stats.total_processed
        )
        
        logger.info(f"Scan complete for session {session_id}: {stats.total_processed} photos found")
        
        return success_response({
            'status': 'ready',
            'message': 'Scan completed successfully',
            'total_photos': stats.total_processed,
            'scan_statistics': stats.to_dict()
        })
    
    except Exception as e:
        logger.error(f"Error scanning session: {e}", exc_info=True)
        # Update session status to ready (with error)
        try:
            update_session(session_id, status=SessionStatus.READY)
        except:
            pass
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/cluster', methods=['POST'])
def cluster_session(session_id):
    """
    Trigger DBSCAN clustering for a session.
    
    Request body (all optional):
        {
            "epsilon_minutes": 30,  // Max time gap within cluster
            "min_samples": 3        // Min photos per cluster
        }
    """
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Check if session has photos
        if session.total_photos == 0:
            return error_response(
                'VALIDATION_ERROR',
                'Session has no photos. Run scan first.',
                400
            )
        
        # Get parameters from request
        data = request.get_json() or {}
        epsilon_minutes = data.get('epsilon_minutes', 30)
        min_samples = data.get('min_samples', 3)
        
        # Validate parameters
        if epsilon_minutes <= 0 or epsilon_minutes > 1440:  # Max 24 hours
            return error_response(
                'VALIDATION_ERROR',
                'epsilon_minutes must be between 0 and 1440',
                400
            )
        
        if min_samples < 1 or min_samples > 100:
            return error_response(
                'VALIDATION_ERROR',
                'min_samples must be between 1 and 100',
                400
            )
        
        # Update session status
        update_session(session_id, status=SessionStatus.ANALYZING)
        
        # Run clustering
        logger.info(f"Starting clustering for session {session_id}")
        stats = cluster_session_photos(
            session_id=session_id,
            epsilon_minutes=epsilon_minutes,
            min_samples=min_samples,
            replace_existing=True
        )
        
        # Update session status back to ready
        update_session(session_id, status=SessionStatus.READY)
        
        # Get created clusters
        clusters = get_clusters_by_session(session_id)
        
        logger.info(f"Clustering complete for session {session_id}: "
                   f"{stats.num_clusters} clusters created")
        
        return success_response({
            'status': 'ready',
            'message': 'Clustering completed successfully',
            'statistics': stats.to_dict(),
            'clusters': [c.to_dict() for c in clusters]
        })
    
    except Exception as e:
        logger.error(f"Error clustering session: {e}", exc_info=True)
        # Update session status back to ready (with error)
        try:
            update_session(session_id, status=SessionStatus.READY)
        except:
            pass
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/analyze', methods=['POST'])
def analyze_session(session_id):
    """
    Analyze all photos in a session for quality and similarity.
    
    Performs:
    - Blur detection
    - Face detection
    - Perceptual hash computation
    - Similar photo grouping
    
    Request body (optional):
        {
            "blur_threshold": 100,        // Custom blur threshold
            "similarity_threshold": 10    // Hamming distance threshold
        }
    """
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Check if session has photos
        if session.total_photos == 0:
            return error_response(
                'VALIDATION_ERROR',
                'Session has no photos. Run scan first.',
                400
            )
        
        # Get parameters from request
        data = request.get_json() or {}
        blur_threshold = data.get('blur_threshold', 100)
        similarity_threshold = data.get('similarity_threshold', 10)
        
        # Validate parameters
        if blur_threshold <= 0 or blur_threshold > 1000:
            return error_response(
                'VALIDATION_ERROR',
                'blur_threshold must be between 0 and 1000',
                400
            )
        
        if similarity_threshold < 0 or similarity_threshold > 64:
            return error_response(
                'VALIDATION_ERROR',
                'similarity_threshold must be between 0 and 64',
                400
            )
        
        # Update session status
        update_session(session_id, status=SessionStatus.ANALYZING)
        
        # Get all photos in session
        photos = get_photos_by_session(session_id)
        
        logger.info(f"Starting analysis for session {session_id} ({len(photos)} photos)")
        
        # Phase 1: Analyze each photo for quality and compute hash
        analyzed_count = 0
        blurry_count = 0
        failed_count = 0
        total_blur_score = 0
        total_face_count = 0
        photos_with_faces = 0
        
        for photo in photos:
            try:
                # Analyze photo (includes perceptual hash)
                # Note: Initial quality score doesn't include uniqueness yet
                analysis = analyze_photo(
                    photo.file_path, 
                    blur_threshold=blur_threshold,
                    compute_hash=True
                )
                
                # Store results (quality score will be recalculated after similarity grouping)
                upsert_photo_analysis(
                    photo_id=photo.id,
                    blur_score=analysis['blur_score'],
                    is_blurry=analysis['is_blurry'],
                    face_count=analysis['face_count'],
                    quality_score=analysis['quality_score'],
                    perceptual_hash=analysis.get('perceptual_hash')
                )
                
                analyzed_count += 1
                if analysis['is_blurry']:
                    blurry_count += 1
                total_blur_score += analysis['blur_score']
                total_face_count += analysis['face_count']
                if analysis['has_faces']:
                    photos_with_faces += 1
                
            except Exception as e:
                logger.error(f"Failed to analyze photo {photo.id}: {e}")
                failed_count += 1
        
        logger.info(f"Phase 1 complete: {analyzed_count} photos analyzed")
        
        # Phase 2: Find similar photos and group them
        logger.info("Phase 2: Finding similar photos...")
        
        # Get all analyses to include perceptual hashes
        analyses = get_analyses_by_session(session_id)
        analysis_dict = {a.photo_id: a for a in analyses}
        
        # Prepare photo data for similarity detection
        photo_data = []
        for photo in photos:
            analysis = analysis_dict.get(photo.id)
            if analysis and analysis.perceptual_hash:
                photo_data.append({
                    'id': photo.id,
                    'file_path': photo.file_path,
                    'perceptual_hash': analysis.perceptual_hash,
                    'quality_score': analysis.quality_score,
                    'is_blurry': analysis.is_blurry,
                    'face_count': analysis.face_count,
                    'blur_score': analysis.blur_score,
                    'timestamp': photo.timestamp.isoformat() if photo.timestamp else None
                })
        
        # Find similar groups with best photo identified
        groups_with_best = get_similar_groups_with_best(photo_data, threshold=similarity_threshold)
        
        # Create mapping of photo_id to group_id and best_photo flags
        photo_to_group = {}
        best_photos = set()
        for group in groups_with_best:
            group_id = group['group_id']
            for photo_id in group['photo_ids']:
                photo_to_group[photo_id] = group_id
            if group['best_photo_id']:
                best_photos.add(group['best_photo_id'])
        
        # Phase 3: Recalculate quality scores with uniqueness factor
        logger.info("Phase 3: Recalculating quality scores with uniqueness...")
        
        quality_scores = []
        for photo in photos:
            analysis = analysis_dict.get(photo.id)
            if analysis:
                similar_group_id = photo_to_group.get(photo.id)
                is_best = photo.id in best_photos
                
                # Recalculate quality score with uniqueness component
                new_quality_score = calculate_quality_score(
                    blur_score=analysis.blur_score if analysis.blur_score else 250.0,
                    face_count=analysis.face_count,
                    is_similar=similar_group_id is not None,
                    is_best_in_group=is_best
                )
                
                # Update the photo analysis with new score and group info
                update_photo_analysis(
                    photo_id=photo.id,
                    quality_score=new_quality_score,
                    similar_group_id=similar_group_id
                )
                
                quality_scores.append(new_quality_score)
        
        logger.info(f"Phase 3 complete: {len(quality_scores)} quality scores updated")
        
        # Get similarity statistics
        similarity_stats = get_similarity_statistics(groups_with_best)
        
        # Calculate quality statistics
        quality_distribution = get_quality_distribution(quality_scores, num_bins=10)
        
        # Calculate other statistics
        avg_blur_score = total_blur_score / analyzed_count if analyzed_count > 0 else 0
        blur_percentage = (blurry_count / analyzed_count * 100) if analyzed_count > 0 else 0
        avg_faces_per_photo = total_face_count / analyzed_count if analyzed_count > 0 else 0
        face_photo_percentage = (photos_with_faces / analyzed_count * 100) if analyzed_count > 0 else 0
        
        # Update session status back to ready
        update_session(session_id, status=SessionStatus.READY)
        
        logger.info(f"Analysis complete for session {session_id}: "
                   f"{analyzed_count} analyzed, {blurry_count} blurry, "
                   f"{photos_with_faces} with faces, {failed_count} failed, "
                   f"{similarity_stats['total_groups']} similar groups")
        
        return success_response({
            'status': 'ready',
            'message': 'Analysis completed successfully',
            'statistics': {
                'total_photos': len(photos),
                'analyzed': analyzed_count,
                'blurry': blurry_count,
                'failed': failed_count,
                'average_blur_score': round(avg_blur_score, 2),
                'blur_percentage': round(blur_percentage, 2),
                'total_faces': total_face_count,
                'photos_with_faces': photos_with_faces,
                'average_faces_per_photo': round(avg_faces_per_photo, 2),
                'face_photo_percentage': round(face_photo_percentage, 2),
                'similarity': similarity_stats,
                'quality': quality_distribution['statistics'],
                'quality_distribution': {
                    'bins': quality_distribution['bin_labels'],
                    'counts': quality_distribution['counts']
                }
            }
        })
    
    except Exception as e:
        logger.error(f"Error analyzing session: {e}", exc_info=True)
        # Update session status back to ready (with error)
        try:
            update_session(session_id, status=SessionStatus.READY)
        except:
            pass
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/sample', methods=['POST'])
def sample_session(session_id):
    """
    Run smart sampling to reduce photos to review.
    
    Request body (all optional):
        {
            "target_count": 500,     // Target number of photos
            "min_per_cluster": 5     // Minimum per cluster
        }
    """
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Check if session has photos
        if session.total_photos == 0:
            return error_response(
                'VALIDATION_ERROR',
                'Session has no photos. Run scan first.',
                400
            )
        
        # Get parameters from request
        data = request.get_json() or {}
        target_count = data.get('target_count', 500)
        min_per_cluster = data.get('min_per_cluster', 5)
        
        # Validate parameters
        if target_count < 10 or target_count > session.total_photos:
            return error_response(
                'VALIDATION_ERROR',
                f'target_count must be between 10 and {session.total_photos}',
                400
            )
        
        if min_per_cluster < 1 or min_per_cluster > 50:
            return error_response(
                'VALIDATION_ERROR',
                'min_per_cluster must be between 1 and 50',
                400
            )
        
        # Update session status
        update_session(session_id, status=SessionStatus.ANALYZING)
        
        # Run sampling
        logger.info(f"Starting smart sampling for session {session_id}")
        result = smart_sample_session(
            session_id=session_id,
            target_count=target_count,
            min_per_cluster=min_per_cluster
        )
        
        # Update session status back to ready
        update_session(session_id, status=SessionStatus.READY)
        
        # Check if sampling was successful
        if not result.get('success', False):
            return error_response(
                'SAMPLING_FAILED',
                result.get('error', 'Sampling failed'),
                400
            )
        
        logger.info(f"Sampling complete for session {session_id}: "
                   f"{result['sampled_count']} photos selected")
        
        return success_response({
            'status': 'ready',
            'message': 'Sampling completed successfully',
            'statistics': {
                'total_photos': result['total_photos'],
                'sampled_count': result['sampled_count'],
                'reduction_percent': result['reduction_percent'],
                'cluster_count': result['cluster_count'],
                'avg_per_cluster': result['avg_per_cluster'],
                'min_allocation': result['min_allocation'],
                'max_allocation': result['max_allocation']
            },
            'allocation_details': result['allocation_details']
        })
    
    except Exception as e:
        logger.error(f"Error sampling session: {e}", exc_info=True)
        # Update session status back to ready (with error)
        try:
            update_session(session_id, status=SessionStatus.READY)
        except:
            pass
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/quality-distribution', methods=['GET'])
def get_quality_distribution_endpoint(session_id):
    """
    Get quality score distribution for a session.
    
    Returns histogram data of quality scores for visualization.
    
    Query parameters:
        num_bins (int): Number of histogram bins (default 10, max 20)
    """
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Get query parameter
        num_bins = request.args.get('num_bins', default=10, type=int)
        
        # Validate parameter
        if num_bins < 1 or num_bins > 20:
            return error_response(
                'VALIDATION_ERROR',
                'num_bins must be between 1 and 20',
                400
            )
        
        # Get all analyses for session
        analyses = get_analyses_by_session(session_id)
        
        if not analyses:
            return error_response(
                'VALIDATION_ERROR',
                'No quality analyses found. Run analysis first.',
                400
            )
        
        # Extract quality scores
        quality_scores = [a.quality_score for a in analyses if a.quality_score is not None]
        
        if not quality_scores:
            return error_response(
                'VALIDATION_ERROR',
                'No quality scores available. Run analysis first.',
                400
            )
        
        # Calculate distribution
        distribution = get_quality_distribution(quality_scores, num_bins=num_bins)
        
        # Add additional metadata
        result = {
            'session_id': session_id,
            'num_bins': num_bins,
            'bin_labels': distribution['bin_labels'],
            'counts': distribution['counts'],
            'statistics': distribution['statistics']
        }
        
        return success_response(result)
    
    except Exception as e:
        logger.error(f"Error getting quality distribution: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/similar-groups', methods=['GET'])
def get_similar_groups(session_id):
    """
    Get all similar photo groups for a session.
    
    Returns groups of similar photos with best photo identified in each group.
    
    Query parameters:
        threshold (int): Hamming distance threshold (0-64, default 10)
        min_group_size (int): Minimum photos in group to return (default 2)
    """
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Get query parameters
        threshold = request.args.get('threshold', default=10, type=int)
        min_group_size = request.args.get('min_group_size', default=2, type=int)
        
        # Validate parameters
        if threshold < 0 or threshold > 64:
            return error_response(
                'VALIDATION_ERROR',
                'threshold must be between 0 and 64',
                400
            )
        
        if min_group_size < 2:
            return error_response(
                'VALIDATION_ERROR',
                'min_group_size must be at least 2',
                400
            )
        
        # Get all photos and analyses
        photos = get_photos_by_session(session_id)
        analyses = get_analyses_by_session(session_id)
        analysis_dict = {a.photo_id: a for a in analyses}
        
        # Prepare photo data
        photo_data = []
        for photo in photos:
            analysis = analysis_dict.get(photo.id)
            if analysis and analysis.perceptual_hash:
                photo_data.append({
                    'id': photo.id,
                    'file_path': photo.file_path,
                    'filename': photo.filename,
                    'perceptual_hash': analysis.perceptual_hash,
                    'quality_score': analysis.quality_score,
                    'is_blurry': analysis.is_blurry,
                    'face_count': analysis.face_count,
                    'timestamp': photo.timestamp.isoformat() if photo.timestamp else None
                })
        
        if len(photo_data) < 2:
            return success_response({
                'groups': [],
                'statistics': {
                    'total_groups': 0,
                    'total_similar_photos': 0,
                    'largest_group_size': 0,
                    'average_group_size': 0.0
                }
            })
        
        # Find similar groups
        groups = get_similar_groups_with_best(photo_data, threshold=threshold)
        
        # Filter by min_group_size
        groups = [g for g in groups if g['photo_count'] >= min_group_size]
        
        # Build detailed response
        detailed_groups = []
        for group in groups:
            group_photos = []
            for photo_id in group['photo_ids']:
                # Find the photo
                photo = next((p for p in photos if p.id == photo_id), None)
                if photo:
                    analysis = analysis_dict.get(photo_id)
                    group_photos.append({
                        'id': photo.id,
                        'filename': photo.filename,
                        'timestamp': photo.timestamp.isoformat() if photo.timestamp else None,
                        'thumbnail_url': f"/api/photos/{photo.id}/thumbnail",
                        'quality_score': analysis.quality_score if analysis else None,
                        'is_best': photo_id == group['best_photo_id']
                    })
            
            detailed_groups.append({
                'group_id': group['group_id'],
                'photo_count': group['photo_count'],
                'best_photo_id': group['best_photo_id'],
                'photos': group_photos
            })
        
        # Calculate statistics
        statistics = get_similarity_statistics(groups)
        
        return success_response({
            'groups': detailed_groups,
            'statistics': statistics
        })
    
    except Exception as e:
        logger.error(f"Error getting similar groups: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


# ============================================================================
# Photo Endpoints
# ============================================================================

@app.route('/api/sessions/<session_id>/photos', methods=['GET'])
def get_session_photos(session_id):
    """List photos in a session with optional filtering."""
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Get query parameters
        cluster_id = request.args.get('cluster_id')
        sampled_only = request.args.get('sampled_only', 'false').lower() == 'true'
        category = request.args.get('category')
        folder = request.args.get('folder')
        is_blurry = request.args.get('is_blurry')
        has_faces = request.args.get('has_faces')
        page = request.args.get('page', default=1, type=int)
        per_page = request.args.get('per_page', default=50, type=int)
        
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Build query
        conn = get_db()
        cursor = conn.cursor()
        
        query = """
            SELECT p.*, 
                   pa.blur_score, pa.is_blurry, pa.face_count, 
                   pa.quality_score, pa.similar_group_id,
                   ps.category, ps.is_sampled, ps.reviewed_at
            FROM photos p
            LEFT JOIN photo_analysis pa ON p.id = pa.photo_id
            LEFT JOIN photo_selections ps ON p.id = ps.photo_id
            WHERE p.session_id = ?
        """
        params = [session_id]
        
        if cluster_id and cluster_id != 'all':
            query += " AND p.cluster_id = ?"
            params.append(cluster_id)

        if folder is not None and folder != '':
            # Match against the stored folder name verbatim. Use '__ROOT__'
            # to explicitly request photos with no folder.
            if folder == '__ROOT__':
                query += " AND (p.folder IS NULL OR p.folder = '')"
            else:
                query += " AND p.folder = ?"
                params.append(folder)

        if sampled_only:
            query += " AND ps.is_sampled = TRUE"
        
        if category and category != 'all':
            query += " AND ps.category = ?"
            params.append(category)
        
        if is_blurry is not None and is_blurry != 'all':
            is_blurry_bool = is_blurry.lower() == 'true'
            query += " AND pa.is_blurry = ?"
            params.append(is_blurry_bool)
        
        if has_faces is not None and has_faces != 'all':
            has_faces_bool = has_faces.lower() == 'true'
            if has_faces_bool:
                query += " AND pa.face_count > 0"
            else:
                query += " AND (pa.face_count = 0 OR pa.face_count IS NULL)"
        
        # Get total count
        count_query = f"SELECT COUNT(*) FROM ({query}) AS filtered"
        cursor.execute(count_query, params)
        total = cursor.fetchone()[0]
        
        # Add ordering and pagination
        query += " ORDER BY p.timestamp ASC, p.filename ASC LIMIT ? OFFSET ?"
        params.extend([per_page, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Build photo list
        photos = []
        for row in rows:
            photo = {
                'id': row['id'],
                'filename': row['filename'],
                'folder': row['folder'],
                'timestamp': row['timestamp'],
                'cluster_id': row['cluster_id'],
                'thumbnail_url': f"/api/photos/{row['id']}/thumbnail",
                'analysis': {
                    'blur_score': row['blur_score'],
                    'is_blurry': bool(row['is_blurry']) if row['is_blurry'] is not None else False,
                    'face_count': row['face_count'] or 0,
                    'quality_score': row['quality_score'],
                    'similar_group_id': row['similar_group_id']
                } if row['blur_score'] is not None else None,
                'selection': {
                    'category': row['category'],
                    'is_sampled': bool(row['is_sampled']) if row['is_sampled'] is not None else False,
                    'is_reviewed': row['category'] is not None,
                    'reviewed_at': row['reviewed_at']
                }
            }
            photos.append(photo)
        
        return success_response({
            'photos': photos,
            'total': total,
            'page': page,
            'per_page': per_page
        })
    
    except Exception as e:
        logger.error(f"Error listing photos: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/folders', methods=['GET'])
def get_session_folders(session_id):
    """List source-image folders for a session with per-folder tagging progress.

    Powers the "home page" folder browser that sits between the session list
    and the photo viewer.
    """
    try:
        session = get_session(session_id)
        if session is None:
            return error_response(
                'NOT_FOUND', f'Session not found: {session_id}', 404
            )

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                COALESCE(NULLIF(p.folder, ''), '__ROOT__') AS folder_key,
                COUNT(*) AS total,
                SUM(CASE WHEN ps.category IS NOT NULL THEN 1 ELSE 0 END) AS reviewed,
                SUM(CASE WHEN ps.category = 'YES'    THEN 1 ELSE 0 END) AS yes_count,
                SUM(CASE WHEN ps.category = 'NO'     THEN 1 ELSE 0 END) AS no_count,
                SUM(CASE WHEN ps.category = 'MAYBE'  THEN 1 ELSE 0 END) AS maybe_count,
                SUM(CASE WHEN ps.category = 'BRIDE'  THEN 1 ELSE 0 END) AS bride_count,
                SUM(CASE WHEN ps.category = 'GROOM'  THEN 1 ELSE 0 END) AS groom_count,
                SUM(CASE WHEN ps.category = 'COMMON' THEN 1 ELSE 0 END) AS common_count,
                MIN(p.timestamp) AS first_taken,
                MAX(p.timestamp) AS last_taken
            FROM photos p
            LEFT JOIN photo_selections ps ON ps.photo_id = p.id
            WHERE p.session_id = ?
            GROUP BY folder_key
            ORDER BY folder_key
            """,
            (session_id,),
        )

        folders = []
        for row in cursor.fetchall():
            folder_key = row['folder_key']
            folders.append({
                'name': '' if folder_key == '__ROOT__' else folder_key,
                'key': folder_key,
                'total': row['total'] or 0,
                'reviewed': row['reviewed'] or 0,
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
            })

        total_photos = sum(f['total'] for f in folders)
        total_reviewed = sum(f['reviewed'] for f in folders)

        return success_response({
            'folders': folders,
            'total_photos': total_photos,
            'total_reviewed': total_reviewed,
        })
    except Exception as e:
        logger.error(f"Error listing folders: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/photos/<photo_id>/thumbnail', methods=['GET'])
def get_photo_thumbnail(photo_id):
    """Serve thumbnail image for a photo."""
    try:
        photo = get_photo(photo_id)
        
        if photo is None:
            return error_response(
                'NOT_FOUND',
                f'Photo not found: {photo_id}',
                404
            )
        
        # Check if file exists
        if not os.path.exists(photo.file_path):
            return error_response(
                'NOT_FOUND',
                f'Photo file not found: {photo.file_path}',
                404
            )
        
        # Generate or get cached thumbnail
        thumbnail_path = thumbnail_generator.generate_thumbnail(Path(photo.file_path))
        
        if thumbnail_path is None or not thumbnail_path.exists():
            return error_response(
                'INTERNAL_ERROR',
                'Failed to generate thumbnail',
                500
            )
        
        # Serve thumbnail
        return send_file(
            thumbnail_path,
            mimetype='image/jpeg',
            max_age=86400  # Cache for 24 hours
        )
    
    except Exception as e:
        logger.error(f"Error serving thumbnail: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/photos/<photo_id>/full', methods=['GET'])
def get_photo_full(photo_id):
    """Serve full-resolution photo."""
    try:
        photo = get_photo(photo_id)
        
        if photo is None:
            return error_response(
                'NOT_FOUND',
                f'Photo not found: {photo_id}',
                404
            )
        
        # Check if file exists
        if not os.path.exists(photo.file_path):
            return error_response(
                'NOT_FOUND',
                f'Photo file not found: {photo.file_path}',
                404
            )
        
        return send_file(
            photo.file_path,
            mimetype='image/jpeg',
            as_attachment=False,
            max_age=3600  # Cache for 1 hour
        )
    
    except Exception as e:
        logger.error(f"Error serving full photo: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/photos/<photo_id>/category', methods=['PUT'])
def update_photo_category(photo_id):
    """Update photo category."""
    try:
        photo = get_photo(photo_id)
        
        if photo is None:
            return error_response(
                'NOT_FOUND',
                f'Photo not found: {photo_id}',
                404
            )
        
        data = request.get_json()
        
        if not data or 'category' not in data:
            return error_response(
                'VALIDATION_ERROR',
                'Missing required field: category',
                400
            )
        
        category = data['category']
        notes = data.get('notes')
        
        # Validate category
        valid_categories = ['YES', 'NO', 'MAYBE', 'BRIDE', 'GROOM', 'COMMON',
                            'MUST_HAVE', 'GOOD', 'DISCARD', None]
        if category not in valid_categories:
            return error_response(
                'VALIDATION_ERROR',
                f'Invalid category: {category}',
                400
            )
        
        # Update or create photo selection
        conn = get_db()
        cursor = conn.cursor()
        
        reviewed_at = datetime.now().isoformat() if category else None
        
        cursor.execute("""
            INSERT INTO photo_selections (id, session_id, photo_id, category, reviewed_at, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id, photo_id) DO UPDATE SET
                category = excluded.category,
                reviewed_at = excluded.reviewed_at,
                notes = excluded.notes
        """, (
            str(os.urandom(16).hex()),
            photo.session_id,
            photo_id,
            category,
            reviewed_at,
            notes
        ))
        
        conn.commit()
        
        # Update session reviewed count
        cursor.execute("""
            SELECT COUNT(*) FROM photo_selections
            WHERE session_id = ? AND category IS NOT NULL
        """, (photo.session_id,))
        reviewed_count = cursor.fetchone()[0]
        
        update_session(photo.session_id, reviewed_count=reviewed_count)
        
        return success_response({
            'photo_id': photo_id,
            'category': category,
            'reviewed_at': reviewed_at
        })
    
    except Exception as e:
        logger.error(f"Error updating photo category: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


# ============================================================================
# Export Endpoints
# ============================================================================

# ============================================================================
# Cluster Endpoints
# ============================================================================

@app.route('/api/sessions/<session_id>/clusters', methods=['GET'])
def get_session_clusters(session_id):
    """Get all clusters for a session."""
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        # Get clusters
        clusters = get_clusters_by_session(session_id)
        
        return success_response({
            'clusters': [c.to_dict() for c in clusters]
        })
    
    except Exception as e:
        logger.error(f"Error getting clusters: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/clusters/<cluster_id>', methods=['PUT'])
def update_cluster_endpoint(cluster_id):
    """Update cluster name."""
    try:
        from models.cluster import get_cluster, update_cluster
        
        cluster = get_cluster(cluster_id)
        
        if cluster is None:
            return error_response(
                'NOT_FOUND',
                f'Cluster not found: {cluster_id}',
                404
            )
        
        data = request.get_json()
        
        if not data or 'name' not in data:
            return error_response(
                'VALIDATION_ERROR',
                'Missing required field: name',
                400
            )
        
        name = data['name']
        
        # Update cluster
        success = update_cluster(cluster_id, name=name)
        
        if not success:
            return error_response(
                'INTERNAL_ERROR',
                'Failed to update cluster',
                500
            )
        
        # Return updated cluster
        updated_cluster = get_cluster(cluster_id)
        
        return success_response({
            'cluster': updated_cluster.to_dict()
        })
    
    except Exception as e:
        logger.error(f"Error updating cluster: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/position', methods=['PUT'])
def update_session_position(session_id):
    """Update session's last position."""
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        data = request.get_json()
        
        if not data or 'last_position' not in data:
            return error_response(
                'VALIDATION_ERROR',
                'Missing required field: last_position',
                400
            )
        
        last_position = data['last_position']
        
        # Update session
        update_session(session_id, last_position=last_position)
        
        return success_response({
            'last_position': last_position
        })
    
    except Exception as e:
        logger.error(f"Error updating position: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


# ============================================================================
# Export Endpoints
# ============================================================================

@app.route('/api/sessions/<session_id>/export', methods=['POST'])
def export_session_photos(session_id):
    """Export selected photos to output folder."""
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        data = request.get_json()
        
        if not data:
            return error_response(
                'VALIDATION_ERROR',
                'Request body required',
                400
            )
        
        # Get parameters
        categories = data.get('categories', ['MUST_HAVE', 'GOOD', 'MAYBE'])
        output_dir = data.get('output_dir')
        
        # Validate categories
        valid_categories = ['MUST_HAVE', 'GOOD', 'MAYBE', 'DISCARD']
        for category in categories:
            if category not in valid_categories:
                return error_response(
                    'VALIDATION_ERROR',
                    f'Invalid category: {category}',
                    400
                )
        
        # Use default output directory if not provided
        if not output_dir:
            output_dir = os.path.join(os.path.dirname(session.photo_dir), 'exports')
        
        # Validate output directory
        if not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir, exist_ok=True)
            except Exception as e:
                return error_response(
                    'VALIDATION_ERROR',
                    f'Cannot create output directory: {e}',
                    400
                )
        
        if not os.path.isdir(output_dir):
            return error_response(
                'VALIDATION_ERROR',
                f'Output path is not a directory: {output_dir}',
                400
            )
        
        # Perform export
        logger.info(f"Starting export for session {session_id}")
        stats = export_service.export_photos(
            session_id=session_id,
            output_dir=output_dir,
            categories=categories
        )
        
        logger.info(f"Export complete for session {session_id}: {stats.total_photos} photos")
        
        return success_response({
            'message': 'Export completed successfully',
            'statistics': stats.to_dict()
        })
    
    except ValueError as e:
        return error_response('VALIDATION_ERROR', str(e), 400)
    except Exception as e:
        logger.error(f"Error exporting session: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


@app.route('/api/sessions/<session_id>/export/preview', methods=['POST'])
def preview_export(session_id):
    """Preview export statistics without copying files."""
    try:
        session = get_session(session_id)
        
        if session is None:
            return error_response(
                'NOT_FOUND',
                f'Session not found: {session_id}',
                404
            )
        
        data = request.get_json() or {}
        categories = data.get('categories', ['YES', 'MAYBE', 'BRIDE', 'GROOM', 'COMMON'])
        
        # Validate categories
        valid_categories = ['YES', 'NO', 'MAYBE', 'BRIDE', 'GROOM', 'COMMON',
                            'MUST_HAVE', 'GOOD', 'DISCARD']
        for category in categories:
            if category not in valid_categories:
                return error_response(
                    'VALIDATION_ERROR',
                    f'Invalid category: {category}',
                    400
                )
        
        # Get preview
        preview = export_service.preview_export(session_id, categories)
        
        return success_response(preview)
    
    except Exception as e:
        logger.error(f"Error previewing export: {e}", exc_info=True)
        return error_response('INTERNAL_ERROR', str(e), 500)


# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return error_response(
        'NOT_FOUND',
        'The requested resource was not found',
        404
    )


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return error_response(
        'INTERNAL_ERROR',
        'An unexpected error occurred',
        500
    )


@app.errorhandler(Exception)
def handle_exception(error):
    """Handle all other exceptions."""
    logger.error(f"Unhandled exception: {error}", exc_info=True)
    return error_response(
        'INTERNAL_ERROR',
        str(error),
        500
    )


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
