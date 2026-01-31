"""
Tests for Quality Analyzer Service
Tests blur detection with various scenarios.
"""

import pytest
import cv2
import numpy as np
import tempfile
import os
from pathlib import Path

from services.quality_analyzer import (
    detect_blur,
    get_blur_category,
    analyze_photo,
    calibrate_blur_threshold,
    DEFAULT_BLUR_THRESHOLD
)


def create_test_image(width=800, height=600, blur_amount=0):
    """
    Create a test image with optional blur.
    
    Args:
        width: Image width
        height: Image height
        blur_amount: Blur kernel size (0 = sharp, higher = blurrier)
    
    Returns:
        Path to created test image
    """
    # Create a sharp image with patterns
    image = np.zeros((height, width), dtype=np.uint8)
    
    # Add high-frequency patterns (edges) - more aggressive
    for i in range(0, height, 10):
        image[i:i+5, :] = 255
    
    for j in range(0, width, 10):
        image[:, j:j+5] = 255
    
    # Add some noise for realism
    noise = np.random.normal(0, 20, (height, width))
    image = np.clip(image.astype(float) + noise, 0, 255).astype(np.uint8)
    
    # Apply blur if requested - more aggressive
    if blur_amount > 0:
        kernel_size = blur_amount if blur_amount % 2 == 1 else blur_amount + 1
        image = cv2.GaussianBlur(image, (kernel_size, kernel_size), blur_amount * 0.3)
    
    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
    temp_file.close()  # Close file handle before cv2 writes
    cv2.imwrite(temp_file.name, image)
    
    return temp_file.name


class TestDetectBlur:
    """Tests for blur detection function."""
    
    def test_detect_blur_sharp_image(self):
        """Test blur detection on a sharp image."""
        image_path = create_test_image(blur_amount=0)
        
        try:
            blur_score, is_blurry = detect_blur(image_path)
            
            # Sharp image should have high blur score
            assert blur_score > DEFAULT_BLUR_THRESHOLD
            assert not is_blurry
        finally:
            os.unlink(image_path)
    
    def test_detect_blur_blurry_image(self):
        """Test blur detection on a blurry image."""
        image_path = create_test_image(blur_amount=25)
        
        try:
            blur_score, is_blurry = detect_blur(image_path)
            
            # Blurry image should have low blur score
            assert blur_score < DEFAULT_BLUR_THRESHOLD
            assert is_blurry
        finally:
            os.unlink(image_path)
    
    def test_detect_blur_custom_threshold(self):
        """Test blur detection with custom threshold."""
        image_path = create_test_image(blur_amount=10)
        
        try:
            # With low threshold, should be sharp
            blur_score, is_blurry = detect_blur(image_path, threshold=50)
            assert not is_blurry
            
            # With high threshold, should be blurry
            blur_score, is_blurry = detect_blur(image_path, threshold=800)
            assert is_blurry
        finally:
            os.unlink(image_path)
    
    def test_detect_blur_nonexistent_file(self):
        """Test blur detection with nonexistent file."""
        with pytest.raises(IOError):
            detect_blur('nonexistent_file.jpg')
    
    def test_detect_blur_invalid_image(self):
        """Test blur detection with invalid image file."""
        # Create a text file with .jpg extension
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.write(b'Not an image')
        temp_file.close()
        
        try:
            with pytest.raises(ValueError):
                detect_blur(temp_file.name)
        finally:
            os.unlink(temp_file.name)
    
    def test_detect_blur_large_image(self):
        """Test blur detection resizes large images."""
        # Create a large image
        image_path = create_test_image(width=3000, height=2000, blur_amount=0)
        
        try:
            blur_score, is_blurry = detect_blur(image_path, resize_dimension=500)
            
            # Should still work and detect as sharp
            assert blur_score > DEFAULT_BLUR_THRESHOLD
            assert not is_blurry
        finally:
            os.unlink(image_path)
    
    def test_detect_blur_small_image(self):
        """Test blur detection with small image."""
        image_path = create_test_image(width=200, height=150, blur_amount=0)
        
        try:
            blur_score, is_blurry = detect_blur(image_path)
            
            # Should work on small images too
            assert blur_score > 0
        finally:
            os.unlink(image_path)


class TestGetBlurCategory:
    """Tests for blur category function."""
    
    def test_very_blurry(self):
        """Test very blurry category."""
        assert get_blur_category(30) == 'very_blurry'
    
    def test_blurry(self):
        """Test blurry category."""
        assert get_blur_category(75) == 'blurry'
    
    def test_acceptable(self):
        """Test acceptable category."""
        assert get_blur_category(150) == 'acceptable'
    
    def test_sharp(self):
        """Test sharp category."""
        assert get_blur_category(350) == 'sharp'
    
    def test_very_sharp(self):
        """Test very sharp category."""
        assert get_blur_category(600) == 'very_sharp'
    
    def test_boundary_values(self):
        """Test boundary values between categories."""
        assert get_blur_category(49.9) == 'very_blurry'
        assert get_blur_category(50.0) == 'blurry'
        assert get_blur_category(99.9) == 'blurry'
        assert get_blur_category(100.0) == 'acceptable'


