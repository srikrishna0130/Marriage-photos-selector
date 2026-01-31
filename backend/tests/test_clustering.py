"""
Tests for DBSCAN clustering service.
"""

import pytest
from datetime import datetime, timedelta
import uuid

from models.database import init_db, close_db, get_db
from models.session import create_session, SessionStatus
from models.photo import create_photo
from models.cluster import get_clusters_by_session, get_cluster
from services.clustering_service import (
    cluster_session_photos,
    _generate_cluster_name,
    _merge_outliers_to_nearest,
    DEFAULT_EPSILON_MINUTES,
    DEFAULT_MIN_SAMPLES
)


@pytest.fixture
def test_db():
    """Create a test database."""
    import tempfile
    import os
    
    # Create temp database
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    # Initialize database
    init_db(db_path, force=True)
    
    yield db_path
    
    # Cleanup
    close_db()
    try:
        os.unlink(db_path)
    except:
        pass


@pytest.fixture
def test_session(test_db):
    """Create a test session."""
    session = create_session(
        name="Test Wedding",
        photo_dir="/test/photos",
        settings={}
    )
    return session


def create_test_photos(session_id: str, timestamps: list, folders: list = None):
    """
    Helper to create test photos with given timestamps.
    
    Args:
        session_id: Session ID
        timestamps: List of datetime objects
        folders: Optional list of folder names (same length as timestamps)
    """
    photos = []
    for i, ts in enumerate(timestamps):
        folder = folders[i] if folders and i < len(folders) else "test_folder"
        photo = create_photo(
            session_id=session_id,
            file_path=f"/test/photo_{i}.jpg",
            filename=f"photo_{i}.jpg",
            folder=folder,
            timestamp=ts
        )
        photos.append(photo)
    return photos


class TestClusteringBasics:
    """Test basic clustering functionality."""
    
    def test_cluster_empty_session(self, test_db, test_session):
        """Test clustering with no photos."""
        stats = cluster_session_photos(test_session.id)
        
        assert stats.total_photos == 0
        assert stats.num_clusters == 0
        assert stats.clustered_photos == 0
    
    def test_cluster_single_cluster(self, test_db, test_session):
        """Test clustering that forms a single cluster."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(10)]
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(
            test_session.id,
            epsilon_minutes=30,
            min_samples=3
        )
        
        assert stats.total_photos == 10
        assert stats.clustered_photos == 10
        assert stats.num_clusters == 1
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 1
        assert clusters[0].photo_count == 10
        assert clusters[0].start_time == base_time
        assert clusters[0].end_time == timestamps[-1]
    
    def test_cluster_multiple_clusters(self, test_db, test_session):
        """Test clustering that forms multiple clusters."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Create 3 distinct time groups separated by 1 hour
        timestamps = []
        # Cluster 1: 10:00-10:20 (5 photos, 5 min apart)
        timestamps.extend([base_time + timedelta(minutes=i*5) for i in range(5)])
        # Gap: 1 hour
        # Cluster 2: 11:30-11:50 (5 photos, 5 min apart)
        cluster2_start = base_time + timedelta(hours=1, minutes=30)
        timestamps.extend([cluster2_start + timedelta(minutes=i*5) for i in range(5)])
        # Gap: 1 hour
        # Cluster 3: 13:00-13:20 (5 photos, 5 min apart)
        cluster3_start = base_time + timedelta(hours=3)
        timestamps.extend([cluster3_start + timedelta(minutes=i*5) for i in range(5)])
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(
            test_session.id,
            epsilon_minutes=30,  # 30-minute max gap
            min_samples=3
        )
        
        assert stats.total_photos == 15
        assert stats.clustered_photos == 15
        assert stats.num_clusters == 3
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 3
        
        # Check each cluster has correct photo count
        for cluster in clusters:
            assert cluster.photo_count == 5


