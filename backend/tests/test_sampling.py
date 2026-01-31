"""
Tests for sampling service.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from services.sampling_service import (
    calculate_cluster_importance,
    allocate_sample_counts,
    select_samples_from_cluster,
    smart_sample_session,
    get_sampling_statistics,
    _adjust_allocation
)


class TestCalculateClusterImportance:
    """Tests for cluster importance calculation."""
    
    def test_importance_with_typical_cluster(self):
        """Test importance calculation for typical cluster."""
        cluster_id = "cluster-1"
        photos = [{'id': f'photo-{i}'} for i in range(100)]
        total_photos = 1000
        
        result = calculate_cluster_importance(
            cluster_id, photos, total_photos, total_duration_minutes=0
        )
        
        assert result['cluster_id'] == cluster_id
        assert result['photo_count'] == 100
        assert result['size_ratio'] == 0.1
        assert result['duration_ratio'] == 0.1
        # importance = 0.7 * 0.1 + 0.3 * 0.1 = 0.1
        assert abs(result['importance_score'] - 0.1) < 0.001
    
    def test_importance_with_small_cluster(self):
        """Test importance calculation for small cluster."""
        cluster_id = "cluster-2"
        photos = [{'id': f'photo-{i}'} for i in range(10)]
        total_photos = 1000
        
        result = calculate_cluster_importance(
            cluster_id, photos, total_photos, total_duration_minutes=0
        )
        
        assert result['photo_count'] == 10
        assert result['size_ratio'] == 0.01
        # importance = 0.7 * 0.01 + 0.3 * 0.01 = 0.01
        assert abs(result['importance_score'] - 0.01) < 0.001
    
    def test_importance_with_large_cluster(self):
        """Test importance calculation for large cluster."""
        cluster_id = "cluster-3"
        photos = [{'id': f'photo-{i}'} for i in range(500)]
        total_photos = 1000
        
        result = calculate_cluster_importance(
            cluster_id, photos, total_photos, total_duration_minutes=0
        )
        
        assert result['photo_count'] == 500
        assert result['size_ratio'] == 0.5
        # importance = 0.7 * 0.5 + 0.3 * 0.5 = 0.5
        assert abs(result['importance_score'] - 0.5) < 0.001
    
    def test_importance_with_empty_cluster(self):
        """Test importance calculation for empty cluster."""
        cluster_id = "cluster-4"
        photos = []
        total_photos = 1000
        
        result = calculate_cluster_importance(
            cluster_id, photos, total_photos, total_duration_minutes=0
        )
        
        assert result['photo_count'] == 0
        assert result['importance_score'] == 0.0
    
    def test_importance_with_zero_total(self):
        """Test importance calculation when total photos is zero."""
        cluster_id = "cluster-5"
        photos = [{'id': 'photo-1'}]
        total_photos = 0
        
        result = calculate_cluster_importance(
            cluster_id, photos, total_photos, total_duration_minutes=0
        )
        
        assert result['importance_score'] == 0.0


class TestAllocateSampleCounts:
    """Tests for proportional allocation."""
    
    def test_allocation_with_equal_importance(self):
        """Test allocation with equal importance clusters."""
        cluster_importance = {
            'cluster-1': {'importance_score': 0.25, 'photo_count': 250},
            'cluster-2': {'importance_score': 0.25, 'photo_count': 250},
            'cluster-3': {'importance_score': 0.25, 'photo_count': 250},
            'cluster-4': {'importance_score': 0.25, 'photo_count': 250}
        }
        
        allocation = allocate_sample_counts(cluster_importance, target_count=100, min_per_cluster=5)
        
        # Should allocate ~25 per cluster
        assert sum(allocation.values()) == 100
        for cluster_id, count in allocation.items():
            assert 20 <= count <= 30  # Allow some variation due to rounding
    
    def test_allocation_respects_minimum(self):
        """Test that allocation respects minimum per cluster."""
        cluster_importance = {
            'cluster-1': {'importance_score': 0.01, 'photo_count': 10},
            'cluster-2': {'importance_score': 0.99, 'photo_count': 990}
        }
        
        allocation = allocate_sample_counts(cluster_importance, target_count=100, min_per_cluster=5)
        
        # Small cluster should get at least minimum
        assert allocation['cluster-1'] >= 5
        # Large cluster should get most of the rest
        assert allocation['cluster-2'] >= 90
    
    def test_allocation_respects_cluster_size(self):
        """Test that allocation doesn't exceed cluster size."""
        cluster_importance = {
            'cluster-1': {'importance_score': 0.9, 'photo_count': 10},
            'cluster-2': {'importance_score': 0.1, 'photo_count': 1000}
        }
        
        allocation = allocate_sample_counts(cluster_importance, target_count=100, min_per_cluster=5)
        
        # Can't allocate more than cluster has
        assert allocation['cluster-1'] <= 10
        # Excess should go to other clusters
        assert allocation['cluster-2'] >= 90
    
    def test_allocation_with_varied_sizes(self):
        """Test allocation with clusters of varied sizes."""
        cluster_importance = {
            'cluster-1': {'importance_score': 0.5, 'photo_count': 500},
            'cluster-2': {'importance_score': 0.3, 'photo_count': 300},
            'cluster-3': {'importance_score': 0.2, 'photo_count': 200}
        }
        
        allocation = allocate_sample_counts(cluster_importance, target_count=100, min_per_cluster=5)
        
        # Total should match target (±10%)
        total = sum(allocation.values())
        assert 90 <= total <= 110
        
        # Proportions should be roughly respected
        assert allocation['cluster-1'] > allocation['cluster-2']
        assert allocation['cluster-2'] > allocation['cluster-3']
    
    def test_allocation_empty_importance(self):
        """Test allocation with empty importance dict."""
        cluster_importance = {}
        
        allocation = allocate_sample_counts(cluster_importance, target_count=100, min_per_cluster=5)
        
        assert allocation == {}


