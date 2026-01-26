"""
Tests for EXIF reader utility.
"""

import pytest
from datetime import datetime
from pathlib import Path
from PIL import Image
import tempfile
import os

from utils.exif_reader import (
    extract_exif_data,
    is_supported_image,
    _extract_timestamp,
    _extract_camera_model,
    _get_file_modified_time
)


@pytest.fixture
def temp_image_with_exif():
    """Create a temporary JPEG image with EXIF data."""
    # Create a temporary file
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
        temp_path = f.name
    
    # Create a simple image
    img = Image.new('RGB', (100, 100), color='red')
    
    # Add EXIF data
    exif = img.getexif()
    exif[36867] = "2024:01:15 14:30:45"  # DateTimeOriginal
    exif[272] = "Canon EOS R5"  # Model
    
    img.save(temp_path, exif=exif)
    
    yield temp_path
    
    # Cleanup
    try:
        os.unlink(temp_path)
    except:
        pass


@pytest.fixture
def temp_image_no_exif():
    """Create a temporary JPEG image without EXIF data."""
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
        temp_path = f.name
    
    img = Image.new('RGB', (200, 150), color='blue')
    img.save(temp_path)
    
    yield temp_path
    
    try:
        os.unlink(temp_path)
    except:
        pass


@pytest.fixture
def temp_non_image():
    """Create a temporary non-image file."""
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
        f.write(b"Not an image")
        temp_path = f.name
    
    yield temp_path
    
    try:
        os.unlink(temp_path)
    except:
        pass


def test_extract_exif_with_data(temp_image_with_exif):
    """Test extracting EXIF data from image with EXIF."""
    result = extract_exif_data(temp_image_with_exif)
    
    assert result['has_exif'] is True
    assert result['timestamp'] is not None
    assert result['timestamp'].year == 2024
    assert result['timestamp'].month == 1
    assert result['timestamp'].day == 15
    assert result['camera_model'] == "Canon EOS R5"
    assert result['width'] == 100
    assert result['height'] == 100


def test_extract_exif_without_data(temp_image_no_exif):
    """Test extracting data from image without EXIF."""
    result = extract_exif_data(temp_image_no_exif)
    
    assert result['has_exif'] is False
    assert result['timestamp'] is not None  # Should fall back to file time
    assert result['camera_model'] is None
    assert result['width'] == 200
    assert result['height'] == 150


def test_extract_exif_invalid_file(temp_non_image):
    """Test handling of non-image file."""
    result = extract_exif_data(temp_non_image)
    
    # Should handle gracefully and try to get file time
    assert result['timestamp'] is not None  # File modified time
    assert result['has_exif'] is False
    assert result['camera_model'] is None


def test_extract_exif_missing_file():
    """Test handling of missing file."""
    result = extract_exif_data("/nonexistent/file.jpg")
    
    assert result['timestamp'] is None
    assert result['has_exif'] is False


def test_is_supported_image():
    """Test file type detection."""
    assert is_supported_image("photo.jpg") is True
    assert is_supported_image("photo.jpeg") is True
    assert is_supported_image("photo.JPG") is True
    assert is_supported_image("photo.JPEG") is True
    assert is_supported_image("photo.png") is False
    assert is_supported_image("photo.gif") is False
    assert is_supported_image("document.txt") is False
    assert is_supported_image("photo") is False


def test_get_file_modified_time(temp_image_no_exif):
    """Test getting file modification time."""
    timestamp = _get_file_modified_time(temp_image_no_exif)
    
    assert timestamp is not None
    assert isinstance(timestamp, datetime)
    # Should be recent (within last minute)
    now = datetime.now()
    diff = (now - timestamp).total_seconds()
    assert diff < 60  # Less than 1 minute ago


def test_get_file_modified_time_missing():
    """Test getting modification time of missing file."""
    timestamp = _get_file_modified_time("/nonexistent/file.jpg")
    assert timestamp is None


def test_extract_timestamp_from_exif():
    """Test timestamp extraction from EXIF object."""
    # Mock EXIF data
    class MockExif(dict):
        pass
    
    exif = MockExif()
    exif[36867] = "2023:12:25 18:45:30"
    
    timestamp = _extract_timestamp(exif)
    
    assert timestamp is not None
    assert timestamp.year == 2023
    assert timestamp.month == 12
    assert timestamp.day == 25
    assert timestamp.hour == 18
    assert timestamp.minute == 45
    assert timestamp.second == 30


def test_extract_timestamp_fallback():
    """Test timestamp extraction with fallback tags."""
    class MockExif(dict):
        pass
    
    # Test with DateTimeDigitized (36868)
    exif = MockExif()
    exif[36868] = "2023:11:20 12:00:00"
    timestamp = _extract_timestamp(exif)
    assert timestamp is not None
    assert timestamp.year == 2023
    
    # Test with DateTime (306)
    exif = MockExif()
    exif[306] = "2023:10:15 09:30:00"
    timestamp = _extract_timestamp(exif)
    assert timestamp is not None
    assert timestamp.year == 2023


def test_extract_timestamp_invalid():
    """Test timestamp extraction with invalid data."""
    class MockExif(dict):
        pass
    
    exif = MockExif()
    exif[36867] = "invalid date"
    
    timestamp = _extract_timestamp(exif)
    assert timestamp is None


def test_extract_camera_model():
    """Test camera model extraction."""
    class MockExif(dict):
        pass
    
    exif = MockExif()
    exif[272] = "  Nikon D850  "
    
    model = _extract_camera_model(exif)
    assert model == "Nikon D850"


def test_extract_camera_model_missing():
    """Test camera model extraction when missing."""
    class MockExif(dict):
        pass
    
    exif = MockExif()
    model = _extract_camera_model(exif)
    assert model is None