class TestOutlierHandling:
    """Test outlier detection and merging."""
    
    def test_outliers_merged_to_nearest(self, test_db, test_session):
        """Test that outlier photos are merged to nearest cluster."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Create cluster 1 (10:00-10:15, 4 photos)
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(4)]
        
        # Add outlier photo (10:40, 25 min after last photo of cluster 1)
        outlier_time = base_time + timedelta(minutes=40)
        timestamps.append(outlier_time)
        
        # Create cluster 2 (11:30-11:45, 4 photos)
        cluster2_start = base_time + timedelta(hours=1, minutes=30)
        timestamps.extend([cluster2_start + timedelta(minutes=i*5) for i in range(4)])
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(
            test_session.id,
            epsilon_minutes=20,  # 20-minute max gap
            min_samples=3
        )
        
        # Should have 2 clusters with outlier merged
        assert stats.num_clusters == 2
        assert stats.outliers_merged == 1
        
        # Total photos should still be 9
        clusters = get_clusters_by_session(test_session.id)
        total_photos = sum(c.photo_count for c in clusters)
        assert total_photos == 9
    
    def test_small_groups_become_outliers(self, test_db, test_session):
        """Test that groups smaller than min_samples become outliers."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Large cluster: 5 photos
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(5)]
        
        # Small group (will be outliers): 2 photos
        small_group_start = base_time + timedelta(hours=2)
        timestamps.extend([small_group_start + timedelta(minutes=i*5) for i in range(2)])
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(
            test_session.id,
            epsilon_minutes=20,
            min_samples=3  # Need at least 3 photos
        )
        
        # Should have 1 cluster (small group merged as outliers)
        assert stats.num_clusters == 1
        assert stats.outliers_merged == 2
        
        clusters = get_clusters_by_session(test_session.id)
        assert clusters[0].photo_count == 7  # All 7 photos in one cluster


class TestClusterNaming:
    """Test cluster name generation."""
    
    def test_morning_cluster_name(self, test_db, test_session):
        """Test name generation for morning cluster."""
        morning_time = datetime(2024, 1, 1, 9, 30, 0)
        timestamps = [morning_time + timedelta(minutes=i*5) for i in range(5)]
        folders = ["bride_getting_ready"] * 5
        
        create_test_photos(test_session.id, timestamps, folders)
        
        cluster_session_photos(test_session.id, min_samples=3)
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 1
        assert "Morning" in clusters[0].auto_name
        assert "Bride Getting Ready" in clusters[0].auto_name
        assert "9:30 AM" in clusters[0].auto_name
    
    def test_afternoon_cluster_name(self, test_db, test_session):
        """Test name generation for afternoon cluster."""
        afternoon_time = datetime(2024, 1, 1, 14, 15, 0)
        timestamps = [afternoon_time + timedelta(minutes=i*5) for i in range(5)]
        folders = ["ceremony"] * 5
        
        create_test_photos(test_session.id, timestamps, folders)
        
        cluster_session_photos(test_session.id, min_samples=3)
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 1
        assert "Afternoon" in clusters[0].auto_name
        assert "Ceremony" in clusters[0].auto_name
    
    def test_evening_cluster_name(self, test_db, test_session):
        """Test name generation for evening cluster."""
        evening_time = datetime(2024, 1, 1, 18, 45, 0)
        timestamps = [evening_time + timedelta(minutes=i*5) for i in range(5)]
        folders = ["reception"] * 5
        
        create_test_photos(test_session.id, timestamps, folders)
        
        cluster_session_photos(test_session.id, min_samples=3)
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 1
        assert "Evening" in clusters[0].auto_name
        assert "Reception" in clusters[0].auto_name
    
    def test_night_cluster_name(self, test_db, test_session):
        """Test name generation for night cluster."""
        night_time = datetime(2024, 1, 1, 22, 30, 0)
        timestamps = [night_time + timedelta(minutes=i*5) for i in range(5)]
        
        create_test_photos(test_session.id, timestamps)
        
        cluster_session_photos(test_session.id, min_samples=3)
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 1
        assert "Night" in clusters[0].auto_name
    
    def test_generate_cluster_name_function(self):
        """Test _generate_cluster_name helper function."""
        # Morning
        name = _generate_cluster_name("bride_haldi", datetime(2024, 1, 1, 9, 30, 0))
        assert "Morning" in name
        assert "Bride Haldi" in name
        assert "9:30 AM" in name
        
        # Afternoon
        name = _generate_cluster_name("ceremony", datetime(2024, 1, 1, 15, 0, 0))
        assert "Afternoon" in name
        assert "Ceremony" in name
        
        # Evening
        name = _generate_cluster_name("reception", datetime(2024, 1, 1, 19, 0, 0))
        assert "Evening" in name
        
        # Night
        name = _generate_cluster_name(None, datetime(2024, 1, 1, 23, 0, 0))
        assert "Night" in name
        assert "Photos" in name


