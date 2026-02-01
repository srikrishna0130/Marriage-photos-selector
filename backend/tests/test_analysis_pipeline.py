"""
Tests for Analysis Pipeline Orchestrator
"""

import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from models.database import init_db, get_db
from models.session import create_session, get_session, SessionStatus
from models.photo import create_photo
from models.photo_analysis import get_photo_analysis
from services.analysis_pipeline import (
    AnalysisPipeline, AnalysisPhase, AnalysisProgress,
    get_analysis_pipeline
)


class MockScanStatistics:
    """Mock scan statistics that works with SQL."""
    def __init__(self, total_processed=0):
        self.total_processed = total_processed
        self.total_found = total_processed
        self.total_skipped = 0
        self.total_errors = 0


class TestAnalysisProgress(unittest.TestCase):
    """Test AnalysisProgress class."""
    
    def test_initialization(self):
        """Test progress initialization."""
        progress = AnalysisProgress("session-123")
        
        self.assertEqual(progress.session_id, "session-123")
        self.assertEqual(progress.phase, AnalysisPhase.IDLE)
        self.assertEqual(progress.current_step, 0)
        self.assertEqual(progress.total_steps, 0)
        self.assertEqual(progress.percentage, 0.0)
        self.assertEqual(progress.message, "")
        self.assertIsNone(progress.error)
        self.assertIsNone(progress.started_at)
        self.assertIsNone(progress.completed_at)
    
    def test_to_dict(self):
        """Test conversion to dictionary."""
        progress = AnalysisProgress("session-123")
        progress.phase = AnalysisPhase.SCANNING
        progress.current_step = 2
        progress.total_steps = 6
        progress.percentage = 33.33
        progress.message = "Scanning photos..."
        progress.started_at = datetime(2024, 1, 1, 12, 0, 0)
        
        result = progress.to_dict()
        
        self.assertEqual(result['session_id'], "session-123")
        self.assertEqual(result['phase'], "scanning")
        self.assertEqual(result['current_step'], 2)
        self.assertEqual(result['total_steps'], 6)
        self.assertEqual(result['percentage'], 33.33)
        self.assertEqual(result['message'], "Scanning photos...")
        self.assertEqual(result['started_at'], "2024-01-01T12:00:00")
        self.assertIsNone(result['completed_at'])


