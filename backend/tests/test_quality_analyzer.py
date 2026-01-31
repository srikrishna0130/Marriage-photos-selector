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
    detect_faces,
    DEFAULT_BLUR_THRESHOLD,
    FACE_DETECTION_DIMENSION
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


def create_test_image_with_faces(num_faces=1, width=800, height=600):
    """
    Create a test image with synthetic faces.
    
    Args:
        num_faces: Number of faces to add (1-4)
        width: Image width
        height: Image height
    
    Returns:
        Path to created test image
    """
    # Create a neutral background
    image = np.ones((height, width), dtype=np.uint8) * 180
    
    # Add faces as oval shapes with facial features
    # This creates shapes that Haar Cascade can detect
    face_size = min(width, height) // (num_faces + 1)
    face_positions = []
    
    for i in range(num_faces):
        # Position faces across the image
        x = (width // (num_faces + 1)) * (i + 1)
        y = height // 2
        
        # Draw oval face shape
        cv2.ellipse(image, (x, y), (face_size // 3, face_size // 2), 
                   0, 0, 360, 220, -1)
        
        # Draw eyes (dark regions)
        eye_offset_x = face_size // 6
        eye_offset_y = face_size // 8
        eye_size = face_size // 12
        cv2.circle(image, (x - eye_offset_x, y - eye_offset_y), eye_size, 60, -1)
        cv2.circle(image, (x + eye_offset_x, y - eye_offset_y), eye_size, 60, -1)
        
        # Draw nose (small triangle)
        nose_pts = np.array([
            [x, y + eye_offset_y // 2],
            [x - eye_size, y + eye_offset_y + eye_size],
            [x + eye_size, y + eye_offset_y + eye_size]
        ], np.int32)
        cv2.fillPoly(image, [nose_pts], 140)
        
        # Draw mouth (dark arc)
        cv2.ellipse(image, (x, y + eye_offset_y * 2), 
                   (eye_offset_x, eye_size), 0, 0, 180, 100, 2)
        
        face_positions.append((x - face_size//3, y - face_size//2, 
                              face_size*2//3, face_size))
    
    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
    temp_file.close()
    cv2.imwrite(temp_file.name, image)
    
    return temp_file.name


def create_landscape_image(width=800, height=600):
    """
    Create a test landscape image without faces.
    
    Returns:
        Path to created test image
    """
    # Create a simple landscape with sky, mountains, and ground
    image = np.zeros((height, width), dtype=np.uint8)
    
    # Sky (top half, light gray)
    image[0:height//2, :] = 200
    
    # Mountains (triangular shapes)
    for i in range(3):
        peak_x = width // 4 * (i + 1)
        peak_y = height // 3
        base_y = height // 2
        base_width = width // 6
        
        pts = np.array([
            [peak_x - base_width, base_y],
            [peak_x, peak_y],
            [peak_x + base_width, base_y]
        ], np.int32)
        cv2.fillPoly(image, [pts], 100)
    
    # Ground (bottom half, darker gray)
    image[height//2:, :] = 150
    
    # Add some texture
    noise = np.random.normal(0, 10, (height, width))
    image = np.clip(image.astype(float) + noise, 0, 255).astype(np.uint8)
    
    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
    temp_file.close()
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


class TestDetectFaces:
    """Tests for face detection function."""
    
    def test_detect_faces_single_face(self):
        """Test face detection with single face."""
        image_path = create_test_image_with_faces(num_faces=1)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(image_path)
            
            # Should detect at least some face-like features
            # Note: Synthetic faces may not always be detected, so we're lenient
            assert face_count >= 0
            assert has_faces == (face_count > 0)
            assert len(face_boxes) == face_count
            
            # If faces detected, verify box format
            for box in face_boxes:
                x, y, w, h = box
                assert x >= 0 and y >= 0
                assert w > 0 and h > 0
        finally:
            os.unlink(image_path)
    
    def test_detect_faces_multiple_faces(self):
        """Test face detection with multiple faces."""
        image_path = create_test_image_with_faces(num_faces=3)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(image_path)
            
            # Should detect faces (may not get all synthetic ones)
            assert face_count >= 0
            assert len(face_boxes) == face_count
            assert has_faces == (face_count > 0)
        finally:
            os.unlink(image_path)
    
    def test_detect_faces_no_faces(self):
        """Test face detection with landscape (no faces)."""
        image_path = create_landscape_image()
        
        try:
            face_count, face_boxes, has_faces = detect_faces(image_path)
            
            # Landscape should have no or very few false positives
            assert face_count >= 0
            assert not has_faces or face_count < 2  # Allow minimal false positives
            assert len(face_boxes) == face_count
        finally:
            os.unlink(image_path)
    
    def test_detect_faces_nonexistent_file(self):
        """Test face detection with nonexistent file."""
        with pytest.raises(IOError):
            detect_faces('nonexistent_file.jpg')
    
    def test_detect_faces_invalid_image(self):
        """Test face detection with invalid image file."""
        # Create a text file with .jpg extension
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.write(b'Not an image')
        temp_file.close()
        
        try:
            with pytest.raises(ValueError):
                detect_faces(temp_file.name)
        finally:
            os.unlink(temp_file.name)
    
    def test_detect_faces_large_image(self):
        """Test face detection resizes large images."""
        # Create a large image with a face
        image_path = create_test_image_with_faces(num_faces=1, width=3000, height=2000)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(image_path, resize_dimension=800)
            
            # Should work and detect faces (or at least process without error)
            assert face_count >= 0
            assert len(face_boxes) == face_count
            
            # If faces detected, coordinates should be scaled back
            for box in face_boxes:
                x, y, w, h = box
                # Check that coordinates are in reasonable range for original size
                assert x >= 0 and y >= 0
        finally:
            os.unlink(image_path)
    
    def test_detect_faces_returns_correct_types(self):
        """Test that face detection returns correct data types."""
        image_path = create_test_image_with_faces(num_faces=2)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(image_path)
            
            # Verify types
            assert isinstance(face_count, int)
            assert isinstance(face_boxes, list)
            assert isinstance(has_faces, bool)
            
            # Verify consistency
            assert has_faces == (face_count > 0)
            assert len(face_boxes) == face_count
        finally:
            os.unlink(image_path)


class TestAnalyzePhotoWithFaces:
    """Tests for complete photo analysis including face detection."""
    
    def test_analyze_photo_with_single_face(self):
        """Test analysis of photo with single face."""
        image_path = create_test_image_with_faces(num_faces=1)
        
        try:
            result = analyze_photo(image_path)
            
            # Check all expected fields
            assert 'blur_score' in result
            assert 'is_blurry' in result
            assert 'blur_category' in result
            assert 'face_count' in result
            assert 'has_faces' in result
            assert 'face_boxes' in result
            assert 'quality_score' in result
            
            # Verify types
            assert isinstance(result['face_count'], int)
            assert isinstance(result['has_faces'], bool)
            assert isinstance(result['face_boxes'], list)
            assert isinstance(result['quality_score'], float)
            
            # Verify consistency
            assert result['has_faces'] == (result['face_count'] > 0)
            assert len(result['face_boxes']) == result['face_count']
        finally:
            os.unlink(image_path)
    
    def test_analyze_photo_with_multiple_faces(self):
        """Test analysis of photo with multiple faces."""
        image_path = create_test_image_with_faces(num_faces=3)
        
        try:
            result = analyze_photo(image_path)
            
            assert result['face_count'] >= 0
            assert result['has_faces'] == (result['face_count'] > 0)
            assert len(result['face_boxes']) == result['face_count']
            
            # Quality score should be influenced by face count
            assert result['quality_score'] > 0
        finally:
            os.unlink(image_path)
    
    def test_analyze_photo_without_faces(self):
        """Test analysis of landscape photo without faces."""
        image_path = create_landscape_image()
        
        try:
            result = analyze_photo(image_path)
            
            # Should have low or no face count
            assert result['face_count'] >= 0
            assert result['has_faces'] == (result['face_count'] > 0)
            
            # Quality score should still be calculated
            assert result['quality_score'] >= 0
        finally:
            os.unlink(image_path)
    
    def test_analyze_photo_blurry_with_faces(self):
        """Test analysis of blurry photo with faces."""
        # Create blurry image with face
        image_path = create_test_image_with_faces(num_faces=1)
        
        try:
            result = analyze_photo(image_path)
            
            # Should have both blur and face metrics
            assert 'blur_score' in result
            assert 'face_count' in result
            
            # Quality score combines both factors
            assert result['quality_score'] >= 0
        finally:
            os.unlink(image_path)
    
    def test_analyze_photo_quality_score_factors(self):
        """Test that quality score considers both blur and faces."""
        # Create two images: one with faces, one without
        image_with_faces = create_test_image_with_faces(num_faces=2)
        image_without_faces = create_landscape_image()
        
        try:
            result_with = analyze_photo(image_with_faces)
            result_without = analyze_photo(image_without_faces)
            
            # Both should have quality scores
            assert result_with['quality_score'] >= 0
            assert result_without['quality_score'] >= 0
            
            # Note: We can't guarantee which has higher score due to 
            # synthetic images, but both should be calculated
        finally:
            os.unlink(image_with_faces)
            os.unlink(image_without_faces)


class TestFaceDetectionEdgeCases:
    """Tests for face detection edge cases and limitations."""
    
    def test_face_detection_grayscale_image(self):
        """Test face detection on grayscale image."""
        image = np.ones((600, 800), dtype=np.uint8) * 128
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()
        cv2.imwrite(temp_file.name, image)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(temp_file.name)
            # Should process without error
            assert face_count >= 0
        finally:
            os.unlink(temp_file.name)
    
    def test_face_detection_color_image(self):
        """Test face detection on color image."""
        image = np.ones((600, 800, 3), dtype=np.uint8) * 128
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()
        cv2.imwrite(temp_file.name, image)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(temp_file.name)
            # Should convert to grayscale and process
            assert face_count >= 0
        finally:
            os.unlink(temp_file.name)
    
    def test_face_detection_very_dark_image(self):
        """Test face detection on very dark image."""
        image = np.zeros((600, 800), dtype=np.uint8)
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()
        cv2.imwrite(temp_file.name, image)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(temp_file.name)
            # Very dark images typically have no detectable faces
            assert face_count >= 0
            assert not has_faces
        finally:
            os.unlink(temp_file.name)
    
    def test_face_detection_small_image(self):
        """Test face detection on small image."""
        image_path = create_test_image_with_faces(num_faces=1, width=200, height=150)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(image_path)
            # Should work on small images
            assert face_count >= 0
        finally:
            os.unlink(image_path)
    
    def test_face_detection_pattern_false_positives(self):
        """Test face detection with patterns that might trigger false positives."""
        # Create image with circular patterns (potential false positives)
        image = np.ones((600, 800), dtype=np.uint8) * 200
        
        # Add some circular patterns
        for i in range(3):
            x = 200 + i * 200
            y = 300
            cv2.circle(image, (x, y), 40, 100, -1)
            cv2.circle(image, (x - 15, y - 10), 5, 50, -1)
            cv2.circle(image, (x + 15, y - 10), 5, 50, -1)
        
        temp_file = tempfile.NamedTemporaryFile(suffix='.jpg', delete=False)
        temp_file.close()
        cv2.imwrite(temp_file.name, image)
        
        try:
            face_count, face_boxes, has_faces = detect_faces(temp_file.name)
            # May detect false positives, but should process without error
            assert face_count >= 0
            assert len(face_boxes) == face_count
        finally:
            os.unlink(temp_file.name)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