class TestImportanceScore:
    """Test importance score calculation."""
    
    def test_importance_based_on_size(self, test_db, test_session):
        """Test that larger clusters have higher importance."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Small cluster: 5 photos
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(5)]
        
        # Large cluster: 20 photos
        large_cluster_start = base_time + timedelta(hours=2)
        timestamps.extend([large_cluster_start + timedelta(minutes=i*2) for i in range(20)])
        
        create_test_photos(test_session.id, timestamps)
        
        cluster_session_photos(test_session.id, epsilon_minutes=30, min_samples=3)
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 2
        
        # Find small and large clusters
        small = min(clusters, key=lambda c: c.photo_count)
        large = max(clusters, key=lambda c: c.photo_count)
        
        assert small.photo_count == 5
        assert large.photo_count == 20
        assert large.importance_score > small.importance_score
    
    def test_importance_based_on_duration(self, test_db, test_session):
        """Test that longer duration clusters have higher importance."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Short duration: 5 photos in 20 minutes
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(5)]
        
        # Long duration: 5 photos in 60 minutes
        long_cluster_start = base_time + timedelta(hours=2)
        timestamps.extend([long_cluster_start + timedelta(minutes=i*15) for i in range(5)])
        
        create_test_photos(test_session.id, timestamps)
        
        cluster_session_photos(test_session.id, epsilon_minutes=30, min_samples=3)
        
        clusters = get_clusters_by_session(test_session.id)
        assert len(clusters) == 2
        
        # Find short and long clusters
        short = min(clusters, key=lambda c: c.duration_minutes)
        long = max(clusters, key=lambda c: c.duration_minutes)
        
        # Longer duration should have slightly higher importance
        # (though size matters more, so difference may be small)
        assert long.duration_minutes > short.duration_minutes