class TestAnalysisPipeline(unittest.TestCase):
    """Test AnalysisPipeline class."""
    
    def setUp(self):
        """Set up test database and temp directory."""
        from models.database import close_db
        # Close any existing connection first
        close_db()
        
        self.db_fd, self.db_path = tempfile.mkstemp()
        init_db(self.db_path)
        
        self.temp_dir = tempfile.mkdtemp()
        self.pipeline = AnalysisPipeline()
    
    def tearDown(self):
        """Clean up test database and temp directory."""
        import os
        from models.database import close_db
        
        # Close database connection before cleaning up
        close_db()
        
        os.close(self.db_fd)
        try:
            os.unlink(self.db_path)
        except PermissionError:
            # On Windows, database file may still be locked - skip deletion
            pass
        shutil.rmtree(self.temp_dir)
    
    def test_get_progress_no_data(self):
        """Test getting progress when no data exists."""
        progress = self.pipeline.get_progress("nonexistent")
        self.assertIsNone(progress)
    
    def test_update_progress(self):
        """Test updating progress."""
        session_id = "test-session"
        callback_data = []
        
        def callback(progress):
            callback_data.append(progress.to_dict())
        
        self.pipeline._update_progress(
            session_id,
            AnalysisPhase.SCANNING,
            1, 6,
            "Scanning...",
            callback
        )
        
        progress = self.pipeline.get_progress(session_id)
        self.assertIsNotNone(progress)
        self.assertEqual(progress.phase, AnalysisPhase.SCANNING)
        self.assertEqual(progress.current_step, 1)
        self.assertEqual(progress.total_steps, 6)
        self.assertAlmostEqual(progress.percentage, 16.67, places=1)
        
        # Check callback was invoked
        self.assertEqual(len(callback_data), 1)
        self.assertEqual(callback_data[0]['phase'], "scanning")
    
    def test_handle_error(self):
        """Test error handling."""
        session_id = "test-session"
        
        # Initialize progress first
        self.pipeline._update_progress(
            session_id,
            AnalysisPhase.SCANNING,
            1, 6,
            "Scanning...",
            None
        )
        
        # Trigger error
        error = ValueError("Test error")
        self.pipeline._handle_error(session_id, error, None)
        
        progress = self.pipeline.get_progress(session_id)
        self.assertEqual(progress.phase, AnalysisPhase.ERROR)
        self.assertEqual(progress.error, "Test error")
        self.assertIsNotNone(progress.completed_at)
    
    def test_clear_progress(self):
        """Test clearing progress."""
        session_id = "test-session"
        
        self.pipeline._update_progress(
            session_id,
            AnalysisPhase.SCANNING,
            1, 6,
            "Scanning...",
            None
        )
        
        self.assertIsNotNone(self.pipeline.get_progress(session_id))
        
        self.pipeline.clear_progress(session_id)
        
        self.assertIsNone(self.pipeline.get_progress(session_id))
    
    @patch('services.analysis_pipeline.scan_directory')
    @patch('services.analysis_pipeline.cluster_session_photos')
    @patch('services.analysis_pipeline.analyze_photo')
    @patch('services.analysis_pipeline.group_similar_photos')
    @patch('services.analysis_pipeline.calculate_quality_score')
    @patch('services.analysis_pipeline.smart_sample_session')
    @patch('services.analysis_pipeline.get_photos_by_session')
    def test_run_complete_analysis_success(
        self,
        mock_get_photos,
        mock_sample,
        mock_score,
        mock_similar,
        mock_analyze,
        mock_cluster,
        mock_scan
    ):
        """Test successful complete analysis run."""
        # Create test session
        session = create_session("Test", self.temp_dir)
        
        # Mock return values
        mock_scan.return_value = Mock(total_processed=10)
        mock_cluster.return_value = {'total_clusters': 3, 'outliers': 1}
        mock_analyze.return_value = {
            'blur_score': 200.0,
            'is_blurry': False,
            'face_count': 2,
            'perceptual_hash': 'abc123'
        }
        mock_similar.return_value = {'total_groups': 2}
        mock_score.return_value = 75.0
        mock_sample.return_value = {'total_sampled': 5}
        mock_get_photos.return_value = []
        
        # Track callback invocations
        callbacks = []
        
        def callback(progress):
            callbacks.append({
                'phase': progress.phase.value,
                'percentage': progress.percentage
            })
        
        # Run pipeline
        result = self.pipeline.run_complete_analysis(
            session.id,
            progress_callback=callback
        )
        
        # Verify success
        self.assertTrue(result)
        
        # Verify progress tracking
        progress = self.pipeline.get_progress(session.id)
        self.assertEqual(progress.phase, AnalysisPhase.COMPLETE)
        self.assertEqual(progress.percentage, 100.0)
        
        # Verify session status updated
        updated_session = get_session(session.id)
        self.assertEqual(updated_session.status, SessionStatus.READY)
        
        # Verify all phases were tracked
        phase_names = [c['phase'] for c in callbacks]
        self.assertIn('scanning', phase_names)
        self.assertIn('clustering', phase_names)
        self.assertIn('analyzing_quality', phase_names)
        self.assertIn('grouping_similar', phase_names)
        self.assertIn('calculating_scores', phase_names)
        self.assertIn('sampling', phase_names)
        self.assertIn('complete', phase_names)
    
    @patch('services.analysis_pipeline.scan_directory')
    def test_run_complete_analysis_no_photos(self, mock_scan):
        """Test analysis with no photos found."""
        session = create_session("Test", self.temp_dir)
        
        # Mock scan returning no photos
        mock_scan.return_value = Mock(total_processed=0)
        
        result = self.pipeline.run_complete_analysis(session.id)
        
        # Should fail
        self.assertFalse(result)
        
        # Verify error state
        progress = self.pipeline.get_progress(session.id)
        self.assertEqual(progress.phase, AnalysisPhase.ERROR)
        self.assertIn("No photos found", progress.error)
        
        # Session should be back to CREATED
        updated_session = get_session(session.id)
        self.assertEqual(updated_session.status, SessionStatus.CREATED)
    
    def test_run_complete_analysis_invalid_session(self):
        """Test analysis with invalid session ID."""
        result = self.pipeline.run_complete_analysis("invalid-id")
        
        self.assertFalse(result)
        
        progress = self.pipeline.get_progress("invalid-id")
        self.assertEqual(progress.phase, AnalysisPhase.ERROR)
        self.assertIn("Session not found", progress.error)
    
    @patch('services.analysis_pipeline.scan_directory')
    @patch('services.analysis_pipeline.cluster_session_photos')
    def test_run_complete_analysis_clustering_error(
        self,
        mock_cluster,
        mock_scan
    ):
        """Test error handling during clustering phase."""
        session = create_session("Test", self.temp_dir)
        
        # Mock scan succeeding
        mock_scan.return_value = Mock(total_processed=10)
        
        # Mock cluster failing
        mock_cluster.side_effect = Exception("Clustering failed")
        
        result = self.pipeline.run_complete_analysis(session.id)
        
        # Should fail
        self.assertFalse(result)
        
        # Verify error captured
        progress = self.pipeline.get_progress(session.id)
        self.assertEqual(progress.phase, AnalysisPhase.ERROR)
        self.assertIn("Clustering failed", progress.error)
        
        # Session should be back to CREATED
        updated_session = get_session(session.id)
        self.assertEqual(updated_session.status, SessionStatus.CREATED)
    
    @patch('services.analysis_pipeline.scan_directory')
    @patch('services.analysis_pipeline.cluster_session_photos')
    @patch('services.analysis_pipeline.analyze_photo')
    @patch('services.analysis_pipeline.get_photos_by_session')
    def test_run_complete_analysis_with_options(
        self,
        mock_get_photos,
        mock_analyze,
        mock_cluster,
        mock_scan
    ):
        """Test analysis with custom options."""
        session = create_session("Test", self.temp_dir)
        
        # Mock return values
        mock_scan.return_value = Mock(total_processed=10)
        mock_cluster.return_value = {'total_clusters': 3}
        mock_analyze.return_value = {
            'blur_score': 200.0,
            'is_blurry': False,
            'face_count': 2,
            'perceptual_hash': 'abc123'
        }
        mock_get_photos.return_value = []
        
        # Custom options
        options = {
            'epsilon_minutes': 45,
            'min_samples': 5,
            'blur_threshold': 150,
            'similarity_threshold': 8,
            'target_count': 300,
            'min_per_cluster': 10
        }
        
        # Run with options (will fail at later stages but that's OK for this test)
        with patch('services.analysis_pipeline.group_similar_photos'):
            with patch('services.analysis_pipeline.calculate_quality_score'):
                with patch('services.analysis_pipeline.smart_sample_session') as mock_sample:
                    mock_sample.return_value = {'total_sampled': 300}
                    
                    result = self.pipeline.run_complete_analysis(
                        session.id,
                        options=options
                    )
        
        # Verify clustering was called with custom options
        mock_cluster.assert_called_once_with(
            session.id,
            epsilon_minutes=45,
            min_samples=5
        )


class TestGetAnalysisPipeline(unittest.TestCase):
    """Test global pipeline instance."""
    
    def test_get_analysis_pipeline(self):
        """Test getting the global pipeline instance."""
        pipeline1 = get_analysis_pipeline()
        pipeline2 = get_analysis_pipeline()
        
        # Should be the same instance
        self.assertIs(pipeline1, pipeline2)
        self.assertIsInstance(pipeline1, AnalysisPipeline)


if __name__ == '__main__':
    unittest.main()