class TestSelectSamplesFromCluster:
    """Tests for quality-based selection."""
    
    def test_selection_by_quality(self):
        """Test that selection picks highest quality photos."""
        photos = [
            {'id': 'photo-1', 'quality_score': 90, 'similar_group_id': None},
            {'id': 'photo-2', 'quality_score': 80, 'similar_group_id': None},
            {'id': 'photo-3', 'quality_score': 70, 'similar_group_id': None},
            {'id': 'photo-4', 'quality_score': 60, 'similar_group_id': None},
            {'id': 'photo-5', 'quality_score': 50, 'similar_group_id': None}
        ]
        
        selected = select_samples_from_cluster(photos, n_samples=3)
        
        assert len(selected) == 3
        assert 'photo-1' in selected
        assert 'photo-2' in selected
        assert 'photo-3' in selected
    
    def test_selection_handles_similar_groups(self):
        """Test that selection only picks one from each similar group."""
        photos = [
            {'id': 'photo-1', 'quality_score': 90, 'similar_group_id': 'group-1'},
            {'id': 'photo-2', 'quality_score': 85, 'similar_group_id': 'group-1'},
            {'id': 'photo-3', 'quality_score': 80, 'similar_group_id': 'group-2'},
            {'id': 'photo-4', 'quality_score': 75, 'similar_group_id': 'group-2'},
            {'id': 'photo-5', 'quality_score': 70, 'similar_group_id': None}
        ]
        
        selected = select_samples_from_cluster(photos, n_samples=3)
        
        assert len(selected) == 3
        # Should pick best from each group
        assert 'photo-1' in selected  # Best from group-1
        assert 'photo-3' in selected  # Best from group-2
        assert 'photo-5' in selected  # No group
        # Should NOT pick second from same group
        assert 'photo-2' not in selected
        assert 'photo-4' not in selected
    
    def test_selection_with_no_samples(self):
        """Test selection when n_samples is 0."""
        photos = [
            {'id': 'photo-1', 'quality_score': 90, 'similar_group_id': None}
        ]
        
        selected = select_samples_from_cluster(photos, n_samples=0)
        
        assert len(selected) == 0
    
    def test_selection_with_empty_list(self):
        """Test selection with empty photo list."""
        photos = []
        
        selected = select_samples_from_cluster(photos, n_samples=5)
        
        assert len(selected) == 0
    
    def test_selection_more_samples_than_available(self):
        """Test selection when n_samples exceeds available unique photos."""
        photos = [
            {'id': 'photo-1', 'quality_score': 90, 'similar_group_id': 'group-1'},
            {'id': 'photo-2', 'quality_score': 85, 'similar_group_id': 'group-1'},
            {'id': 'photo-3', 'quality_score': 80, 'similar_group_id': None}
        ]
        
        # Request 5 but only 2 unique groups available
        selected = select_samples_from_cluster(photos, n_samples=5)
        
        # Should return only 2 (best from each group)
        assert len(selected) == 2
        assert 'photo-1' in selected
        assert 'photo-3' in selected


