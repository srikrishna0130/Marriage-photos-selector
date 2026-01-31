"""
Analysis Pipeline Orchestrator

Coordinates the complete analysis workflow:
1. Scan photos
2. Cluster photos by timestamp
3. Analyze quality (blur, faces, hashes)
4. Group similar photos
5. Calculate quality scores
6. Run smart sampling
"""

import logging
import traceback
from typing import Callable, Optional, Dict, Any
from datetime import datetime
from enum import Enum

from models.session import (
    get_session, update_session, SessionStatus
)
from services.photo_scanner import scan_directory
from services.clustering_service import cluster_session_photos
from services.quality_analyzer import analyze_photo
from services.similarity_detector import group_similar_photos
from services.quality_scorer import calculate_quality_score
from services.sampling_service import smart_sample_session
from models.photo import get_photos_by_session
from models.photo_analysis import upsert_photo_analysis

logger = logging.getLogger(__name__)


class AnalysisPhase(Enum):
    """Analysis pipeline phases."""
    IDLE = "idle"
    SCANNING = "scanning"
    CLUSTERING = "clustering"
    ANALYZING_QUALITY = "analyzing_quality"
    GROUPING_SIMILAR = "grouping_similar"
    CALCULATING_SCORES = "calculating_scores"
    SAMPLING = "sampling"
    COMPLETE = "complete"
    ERROR = "error"


class AnalysisProgress:
    """Tracks analysis progress for a session."""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.phase = AnalysisPhase.IDLE
        self.current_step = 0
        self.total_steps = 0
        self.percentage = 0.0
        self.message = ""
        self.error = None
        self.started_at = None
        self.completed_at = None
        self.eta_seconds = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            'session_id': self.session_id,
            'phase': self.phase.value,
            'current_step': self.current_step,
            'total_steps': self.total_steps,
            'percentage': round(self.percentage, 2),
            'message': self.message,
            'error': self.error,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'eta_seconds': self.eta_seconds
        }