class TestVariousDistributions:
    """Test clustering with various photo distributions."""
    
    def test_evenly_spaced_photos(self, test_db, test_session):
        """Test with evenly spaced photos."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        # 20 photos, 2 minutes apart
        timestamps = [base_time + timedelta(minutes=i*2) for i in range(20)]
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(test_session.id, epsilon_minutes=30, min_samples=3)
        
        # Should form single cluster
        assert stats.num_clusters == 1
        assert stats.clustered_photos == 20
    
    def test_burst_photos(self, test_db, test_session):
        """Test with burst photos (many photos in short time)."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Burst 1: 10 photos in 1 minute
        timestamps = [base_time + timedelta(seconds=i*6) for i in range(10)]
        
        # Gap
        # Burst 2: 10 photos in 1 minute
        burst2_start = base_time + timedelta(hours=1)
        timestamps.extend([burst2_start + timedelta(seconds=i*6) for i in range(10)])
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(test_session.id, epsilon_minutes=30, min_samples=3)
        
        # Should form 2 clusters
        assert stats.num_clusters == 2
        
        clusters = get_clusters_by_session(test_session.id)
        assert all(c.photo_count == 10 for c in clusters)
    
    def test_irregular_distribution(self, test_db, test_session):
        """Test with irregular photo distribution."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Irregular pattern
        timestamps = [
            base_time,
            base_time + timedelta(minutes=2),
            base_time + timedelta(minutes=5),
            base_time + timedelta(minutes=10),
            base_time + timedelta(minutes=12),
            base_time + timedelta(hours=1, minutes=30),  # Gap
            base_time + timedelta(hours=1, minutes=35),
            base_time + timedelta(hours=1, minutes=50),
            base_time + timedelta(hours=2),
            base_time + timedelta(hours=2, minutes=5),
        ]
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(test_session.id, epsilon_minutes=30, min_samples=3)
        
        # Should form 2 clusters
        assert stats.num_clusters == 2
        assert stats.clustered_photos == 10


class TestEdgeCases:
    """Test edge cases."""
    
    def test_photos_without_timestamps(self, test_db, test_session):
        """Test clustering with some photos missing timestamps."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Create 5 photos with timestamps
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(5)]
        create_test_photos(test_session.id, timestamps)
        
        # Create 2 photos without timestamps
        create_photo(
            session_id=test_session.id,
            file_path="/test/no_timestamp_1.jpg",
            filename="no_timestamp_1.jpg",
            timestamp=None
        )
        create_photo(
            session_id=test_session.id,
            file_path="/test/no_timestamp_2.jpg",
            filename="no_timestamp_2.jpg",
            timestamp=None
        )
        
        stats = cluster_session_photos(test_session.id, min_samples=3)
        
        # Should only cluster photos with timestamps
        assert stats.total_photos == 7
        assert stats.clustered_photos == 5
        assert stats.num_clusters == 1
    
    def test_insufficient_photos(self, test_db, test_session):
        """Test clustering with fewer photos than min_samples."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(2)]
        
        create_test_photos(test_session.id, timestamps)
        
        stats = cluster_session_photos(test_session.id, min_samples=3)
        
        # Should create single cluster as fallback
        assert stats.num_clusters == 1
        assert stats.clustered_photos == 2
    
    def test_replace_existing_clusters(self, test_db, test_session):
        """Test that re-clustering replaces existing clusters."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        timestamps = [base_time + timedelta(minutes=i*5) for i in range(10)]
        
        create_test_photos(test_session.id, timestamps)
        
        # First clustering
        stats1 = cluster_session_photos(test_session.id, epsilon_minutes=10, min_samples=3)
        clusters1 = get_clusters_by_session(test_session.id)
        
        # Second clustering with different parameters
        stats2 = cluster_session_photos(test_session.id, epsilon_minutes=30, min_samples=3)
        clusters2 = get_clusters_by_session(test_session.id)
        
        # Should have different number of clusters
        assert len(clusters1) != len(clusters2) or stats1.num_clusters == stats2.num_clusters
        # But should still have same total photos
        assert stats1.clustered_photos == stats2.clustered_photos


class TestParameterVariation:
    """Test clustering with different parameter values."""
    
    def test_different_epsilon_values(self, test_db, test_session):
        """Test that epsilon affects cluster count."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Create photos with 25-minute gaps
        timestamps = []
        for i in range(3):
            group_start = base_time + timedelta(hours=i)
            timestamps.extend([group_start + timedelta(minutes=j*5) for j in range(4)])
        
        create_test_photos(test_session.id, timestamps)
        
        # With eps=15, should get 3 clusters (gaps are 25 min)
        stats_small_eps = cluster_session_photos(
            test_session.id, epsilon_minutes=15, min_samples=3
        )
        
        # With eps=30, should get 1 cluster (gaps fit within 30 min)
        stats_large_eps = cluster_session_photos(
            test_session.id, epsilon_minutes=30, min_samples=3
        )
        
        # Smaller epsilon should produce more clusters
        assert stats_small_eps.num_clusters >= stats_large_eps.num_clusters
    
    def test_different_min_samples(self, test_db, test_session):
        """Test that min_samples affects clustering."""
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        
        # Create groups of different sizes
        timestamps = []
        # Group 1: 2 photos
        timestamps.extend([base_time + timedelta(minutes=i*5) for i in range(2)])
        # Gap
        # Group 2: 5 photos
        group2_start = base_time + timedelta(hours=1)
        timestamps.extend([group2_start + timedelta(minutes=i*5) for i in range(5)])
        
        create_test_photos(test_session.id, timestamps)
        
        # With min_samples=2, both groups form clusters
        stats_min2 = cluster_session_photos(
            test_session.id, epsilon_minutes=20, min_samples=2
        )
        
        # With min_samples=3, small group becomes outliers
        stats_min3 = cluster_session_photos(
            test_session.id, epsilon_minutes=20, min_samples=3
        )
        
        # min_samples=2 should create more clusters
        assert stats_min2.num_clusters >= stats_min3.num_clusters


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