class TestAdjustAllocation:
    """Tests for allocation adjustment."""
    
    def test_adjust_when_over_target(self):
        """Test adjustment when allocation is over target."""
        allocation = {
            'cluster-1': 50,
            'cluster-2': 40,
            'cluster-3': 30
        }
        importance = {
            'cluster-1': {'importance_score': 0.5},
            'cluster-2': {'importance_score': 0.3},
            'cluster-3': {'importance_score': 0.2}
        }
        
        _adjust_allocation(allocation, importance, target=100, current=120, min_per_cluster=5)
        
        # Should reduce to target
        assert sum(allocation.values()) == 100
        # Should reduce from least important first
        assert allocation['cluster-1'] >= allocation['cluster-3']
    
    def test_adjust_when_under_target(self):
        """Test adjustment when allocation is under target."""
        allocation = {
            'cluster-1': 30,
            'cluster-2': 25,
            'cluster-3': 20
        }
        importance = {
            'cluster-1': {'importance_score': 0.5, 'photo_count': 100},
            'cluster-2': {'importance_score': 0.3, 'photo_count': 100},
            'cluster-3': {'importance_score': 0.2, 'photo_count': 100}
        }
        
        _adjust_allocation(allocation, importance, target=100, current=75, min_per_cluster=5)
        
        # Should increase to target
        assert sum(allocation.values()) == 100
        # Should add to most important first
        assert allocation['cluster-1'] > 30
    
    def test_adjust_when_at_target(self):
        """Test adjustment when allocation is already at target."""
        allocation = {
            'cluster-1': 50,
            'cluster-2': 30,
            'cluster-3': 20
        }
        importance = {
            'cluster-1': {'importance_score': 0.5},
            'cluster-2': {'importance_score': 0.3},
            'cluster-3': {'importance_score': 0.2}
        }
        
        original = allocation.copy()
        _adjust_allocation(allocation, importance, target=100, current=100, min_per_cluster=5)
        
        # Should not change
        assert allocation == original


@patch('services.sampling_service.get_clusters_by_session')
@patch('services.sampling_service.get_photos_by_session')
@patch('services.sampling_service.get_photo_analysis')
@patch('services.sampling_service._update_sampled_flags')
@patch('services.sampling_service._update_cluster_sampled_counts')
class TestSmartSampleSession:
    """Tests for main smart sampling orchestrator."""
    
    def test_smart_sample_success(
        self, mock_update_counts, mock_update_flags, 
        mock_get_analysis, mock_get_photos, mock_get_clusters
    ):
        """Test successful smart sampling."""
        # Mock clusters
        cluster1 = Mock()
        cluster1.id = 'cluster-1'
        cluster2 = Mock()
        cluster2.id = 'cluster-2'
        mock_get_clusters.return_value = [cluster1, cluster2]
        
        # Mock photos
        photo1 = Mock()
        photo1.id = 'photo-1'
        photo2 = Mock()
        photo2.id = 'photo-2'
        photo3 = Mock()
        photo3.id = 'photo-3'
        photo4 = Mock()
        photo4.id = 'photo-4'
        
        mock_get_photos.side_effect = [
            [photo1, photo2],  # Cluster 1
            [photo3, photo4]   # Cluster 2
        ]
        
        # Mock analysis
        analysis1 = Mock()
        analysis1.quality_score = 90
        analysis1.similar_group_id = None
        analysis1.face_count = 2
        analysis1.is_blurry = False
        
        analysis2 = Mock()
        analysis2.quality_score = 80
        analysis2.similar_group_id = None
        analysis2.face_count = 1
        analysis2.is_blurry = False
        
        mock_get_analysis.side_effect = [
            analysis1, analysis2, analysis1, analysis2
        ]
        
        result = smart_sample_session('session-123', target_count=2, min_per_cluster=1)
        
        assert result['success'] is True
        assert result['total_photos'] == 4
        assert result['sampled_count'] == 2
        assert result['cluster_count'] == 2
        assert mock_update_flags.called
        assert mock_update_counts.called
    
    def test_smart_sample_no_clusters(
        self, mock_update_counts, mock_update_flags, 
        mock_get_analysis, mock_get_photos, mock_get_clusters
    ):
        """Test smart sampling with no clusters."""
        mock_get_clusters.return_value = []
        
        result = smart_sample_session('session-123', target_count=500)
        
        assert result['success'] is False
        assert 'No clusters found' in result['error']
        assert result['sampled_count'] == 0


@patch('services.sampling_service.get_db')
class TestGetSamplingStatistics:
    """Tests for sampling statistics retrieval."""
    
    def test_get_statistics(self, mock_get_db):
        """Test getting sampling statistics."""
        # Mock database
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_get_db.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor
        
        # Mock query results
        mock_cursor.fetchone.side_effect = [
            [1000],  # Total photos
            [500],   # Sampled count
            [10]     # Cluster count
        ]
        mock_cursor.fetchall.return_value = [
            [50], [45], [60], [55], [48]  # Allocations per cluster
        ]
        
        stats = get_sampling_statistics('session-123')
        
        assert stats['total_photos'] == 1000
        assert stats['sampled_count'] == 500
        assert stats['reduction_percent'] == 50.0
        assert stats['cluster_count'] == 10
        assert stats['min_allocation'] == 45
        assert stats['max_allocation'] == 60


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