class AnalysisPipeline:
    """
    Orchestrates the complete analysis pipeline for a session.
    
    Phases:
    1. SCANNING - Scan directory and catalog photos
    2. CLUSTERING - Group photos by timestamp (DBSCAN)
    3. ANALYZING_QUALITY - Detect blur and faces
    4. GROUPING_SIMILAR - Find similar photos using perceptual hashing
    5. CALCULATING_SCORES - Calculate composite quality scores
    6. SAMPLING - Smart sample to reduce review set
    """
    
    def __init__(self):
        self._progress_store: Dict[str, AnalysisProgress] = {}
    
    def get_progress(self, session_id: str) -> Optional[AnalysisProgress]:
        """Get current progress for a session."""
        return self._progress_store.get(session_id)
    
    def _update_progress(
        self,
        session_id: str,
        phase: AnalysisPhase,
        current_step: int,
        total_steps: int,
        message: str,
        callback: Optional[Callable] = None
    ):
        """Update progress and invoke callback if provided."""
        progress = self._progress_store.get(session_id)
        if progress is None:
            progress = AnalysisProgress(session_id)
            self._progress_store[session_id] = progress
        
        progress.phase = phase
        progress.current_step = current_step
        progress.total_steps = total_steps
        progress.percentage = (current_step / total_steps * 100) if total_steps > 0 else 0
        progress.message = message
        
        # Calculate ETA (simple estimation based on elapsed time)
        if progress.started_at and current_step > 0:
            elapsed = (datetime.now() - progress.started_at).total_seconds()
            steps_remaining = total_steps - current_step
            if steps_remaining > 0:
                progress.eta_seconds = int((elapsed / current_step) * steps_remaining)
        
        logger.info(f"[{session_id}] {phase.value}: {message} ({current_step}/{total_steps})")
        
        if callback:
            callback(progress)
    
    def _handle_error(
        self,
        session_id: str,
        error: Exception,
        callback: Optional[Callable] = None
    ):
        """Handle pipeline error."""
        progress = self._progress_store.get(session_id)
        if progress:
            progress.phase = AnalysisPhase.ERROR
            progress.error = str(error)
            progress.completed_at = datetime.now()
            
            if callback:
                callback(progress)
        
        logger.error(f"[{session_id}] Pipeline error: {error}", exc_info=True)
    
    def run_complete_analysis(
        self,
        session_id: str,
        progress_callback: Optional[Callable] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Run complete analysis pipeline for a session.
        
        Args:
            session_id: Session ID to analyze
            progress_callback: Optional callback for progress updates
            options: Optional configuration dict:
                - epsilon_minutes: Clustering time gap (default: 30)
                - min_samples: Min photos per cluster (default: 3)
                - blur_threshold: Blur detection threshold (default: 100)
                - similarity_threshold: Hamming distance threshold (default: 10)
                - target_count: Sampling target count (default: 500)
                - min_per_cluster: Min samples per cluster (default: 5)
        
        Returns:
            True if successful, False if error
        """
        options = options or {}
        
        # Initialize progress
        progress = AnalysisProgress(session_id)
        progress.started_at = datetime.now()
        self._progress_store[session_id] = progress
        
        try:
            # Get session
            session = get_session(session_id)
            if session is None:
                raise ValueError(f"Session not found: {session_id}")
            
            # Update session status to ANALYZING
            update_session(session_id, status=SessionStatus.ANALYZING)
            
            # Phase 1: Scan photos
            self._update_progress(
                session_id, AnalysisPhase.SCANNING, 0, 6,
                "Scanning photo directory...", progress_callback
            )
            
            scan_stats = scan_directory(session_id, session.photo_dir)
            
            if scan_stats.total_processed == 0:
                raise ValueError("No photos found in directory")
            
            # Update session with photo count
            update_session(session_id, total_photos=scan_stats.total_processed)
            
            self._update_progress(
                session_id, AnalysisPhase.SCANNING, 1, 6,
                f"Scanned {scan_stats.total_processed} photos", progress_callback
            )
            
            # Phase 2: Cluster photos
            self._update_progress(
                session_id, AnalysisPhase.CLUSTERING, 1, 6,
                "Clustering photos by timestamp...", progress_callback
            )
            
            epsilon_minutes = options.get('epsilon_minutes', 30)
            min_samples = options.get('min_samples', 3)
            
            cluster_stats = cluster_session_photos(
                session_id,
                epsilon_minutes=epsilon_minutes,
                min_samples=min_samples
            )
            
            self._update_progress(
                session_id, AnalysisPhase.CLUSTERING, 2, 6,
                f"Created {cluster_stats['total_clusters']} clusters", progress_callback
            )
            
            # Phase 3: Analyze quality (blur and faces)
            self._update_progress(
                session_id, AnalysisPhase.ANALYZING_QUALITY, 2, 6,
                "Analyzing photo quality...", progress_callback
            )
            
            photos = get_photos_by_session(session_id)
            blur_threshold = options.get('blur_threshold', 100)
            
            for idx, photo in enumerate(photos):
                try:
                    analysis = analyze_photo(
                        photo.file_path,
                        blur_threshold=blur_threshold
                    )
                    
                    # Store analysis results
                    upsert_photo_analysis(
                        photo_id=photo.id,
                        blur_score=analysis['blur_score'],
                        is_blurry=analysis['is_blurry'],
                        face_count=analysis['face_count'],
                        perceptual_hash=analysis['perceptual_hash']
                    )
                    
                    # Update progress every 50 photos
                    if (idx + 1) % 50 == 0:
                        msg = f"Analyzed {idx + 1}/{len(photos)} photos"
                        self._update_progress(
                            session_id, AnalysisPhase.ANALYZING_QUALITY,
                            2, 6, msg, progress_callback
                        )
                
                except Exception as e:
                    logger.warning(f"Failed to analyze photo {photo.file_path}: {e}")
                    continue
            
            self._update_progress(
                session_id, AnalysisPhase.ANALYZING_QUALITY, 3, 6,
                f"Analyzed {len(photos)} photos", progress_callback
            )
            
            # Phase 4: Group similar photos
            self._update_progress(
                session_id, AnalysisPhase.GROUPING_SIMILAR, 3, 6,
                "Grouping similar photos...", progress_callback
            )
            
            similarity_threshold = options.get('similarity_threshold', 10)
            similar_stats = group_similar_photos(
                session_id,
                hamming_threshold=similarity_threshold
            )
            
            self._update_progress(
                session_id, AnalysisPhase.GROUPING_SIMILAR, 4, 6,
                f"Found {similar_stats['total_groups']} similar groups", progress_callback
            )
            
            # Phase 5: Calculate quality scores
            self._update_progress(
                session_id, AnalysisPhase.CALCULATING_SCORES, 4, 6,
                "Calculating quality scores...", progress_callback
            )
            
            for photo in photos:
                try:
                    score = calculate_quality_score(photo.id)
                    # Score is already stored by calculate_quality_score
                except Exception as e:
                    logger.warning(f"Failed to calculate score for {photo.id}: {e}")
                    continue
            
            self._update_progress(
                session_id, AnalysisPhase.CALCULATING_SCORES, 5, 6,
                "Quality scores calculated", progress_callback
            )
            
            # Phase 6: Smart sampling
            self._update_progress(
                session_id, AnalysisPhase.SAMPLING, 5, 6,
                "Running smart sampling...", progress_callback
            )
            
            target_count = options.get('target_count', 500)
            min_per_cluster = options.get('min_per_cluster', 5)
            
            sampling_stats = smart_sample_session(
                session_id,
                target_count=target_count,
                min_per_cluster=min_per_cluster
            )
            
            self._update_progress(
                session_id, AnalysisPhase.SAMPLING, 6, 6,
                f"Selected {sampling_stats['total_sampled']} photos for review", progress_callback
            )
            
            # Mark as complete
            progress.phase = AnalysisPhase.COMPLETE
            progress.current_step = 6
            progress.total_steps = 6
            progress.percentage = 100.0
            progress.message = "Analysis complete"
            progress.completed_at = datetime.now()
            progress.eta_seconds = 0
            
            # Update session status to READY
            update_session(session_id, status=SessionStatus.READY)
            
            if progress_callback:
                progress_callback(progress)
            
            logger.info(f"[{session_id}] Analysis pipeline completed successfully")
            return True
        
        except Exception as e:
            self._handle_error(session_id, e, progress_callback)
            
            # Update session status back to CREATED on error
            try:
                update_session(session_id, status=SessionStatus.CREATED)
            except:
                pass
            
            return False
    
    def clear_progress(self, session_id: str):
        """Clear stored progress for a session."""
        if session_id in self._progress_store:
            del self._progress_store[session_id]


# Global pipeline instance
_pipeline_instance = None


def get_analysis_pipeline() -> AnalysisPipeline:
    """Get the global analysis pipeline instance."""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = AnalysisPipeline()
    return _pipeline_instance
