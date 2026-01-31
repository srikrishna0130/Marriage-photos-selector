"""
Tests for Similarity Detector Service
"""

import os
import pytest
import tempfile
import shutil
from pathlib import Path
from PIL import Image, ImageDraw
import imagehash

from services.similarity_detector import (
    compute_perceptual_hash,
    get_hash_distance,
    find_similar_photos,
    group_similar_photos,
    select_best_in_group,
    get_similar_groups_with_best,
    get_similarity_statistics
)


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test images."""
    temp_path = tempfile.mkdtemp()
    yield temp_path
    shutil.rmtree(temp_path)


def create_test_image(path, size=(100, 100), color='white', draw_shape=None):
    """
    Create a test image.
    
    Args:
        path: Path to save image
        size: Image dimensions
        color: Background color
        draw_shape: Optional shape to draw ('circle', 'rectangle', 'line')
    """
    img = Image.new('RGB', size, color=color)
    
    if draw_shape:
        draw = ImageDraw.Draw(img)
        if draw_shape == 'circle':
            draw.ellipse([20, 20, 80, 80], fill='black', outline='red')
        elif draw_shape == 'rectangle':
            draw.rectangle([20, 20, 80, 80], fill='blue', outline='red')
        elif draw_shape == 'line':
            draw.line([0, 0, 100, 100], fill='green', width=5)
    
    img.save(path)
    return path


class TestComputePerceptualHash:
    """Tests for compute_perceptual_hash function."""
    
    def test_compute_hash_success(self, temp_dir):
        """Test successful hash computation."""
        img_path = Path(temp_dir) / 'test.jpg'
        create_test_image(img_path)
        
        hash_str = compute_perceptual_hash(str(img_path))
        
        assert hash_str is not None
        assert len(hash_str) == 16  # aHash produces 64-bit hash = 16 hex chars
        assert all(c in '0123456789abcdef' for c in hash_str.lower())
    
    def test_compute_hash_nonexistent_file(self):
        """Test hash computation with nonexistent file."""
        with pytest.raises(IOError) as exc_info:
            compute_perceptual_hash('nonexistent.jpg')
        
        assert 'not found' in str(exc_info.value).lower()
    
    def test_compute_hash_invalid_image(self, temp_dir):
        """Test hash computation with invalid image file."""
        invalid_path = Path(temp_dir) / 'invalid.jpg'
        invalid_path.write_text('not an image')
        
        with pytest.raises(ValueError):
            compute_perceptual_hash(str(invalid_path))
    
    def test_identical_images_same_hash(self, temp_dir):
        """Test that identical images produce the same hash."""
        img1_path = Path(temp_dir) / 'img1.jpg'
        img2_path = Path(temp_dir) / 'img2.jpg'
        
        # Create identical images
        create_test_image(img1_path, color='blue', draw_shape='circle')
        shutil.copy(img1_path, img2_path)
        
        hash1 = compute_perceptual_hash(str(img1_path))
        hash2 = compute_perceptual_hash(str(img2_path))
        
        assert hash1 == hash2
    
    def test_different_images_different_hash(self, temp_dir):
        """Test that different images produce different hashes."""
        img1_path = Path(temp_dir) / 'img1.jpg'
        img2_path = Path(temp_dir) / 'img2.jpg'
        
        create_test_image(img1_path, color='red', draw_shape='circle')
        create_test_image(img2_path, color='blue', draw_shape='rectangle')
        
        hash1 = compute_perceptual_hash(str(img1_path))
        hash2 = compute_perceptual_hash(str(img2_path))
        
        assert hash1 != hash2


class TestGetHashDistance:
    """Tests for get_hash_distance function."""
    
    def test_identical_hashes_zero_distance(self):
        """Test that identical hashes have distance 0."""
        hash1 = 'a1b2c3d4e5f6a7b8'
        hash2 = 'a1b2c3d4e5f6a7b8'
        
        distance = get_hash_distance(hash1, hash2)
        
        assert distance == 0
    
    def test_different_hashes_nonzero_distance(self):
        """Test that different hashes have non-zero distance."""
        hash1 = '0000000000000000'
        hash2 = 'ffffffffffffffff'
        
        distance = get_hash_distance(hash1, hash2)
        
        assert distance > 0
        assert distance <= 64  # Maximum Hamming distance for 64-bit hash
    
    def test_similar_hashes_low_distance(self):
        """Test that similar hashes have low distance."""
        # These differ by only 1 bit (last character)
        hash1 = 'a1b2c3d4e5f6a7b0'
        hash2 = 'a1b2c3d4e5f6a7b1'
        
        distance = get_hash_distance(hash1, hash2)
        
        assert distance <= 4  # Should be very low
    
    def test_invalid_hash_format(self):
        """Test error handling for invalid hash format."""
        with pytest.raises(ValueError):
            get_hash_distance('invalid', 'a1b2c3d4e5f6a7b8')


class TestFindSimilarPhotos:
    """Tests for find_similar_photos function."""
    
    def test_no_photos(self):
        """Test with empty photo list."""
        groups = find_similar_photos([])
        assert groups == []
    
    def test_single_photo(self, temp_dir):
        """Test with single photo."""
        img_path = Path(temp_dir) / 'img1.jpg'
        create_test_image(img_path)
        
        photos = [{'id': 'photo1', 'file_path': str(img_path)}]
        groups = find_similar_photos(photos)
        
        assert groups == []  # Single photo can't form a group
    
    def test_identical_photos(self, temp_dir):
        """Test detection of identical photos."""
        img1_path = Path(temp_dir) / 'img1.jpg'
        img2_path = Path(temp_dir) / 'img2.jpg'
        
        # Create identical images
        create_test_image(img1_path, color='green', draw_shape='circle')
        shutil.copy(img1_path, img2_path)
        
        photos = [
            {'id': 'photo1', 'file_path': str(img1_path)},
            {'id': 'photo2', 'file_path': str(img2_path)}
        ]
        
        groups = find_similar_photos(photos, threshold=10)
        
        assert len(groups) == 1
        assert groups[0]['photo_count'] == 2
        assert set(groups[0]['photo_ids']) == {'photo1', 'photo2'}
    
    def test_very_different_photos(self, temp_dir):
        """Test that very different photos are not grouped."""
        img1_path = Path(temp_dir) / 'img1.jpg'
        img2_path = Path(temp_dir) / 'img2.jpg'
        
        # Create very different images
        create_test_image(img1_path, color='white', draw_shape='circle')
        create_test_image(img2_path, color='black', draw_shape='rectangle')
        
        photos = [
            {'id': 'photo1', 'file_path': str(img1_path)},
            {'id': 'photo2', 'file_path': str(img2_path)}
        ]
        
        groups = find_similar_photos(photos, threshold=5)  # Strict threshold
        
        # Should not be grouped (unless images happen to be similar, which is unlikely)
        # This is a probabilistic test based on very different content
        assert len(groups) == 0 or groups[0]['photo_count'] < 2
    
    def test_burst_shot_simulation(self, temp_dir):
        """Test detection of burst shots (very similar photos)."""
        # Create base image
        img1_path = Path(temp_dir) / 'img1.jpg'
        create_test_image(img1_path, size=(100, 100), color='blue', draw_shape='circle')
        
        # Create 3 nearly identical copies (simulating burst shots)
        photos = []
        for i in range(3):
            img_path = Path(temp_dir) / f'burst{i}.jpg'
            shutil.copy(img1_path, img_path)
            photos.append({
                'id': f'photo{i}',
                'file_path': str(img_path)
            })
        
        groups = find_similar_photos(photos, threshold=10)
        
        assert len(groups) == 1
        assert groups[0]['photo_count'] == 3
        assert set(groups[0]['photo_ids']) == {'photo0', 'photo1', 'photo2'}
    
    def test_with_precomputed_hashes(self, temp_dir):
        """Test using precomputed perceptual hashes."""
        img_path = Path(temp_dir) / 'img1.jpg'
        create_test_image(img_path)
        
        # Compute hash once
        hash_str = compute_perceptual_hash(str(img_path))
        
        # Use precomputed hash
        photos = [
            {'id': 'photo1', 'file_path': str(img_path), 'perceptual_hash': hash_str},
            {'id': 'photo2', 'file_path': str(img_path), 'perceptual_hash': hash_str}
        ]
        
        groups = find_similar_photos(photos, threshold=10)
        
        assert len(groups) == 1
        assert groups[0]['photo_count'] == 2
    
    def test_transitive_grouping(self, temp_dir):
        """Test that transitive similarity groups photos correctly."""
        # Create 3 images: A similar to B, B similar to C
        # All should be in same group due to transitive property
        img_a = Path(temp_dir) / 'a.jpg'
        img_b = Path(temp_dir) / 'b.jpg'
        img_c = Path(temp_dir) / 'c.jpg'
        
        # Create identical images for this test
        create_test_image(img_a, color='red')
        shutil.copy(img_a, img_b)
        shutil.copy(img_a, img_c)
        
        photos = [
            {'id': 'a', 'file_path': str(img_a)},
            {'id': 'b', 'file_path': str(img_b)},
            {'id': 'c', 'file_path': str(img_c)}
        ]
        
        groups = find_similar_photos(photos, threshold=10)
        
        assert len(groups) == 1
        assert groups[0]['photo_count'] == 3


class TestGroupSimilarPhotos:
    """Tests for group_similar_photos function."""
    
    def test_returns_photo_to_group_mapping(self, temp_dir):
        """Test that function returns mapping from photo_id to group_id."""
        img1_path = Path(temp_dir) / 'img1.jpg'
        img2_path = Path(temp_dir) / 'img2.jpg'
        
        create_test_image(img1_path)
        shutil.copy(img1_path, img2_path)
        
        photos = [
            {'id': 'photo1', 'file_path': str(img1_path)},
            {'id': 'photo2', 'file_path': str(img2_path)}
        ]
        
        photo_to_group = group_similar_photos(photos)
        
        assert 'photo1' in photo_to_group
        assert 'photo2' in photo_to_group
        assert photo_to_group['photo1'] == photo_to_group['photo2']  # Same group
    
    def test_ungrouped_photos_not_in_mapping(self, temp_dir):
        """Test that ungrouped photos are not in the mapping."""
        img_path = Path(temp_dir) / 'img1.jpg'
        create_test_image(img_path)
        
        photos = [{'id': 'photo1', 'file_path': str(img_path)}]
        
        photo_to_group = group_similar_photos(photos)
        
        assert 'photo1' not in photo_to_group  # Single photo not grouped


class TestSelectBestInGroup:
    """Tests for select_best_in_group function."""
    
    def test_empty_group(self):
        """Test with empty group."""
        best_id = select_best_in_group([], [])
        assert best_id is None
    
    def test_single_photo(self):
        """Test with single photo in group."""
        photos = [{'id': 'photo1', 'quality_score': 80}]
        photo_ids = ['photo1']
        
        best_id = select_best_in_group(photos, photo_ids)
        assert best_id == 'photo1'
    
    def test_selects_highest_quality(self):
        """Test that photo with highest quality score is selected."""
        photos = [
            {'id': 'photo1', 'quality_score': 60},
            {'id': 'photo2', 'quality_score': 90},
            {'id': 'photo3', 'quality_score': 75}
        ]
        photo_ids = ['photo1', 'photo2', 'photo3']
        
        best_id = select_best_in_group(photos, photo_ids)
        assert best_id == 'photo2'
    
    def test_prefers_not_blurry(self):
        """Test that non-blurry photos are preferred."""
        photos = [
            {'id': 'photo1', 'quality_score': 80, 'is_blurry': True},
            {'id': 'photo2', 'quality_score': 80, 'is_blurry': False}
        ]
        photo_ids = ['photo1', 'photo2']
        
        best_id = select_best_in_group(photos, photo_ids)
        assert best_id == 'photo2'
    
    def test_considers_face_count(self):
        """Test that face count is considered."""
        photos = [
            {'id': 'photo1', 'quality_score': 70, 'is_blurry': False, 'face_count': 1},
            {'id': 'photo2', 'quality_score': 70, 'is_blurry': False, 'face_count': 3}
        ]
        photo_ids = ['photo1', 'photo2']
        
        best_id = select_best_in_group(photos, photo_ids)
        assert best_id == 'photo2'
    
    def test_prefers_earlier_timestamp(self):
        """Test that earlier timestamp is preferred for burst shots."""
        photos = [
            {'id': 'photo1', 'quality_score': 70, 'is_blurry': False, 
             'face_count': 2, 'timestamp': '2024-01-01T10:00:02'},
            {'id': 'photo2', 'quality_score': 70, 'is_blurry': False,
             'face_count': 2, 'timestamp': '2024-01-01T10:00:00'}
        ]
        photo_ids = ['photo1', 'photo2']
        
        best_id = select_best_in_group(photos, photo_ids)
        assert best_id == 'photo2'  # Earlier timestamp
    
    def test_handles_missing_fields(self):
        """Test that function handles missing fields gracefully."""
        photos = [
            {'id': 'photo1'},  # No quality fields
            {'id': 'photo2', 'quality_score': 50}
        ]
        photo_ids = ['photo1', 'photo2']
        
        best_id = select_best_in_group(photos, photo_ids)
        assert best_id == 'photo2'  # Photo with quality score wins


class TestGetSimilarGroupsWithBest:
    """Tests for get_similar_groups_with_best function."""
    
    def test_includes_best_photo_id(self, temp_dir):
        """Test that groups include best_photo_id."""
        img1_path = Path(temp_dir) / 'img1.jpg'
        img2_path = Path(temp_dir) / 'img2.jpg'
        
        create_test_image(img1_path)
        shutil.copy(img1_path, img2_path)
        
        photos = [
            {'id': 'photo1', 'file_path': str(img1_path), 'quality_score': 60},
            {'id': 'photo2', 'file_path': str(img2_path), 'quality_score': 80}
        ]
        
        groups = get_similar_groups_with_best(photos)
        
        assert len(groups) == 1
        assert 'best_photo_id' in groups[0]
        assert groups[0]['best_photo_id'] == 'photo2'  # Higher quality


class TestGetSimilarityStatistics:
    """Tests for get_similarity_statistics function."""
    
    def test_empty_groups(self):
        """Test statistics with no groups."""
        stats = get_similarity_statistics([])
        
        assert stats['total_groups'] == 0
        assert stats['total_similar_photos'] == 0
        assert stats['largest_group_size'] == 0
        assert stats['average_group_size'] == 0.0
    
    def test_single_group(self):
        """Test statistics with single group."""
        groups = [
            {'group_id': 'g1', 'photo_ids': ['p1', 'p2', 'p3'], 'photo_count': 3}
        ]
        
        stats = get_similarity_statistics(groups)
        
        assert stats['total_groups'] == 1
        assert stats['total_similar_photos'] == 3
        assert stats['largest_group_size'] == 3
        assert stats['average_group_size'] == 3.0
    
    def test_multiple_groups(self):
        """Test statistics with multiple groups."""
        groups = [
            {'group_id': 'g1', 'photo_ids': ['p1', 'p2'], 'photo_count': 2},
            {'group_id': 'g2', 'photo_ids': ['p3', 'p4', 'p5'], 'photo_count': 3},
            {'group_id': 'g3', 'photo_ids': ['p6', 'p7'], 'photo_count': 2}
        ]
        
        stats = get_similarity_statistics(groups)
        
        assert stats['total_groups'] == 3
        assert stats['total_similar_photos'] == 7
        assert stats['largest_group_size'] == 3
        assert stats['average_group_size'] == pytest.approx(2.33, rel=0.01)
