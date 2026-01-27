"""
Tests for thumbnail generation service.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from PIL import Image

from services.thumbnail_generator import (
    ThumbnailGenerator,
    generate_thumbnail,
    THUMBNAIL_WIDTH,
    THUMBNAIL_QUALITY
)


@pytest.fixture
def temp_cache_dir():
    """Create a temporary cache directory."""
    cache_dir = Path(tempfile.mkdtemp())
    yield cache_dir
    shutil.rmtree(cache_dir, ignore_errors=True)


@pytest.fixture
def temp_image_dir():
    """Create a temporary directory for test images."""
    image_dir = Path(tempfile.mkdtemp())
    yield image_dir
    shutil.rmtree(image_dir, ignore_errors=True)


@pytest.fixture
def generator(temp_cache_dir):
    """Create a thumbnail generator with temp cache."""
    return ThumbnailGenerator(cache_dir=temp_cache_dir)


def create_test_image(path: Path, width: int = 800, height: int = 600, color: str = 'red'):
    """
    Create a test image.
    
    Args:
        path: Path to save image
        width: Image width
        height: Image height
        color: Image color
    """
    img = Image.new('RGB', (width, height), color)
    img.save(path, 'JPEG')


class TestThumbnailGenerator:
    """Tests for ThumbnailGenerator class."""
    
    def test_init_creates_cache_directory(self, temp_cache_dir):
        """Test that initialization creates cache directory."""
        # Remove directory to test creation
        shutil.rmtree(temp_cache_dir)
        assert not temp_cache_dir.exists()
        
        generator = ThumbnailGenerator(cache_dir=temp_cache_dir)
        
        assert temp_cache_dir.exists()
        assert generator.cache_dir == temp_cache_dir
    
    def test_init_with_existing_directory(self, temp_cache_dir):
        """Test that initialization works with existing directory."""
        assert temp_cache_dir.exists()
        
        generator = ThumbnailGenerator(cache_dir=temp_cache_dir)
        
        assert temp_cache_dir.exists()
        assert generator.cache_dir == temp_cache_dir
    
    def test_generate_thumbnail_landscape(self, generator, temp_image_dir):
        """Test thumbnail generation for landscape image."""
        # Create test image
        image_path = temp_image_dir / 'landscape.jpg'
        create_test_image(image_path, width=1200, height=800)
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        # Verify thumbnail exists
        assert thumbnail_path is not None
        assert thumbnail_path.exists()
        
        # Verify thumbnail dimensions
        with Image.open(thumbnail_path) as thumb:
            assert thumb.width == THUMBNAIL_WIDTH
            # Height should maintain aspect ratio (1200:800 = 300:200)
            assert thumb.height == 200
    
    def test_generate_thumbnail_portrait(self, generator, temp_image_dir):
        """Test thumbnail generation for portrait image."""
        # Create test image
        image_path = temp_image_dir / 'portrait.jpg'
        create_test_image(image_path, width=600, height=900)
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        # Verify thumbnail exists
        assert thumbnail_path is not None
        assert thumbnail_path.exists()
        
        # Verify thumbnail dimensions
        with Image.open(thumbnail_path) as thumb:
            assert thumb.width == THUMBNAIL_WIDTH
            # Height should maintain aspect ratio (600:900 = 300:450)
            assert thumb.height == 450
    
    def test_generate_thumbnail_square(self, generator, temp_image_dir):
        """Test thumbnail generation for square image."""
        # Create test image
        image_path = temp_image_dir / 'square.jpg'
        create_test_image(image_path, width=1000, height=1000)
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        # Verify thumbnail exists
        assert thumbnail_path is not None
        assert thumbnail_path.exists()
        
        # Verify thumbnail dimensions
        with Image.open(thumbnail_path) as thumb:
            assert thumb.width == THUMBNAIL_WIDTH
            assert thumb.height == THUMBNAIL_WIDTH
    
    def test_caching_skips_regeneration(self, generator, temp_image_dir):
        """Test that cached thumbnails are reused."""
        # Create test image
        image_path = temp_image_dir / 'cached.jpg'
        create_test_image(image_path, width=800, height=600)
        
        # Generate thumbnail first time
        thumbnail_path_1 = generator.generate_thumbnail(image_path)
        assert thumbnail_path_1 is not None
        
        # Get modification time
        mtime_1 = thumbnail_path_1.stat().st_mtime
        
        # Generate thumbnail second time (should use cache)
        thumbnail_path_2 = generator.generate_thumbnail(image_path)
        assert thumbnail_path_2 is not None
        
        # Should be same path
        assert thumbnail_path_1 == thumbnail_path_2
        
        # Modification time should not change (not regenerated)
        mtime_2 = thumbnail_path_2.stat().st_mtime
        assert mtime_1 == mtime_2
    
    def test_different_files_different_thumbnails(self, generator, temp_image_dir):
        """Test that different images get different thumbnails."""
        # Create two different images
        image_path_1 = temp_image_dir / 'image1.jpg'
        create_test_image(image_path_1, color='red')
        
        image_path_2 = temp_image_dir / 'image2.jpg'
        create_test_image(image_path_2, color='blue')
        
        # Generate thumbnails
        thumbnail_path_1 = generator.generate_thumbnail(image_path_1)
        thumbnail_path_2 = generator.generate_thumbnail(image_path_2)
        
        # Should have different paths
        assert thumbnail_path_1 != thumbnail_path_2
        assert thumbnail_path_1.exists()
        assert thumbnail_path_2.exists()
    
    def test_handle_missing_file(self, generator, temp_image_dir):
        """Test handling of missing image file."""
        image_path = temp_image_dir / 'nonexistent.jpg'
        
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        assert thumbnail_path is None
    
    def test_handle_corrupt_image(self, generator, temp_image_dir):
        """Test handling of corrupt image file."""
        # Create a file that looks like an image but isn't
        corrupt_path = temp_image_dir / 'corrupt.jpg'
        with open(corrupt_path, 'w') as f:
            f.write('This is not a valid JPEG file')
        
        thumbnail_path = generator.generate_thumbnail(corrupt_path)
        
        assert thumbnail_path is None
    
    def test_handle_rgba_image(self, generator, temp_image_dir):
        """Test handling of RGBA images (with transparency)."""
        # Create RGBA image
        image_path = temp_image_dir / 'rgba.png'
        img = Image.new('RGBA', (800, 600), (255, 0, 0, 128))
        img.save(image_path, 'PNG')
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        # Should succeed and convert to RGB
        assert thumbnail_path is not None
        assert thumbnail_path.exists()
        
        with Image.open(thumbnail_path) as thumb:
            assert thumb.mode == 'RGB'
    
    def test_handle_grayscale_image(self, generator, temp_image_dir):
        """Test handling of grayscale images."""
        # Create grayscale image
        image_path = temp_image_dir / 'grayscale.jpg'
        img = Image.new('L', (800, 600), 128)
        img.save(image_path, 'JPEG')
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        # Should succeed
        assert thumbnail_path is not None
        assert thumbnail_path.exists()
    
    def test_clear_cache(self, generator, temp_image_dir):
        """Test clearing thumbnail cache."""
        # Create test images with different colors (to get different hashes)
        colors = ['red', 'green', 'blue']
        for i, color in enumerate(colors):
            image_path = temp_image_dir / f'image{i}.jpg'
            create_test_image(image_path, color=color)
            generator.generate_thumbnail(image_path)
        
        # Verify thumbnails exist
        thumbnails = list(generator.cache_dir.glob('*.jpg'))
        assert len(thumbnails) == 3
        
        # Clear cache
        generator.clear_cache()
        
        # Verify cache is empty
        thumbnails = list(generator.cache_dir.glob('*.jpg'))
        assert len(thumbnails) == 0
    
    def test_thumbnail_format_and_quality(self, generator, temp_image_dir):
        """Test that thumbnails are saved with correct format and quality."""
        # Create test image
        image_path = temp_image_dir / 'test.jpg'
        create_test_image(image_path, width=1600, height=1200)
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        assert thumbnail_path is not None
        
        # Verify it's a JPEG
        with Image.open(thumbnail_path) as thumb:
            assert thumb.format == 'JPEG'
            
        # Verify file size is reasonable (should be much smaller than original)
        original_size = image_path.stat().st_size
        thumbnail_size = thumbnail_path.stat().st_size
        assert thumbnail_size < original_size / 4  # At least 75% smaller
    
    def test_calculate_file_hash(self, generator, temp_image_dir):
        """Test file hash calculation."""
        # Create test image
        image_path = temp_image_dir / 'hash_test.jpg'
        create_test_image(image_path)
        
        # Calculate hash twice
        hash1 = generator._calculate_file_hash(image_path)
        hash2 = generator._calculate_file_hash(image_path)
        
        # Should be same
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA256 hex digest length
    
    def test_different_files_different_hashes(self, generator, temp_image_dir):
        """Test that different files have different hashes."""
        # Create two different images
        image_path_1 = temp_image_dir / 'file1.jpg'
        create_test_image(image_path_1, color='red')
        
        image_path_2 = temp_image_dir / 'file2.jpg'
        create_test_image(image_path_2, color='blue')
        
        # Calculate hashes
        hash1 = generator._calculate_file_hash(image_path_1)
        hash2 = generator._calculate_file_hash(image_path_2)
        
        # Should be different
        assert hash1 != hash2


class TestConvenienceFunction:
    """Tests for the convenience function."""
    
    def test_generate_thumbnail_function(self, temp_cache_dir, temp_image_dir):
        """Test the standalone generate_thumbnail function."""
        # Create test image
        image_path = temp_image_dir / 'test.jpg'
        create_test_image(image_path)
        
        # Generate thumbnail using convenience function
        thumbnail_path = generate_thumbnail(image_path, cache_dir=temp_cache_dir)
        
        assert thumbnail_path is not None
        assert thumbnail_path.exists()
        assert thumbnail_path.parent == temp_cache_dir
    
    def test_generate_thumbnail_with_default_cache(self, temp_image_dir):
        """Test convenience function with default cache directory."""
        # Create test image
        image_path = temp_image_dir / 'test.jpg'
        create_test_image(image_path)
        
        # Generate thumbnail with default cache
        thumbnail_path = generate_thumbnail(image_path)
        
        # Should use default cache directory (.thumbnails in project root)
        assert thumbnail_path is not None
        assert thumbnail_path.exists()
        
        # Clean up
        thumbnail_path.unlink()


class TestEdgeCases:
    """Tests for edge cases and error conditions."""
    
    def test_very_small_image(self, generator, temp_image_dir):
        """Test with very small image (smaller than thumbnail size)."""
        # Create small image
        image_path = temp_image_dir / 'tiny.jpg'
        create_test_image(image_path, width=100, height=75)
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        # Should succeed and scale up to thumbnail width
        assert thumbnail_path is not None
        
        with Image.open(thumbnail_path) as thumb:
            # Pillow's thumbnail doesn't enlarge, so it should remain small
            assert thumb.width <= THUMBNAIL_WIDTH
    
    def test_very_wide_image(self, generator, temp_image_dir):
        """Test with very wide panoramic image."""
        # Create wide image (panorama)
        image_path = temp_image_dir / 'panorama.jpg'
        create_test_image(image_path, width=3600, height=800)
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        assert thumbnail_path is not None
        
        with Image.open(thumbnail_path) as thumb:
            # Pillow's thumbnail may create slightly smaller to maintain aspect ratio
            assert thumb.width <= THUMBNAIL_WIDTH
            assert thumb.width >= THUMBNAIL_WIDTH - 5  # Allow small variation
            # Height should be proportionally small
            expected_height = int(thumb.width * 800 / 3600)
            assert thumb.height == expected_height
    
    def test_very_tall_image(self, generator, temp_image_dir):
        """Test with very tall image."""
        # Create tall image
        image_path = temp_image_dir / 'tall.jpg'
        create_test_image(image_path, width=600, height=2400)
        
        # Generate thumbnail
        thumbnail_path = generator.generate_thumbnail(image_path)
        
        assert thumbnail_path is not None
        
        with Image.open(thumbnail_path) as thumb:
            assert thumb.width == THUMBNAIL_WIDTH
            # Height should be proportionally tall
            assert thumb.height == int(THUMBNAIL_WIDTH * 2400 / 600)