class TestAnalyzePhoto:
    """Tests for complete photo analysis function."""
    
    def test_analyze_sharp_photo(self):
        """Test analysis of sharp photo."""
        image_path = create_test_image(blur_amount=0)
        
        try:
            result = analyze_photo(image_path)
            
            assert 'blur_score' in result
            assert 'is_blurry' in result
            assert 'blur_category' in result
            assert 'face_count' in result
            assert 'quality_score' in result
            
            assert result['blur_score'] > DEFAULT_BLUR_THRESHOLD
            assert not result['is_blurry']
            assert result['quality_score'] > 0
        finally:
            os.unlink(image_path)
    
    def test_analyze_blurry_photo(self):
        """Test analysis of blurry photo."""
        image_path = create_test_image(blur_amount=25)
        
        try:
            result = analyze_photo(image_path)
            
            assert result['blur_score'] < DEFAULT_BLUR_THRESHOLD
            assert result['is_blurry']
            assert result['quality_score'] < 50  # Low quality score for blurry
        finally:
            os.unlink(image_path)
    
    def test_analyze_with_custom_threshold(self):
        """Test analysis with custom blur threshold."""
        image_path = create_test_image(blur_amount=5)
        
        try:
            result = analyze_photo(image_path, blur_threshold=50)
            
            assert not result['is_blurry']
        finally:
            os.unlink(image_path)
    
    def test_analyze_invalid_photo(self):
        """Test analysis with invalid photo."""
        with pytest.raises(IOError):
            analyze_photo('nonexistent.jpg')


class TestCalibrateBlurThreshold:
    """Tests for blur threshold calibration."""
    
    def test_calibrate_with_multiple_photos(self):
        """Test calibration with multiple test photos."""
        # Create test images with varying blur
        test_images = [
            create_test_image(blur_amount=0),   # Sharp
            create_test_image(blur_amount=5),   # Slightly blurry
            create_test_image(blur_amount=15),  # Very blurry
        ]
        
        try:
            result = calibrate_blur_threshold(test_images)
            
            assert 'scores' in result
            assert 'median' in result
            assert 'mean' in result
            assert 'std' in result
            assert 'min' in result
            assert 'max' in result
            
            assert len(result['scores']) == 3
            assert result['median'] > 0
            assert result['max'] > result['min']
        finally:
            for img in test_images:
                os.unlink(img)
    
    def test_calibrate_with_empty_list(self):
        """Test calibration with empty photo list."""
        result = calibrate_blur_threshold([])
        
        assert result['median'] == 0
        assert result['mean'] == 0
        assert len(result['scores']) == 0
    
    def test_calibrate_handles_errors(self):
        """Test calibration handles invalid photos gracefully."""
        test_images = [
            create_test_image(blur_amount=0),
            'nonexistent.jpg',  # Invalid
            create_test_image(blur_amount=10),
        ]
        
        try:
            result = calibrate_blur_threshold(test_images)
            
            # Should have analyzed 2 valid images, skipped 1
            assert len(result['scores']) == 2
        finally:
            for img in test_images:
                if os.path.exists(img):
                    os.unlink(img)


class TestBlurDetectionEdgeCases:
    """Tests for edge cases and error handling."""
    
    def test_grayscale_image(self):
        """Test blur detection on grayscale image."""
        # Create grayscale image directly
        image = np.random.randint(0, 255, (600, 800), dtype=np.uint8)
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()  # Close file handle
        cv2.imwrite(temp_file.name, image)
        
        try:
            blur_score, is_blurry = detect_blur(temp_file.name)
            assert blur_score >= 0
        finally:
            os.unlink(temp_file.name)
    
    def test_color_image(self):
        """Test blur detection on color image."""
        # Create color image
        image = np.random.randint(0, 255, (600, 800, 3), dtype=np.uint8)
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()  # Close file handle
        cv2.imwrite(temp_file.name, image)
        
        try:
            blur_score, is_blurry = detect_blur(temp_file.name)
            # Should convert to grayscale and process
            assert blur_score >= 0
        finally:
            os.unlink(temp_file.name)
    
    def test_very_dark_image(self):
        """Test blur detection on very dark image."""
        image = np.zeros((600, 800), dtype=np.uint8)
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()  # Close file handle
        cv2.imwrite(temp_file.name, image)
        
        try:
            blur_score, is_blurry = detect_blur(temp_file.name)
            # Dark images have low scores (few edges)
            assert blur_score < DEFAULT_BLUR_THRESHOLD
            assert is_blurry
        finally:
            os.unlink(temp_file.name)
    
    def test_very_bright_image(self):
        """Test blur detection on very bright image."""
        image = np.full((600, 800), 255, dtype=np.uint8)
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()  # Close file handle
        cv2.imwrite(temp_file.name, image)
        
        try:
            blur_score, is_blurry = detect_blur(temp_file.name)
            # Bright uniform images have low scores (no edges)
            assert blur_score < DEFAULT_BLUR_THRESHOLD
            assert is_blurry
        finally:
            os.unlink(temp_file.name)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
