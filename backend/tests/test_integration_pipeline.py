"""
Integration Test for Complete Analysis Pipeline

Tests the full end-to-end analysis pipeline with real data.
"""

import unittest
import tempfile
import shutil
from pathlib import Path
from PIL import Image
import os

from models.database import init_db
from models.session import create_session, get_session, SessionStatus
from models.photo import get_photos_by_session
from models.cluster import get_clusters_by_session
from models.photo_analysis import get_analyses_by_session
from services.analysis_pipeline import get_analysis_pipeline


class TestAnalysisPipelineIntegration(unittest.TestCase):
    """Integration tests for the complete analysis pipeline."""
    
    @classmethod
    def setUpClass(cls):
        """Set up test database and sample photos."""
        cls.db_fd, cls.db_path = tempfile.mkstemp()
        init_db(cls.db_path)
        
        # Create temp directory with test photos
        cls.temp_dir = tempfile.mkdtemp()
        cls._create_test_photos()
    
    @classmethod
    def tearDownClass(cls):
        """Clean up test database and photos."""
        os.close(cls.db_fd)
        os.unlink(cls.db_path)
        shutil.rmtree(cls.temp_dir)
    
    @classmethod
    def _create_test_photos(cls):
        """Create test photos with different characteristics."""
        # Create photos in different time clusters
        # Cluster 1: Morning photos (10 photos)
        for i in range(10):
            img = Image.new('RGB', (800, 600), color=(i * 20, 100, 150))
            img.save(Path(cls.temp_dir) / f'morning_{i:03d}.jpg')
        
        # Cluster 2: Afternoon photos (15 photos)
        for i in range(15):
            img = Image.new('RGB', (800, 600), color=(150, i * 15, 100))
            img.save(Path(cls.temp_dir) / f'afternoon_{i:03d}.jpg')
        
        # Cluster 3: Evening photos (8 photos)
        for i in range(8):
            img = Image.new('RGB', (800, 600), color=(100, 150, i * 25))
            img.save(Path(cls.temp_dir) / f'evening_{i:03d}.jpg')
    
    def test_complete_pipeline_execution(self):
        """Test complete pipeline execution with real photos."""
        # Create session
        session = create_session("Integration Test", self.temp_dir)
        
        # Get pipeline
        pipeline = get_analysis_pipeline()
        
        # Track progress callbacks
        progress_updates = []
        
        def callback(progress):
            progress_updates.append({
                'phase': progress.phase.value,
                'percentage': progress.percentage,
                'message': progress.message
            })
        
        # Run complete analysis
        result = pipeline.run_complete_analysis(
            session.id,
            progress_callback=callback
        )
        
        # Verify success
        self.assertTrue(result, "Pipeline should complete successfully")
        
        # Verify progress tracking
        progress = pipeline.get_progress(session.id)
        self.assertIsNotNone(progress)
        self.assertEqual(progress.phase.value, 'complete')
        self.assertEqual(progress.percentage, 100.0)
        
        # Verify session status
        updated_session = get_session(session.id)
        self.assertEqual(updated_session.status, SessionStatus.READY)
        self.assertEqual(updated_session.total_photos, 33)  # 10 + 15 + 8
        
        # Verify photos were scanned
        photos = get_photos_by_session(session.id)
        self.assertEqual(len(photos), 33)
        
        # Verify clusters were created
        clusters = get_clusters_by_session(session.id)
        self.assertGreater(len(clusters), 0, "Should create at least one cluster")
        
        # Verify quality analysis
        analyses = get_analyses_by_session(session.id)
        self.assertEqual(len(analyses), 33)
        
        # Check that all photos have analysis data
        for analysis in analyses:
            self.assertIsNotNone(analysis.blur_score)
            self.assertIsNotNone(analysis.perceptual_hash)
            self.assertIsNotNone(analysis.quality_score)
        
        # Verify some photos were sampled
        sampled_photos = [p for p in photos if p.selection and p.selection.is_sampled]
        self.assertGreater(len(sampled_photos), 0, "Should sample some photos")
        self.assertLess(len(sampled_photos), len(photos), "Should not sample all photos")
        
        # Verify progress callbacks were invoked
        self.assertGreater(len(progress_updates), 0)
        
        # Check that all phases were tracked
        phases_tracked = set(update['phase'] for update in progress_updates)
        expected_phases = {
            'scanning', 'clustering', 'analyzing_quality',
            'grouping_similar', 'calculating_scores', 'sampling', 'complete'
        }
        self.assertTrue(
            expected_phases.issubset(phases_tracked),
            f"Missing phases: {expected_phases - phases_tracked}"
        )
    
    def test_pipeline_with_custom_options(self):
        """Test pipeline with custom analysis options."""
        session = create_session("Custom Options Test", self.temp_dir)
        
        pipeline = get_analysis_pipeline()
        
        # Custom options
        options = {
            'epsilon_minutes': 60,
            'min_samples': 2,
            'blur_threshold': 150,
            'similarity_threshold': 8,
            'target_count': 15,
            'min_per_cluster': 3
        }
        
        result = pipeline.run_complete_analysis(
            session.id,
            options=options
        )
        
        self.assertTrue(result)
        
        # Verify sampled count is close to target
        photos = get_photos_by_session(session.id)
        sampled = [p for p in photos if p.selection and p.selection.is_sampled]
        
        # Should be close to target_count (15), allowing some variance
        self.assertLessEqual(len(sampled), 20)
    
    def test_pipeline_error_recovery(self):
        """Test that pipeline handles errors gracefully."""
        # Create session with non-existent directory
        session = create_session("Error Test", "/nonexistent/path")
        
        pipeline = get_analysis_pipeline()
        
        result = pipeline.run_complete_analysis(session.id)
        
        # Should fail gracefully
        self.assertFalse(result)
        
        # Verify error state
        progress = pipeline.get_progress(session.id)
        self.assertEqual(progress.phase.value, 'error')
        self.assertIsNotNone(progress.error)
        
        # Session should be back to CREATED
        updated_session = get_session(session.id)
        self.assertEqual(updated_session.status, SessionStatus.CREATED)
    
    def test_pipeline_idempotency(self):
        """Test that running pipeline twice on same session is safe."""
        session = create_session("Idempotency Test", self.temp_dir)
        
        pipeline = get_analysis_pipeline()
        
        # Run first time
        result1 = pipeline.run_complete_analysis(session.id)
        self.assertTrue(result1)
        
        photos_after_first = get_photos_by_session(session.id)
        clusters_after_first = get_clusters_by_session(session.id)
        
        # Clear progress
        pipeline.clear_progress(session.id)
        
        # Run second time
        result2 = pipeline.run_complete_analysis(session.id)
        self.assertTrue(result2)
        
        # Should have same results
        photos_after_second = get_photos_by_session(session.id)
        clusters_after_second = get_clusters_by_session(session.id)
        
        self.assertEqual(len(photos_after_first), len(photos_after_second))
        self.assertEqual(len(clusters_after_first), len(clusters_after_second))


if __name__ == '__main__':
    unittest.main()
