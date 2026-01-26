"""
EXIF data extraction utility.

Extracts timestamp and metadata from image files using PIL.
"""

from PIL import Image
from PIL.ExifTags import TAGS
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


def extract_exif_data(image_path: str) -> Dict[str, Any]:
    """
    Extract EXIF data from an image file.
    
    Args:
        image_path: Full path to image file
        
    Returns:
        Dict containing:
        - timestamp: datetime when photo was taken (or None)
        - camera_model: Camera model string (or None)
        - width: Image width in pixels
        - height: Image height in pixels
        - has_exif: Whether EXIF data was found
    """
    result = {
        'timestamp': None,
        'camera_model': None,
        'width': None,
        'height': None,
        'has_exif': False
    }
    
    try:
        with Image.open(image_path) as img:
            # Get image dimensions
            result['width'] = img.width
            result['height'] = img.height
            
            # Try to get EXIF data
            exif = img.getexif()
            
            if exif:
                result['has_exif'] = True
                
                # Extract timestamp - try multiple EXIF tags
                timestamp = _extract_timestamp(exif)
                if timestamp:
                    result['timestamp'] = timestamp
                
                # Extract camera model
                camera_model = _extract_camera_model(exif)
                if camera_model:
                    result['camera_model'] = camera_model
            
            # Fallback to file modified time if no EXIF timestamp
            if result['timestamp'] is None:
                result['timestamp'] = _get_file_modified_time(image_path)
                
    except Exception as e:
        logger.warning(f"Error reading EXIF from {image_path}: {e}")
        # Still try to get file modified time as fallback
        result['timestamp'] = _get_file_modified_time(image_path)
    
    return result


def _extract_timestamp(exif) -> Optional[datetime]:
    """
    Extract timestamp from EXIF data.
    
    Tries the following tags in order:
    1. DateTimeOriginal (36867) - when photo was taken
    2. DateTimeDigitized (36868) - when photo was digitized
    3. DateTime (306) - file modification date
    
    Args:
        exif: PIL EXIF data object
        
    Returns:
        datetime object or None if no valid timestamp found
    """
    # Try DateTimeOriginal first (most accurate)
    datetime_str = exif.get(36867)  # DateTimeOriginal
    
    if not datetime_str:
        datetime_str = exif.get(36868)  # DateTimeDigitized
    
    if not datetime_str:
        datetime_str = exif.get(306)  # DateTime
    
    if datetime_str:
        try:
            # EXIF datetime format: "YYYY:MM:DD HH:MM:SS"
            return datetime.strptime(datetime_str, "%Y:%m:%d %H:%M:%S")
        except (ValueError, TypeError) as e:
            logger.debug(f"Could not parse EXIF datetime '{datetime_str}': {e}")
    
    return None


def _extract_camera_model(exif) -> Optional[str]:
    """
    Extract camera model from EXIF data.
    
    Args:
        exif: PIL EXIF data object
        
    Returns:
        Camera model string or None
    """
    # Try Model tag (272)
    model = exif.get(272)
    
    if model and isinstance(model, str):
        return model.strip()
    
    return None


def _get_file_modified_time(file_path: str) -> Optional[datetime]:
    """
    Get file modification time as fallback timestamp.
    
    Args:
        file_path: Full path to file
        
    Returns:
        datetime object or None if file doesn't exist
    """
    try:
        path = Path(file_path)
        if path.exists():
            timestamp = path.stat().st_mtime
            return datetime.fromtimestamp(timestamp)
    except Exception as e:
        logger.warning(f"Could not get file modified time for {file_path}: {e}")
    
    return None


def is_supported_image(file_path: str) -> bool:
    """
    Check if file is a supported image format.
    
    Args:
        file_path: Full path to file
        
    Returns:
        True if file extension is .jpg or .jpeg (case-insensitive)
    """
    path = Path(file_path)
    ext = path.suffix.lower()
    return ext in ['.jpg', '.jpeg']
