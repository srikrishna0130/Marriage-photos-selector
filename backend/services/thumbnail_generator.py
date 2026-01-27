"""
Thumbnail generation service.

Generates and caches thumbnails for fast photo display.
"""

import hashlib
import logging
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

# Thumbnail configuration
THUMBNAIL_WIDTH = 300
THUMBNAIL_QUALITY = 85
THUMBNAIL_FORMAT = 'JPEG'


class ThumbnailGenerator:
    """Service for generating and caching photo thumbnails."""
    
    def __init__(self, cache_dir: Optional[Path] = None):
        """
        Initialize thumbnail generator.
        
        Args:
            cache_dir: Directory to store cached thumbnails. 
                      Defaults to .thumbnails in project root.
        """
        if cache_dir is None:
            # Default to .thumbnails in project root (parent of backend/)
            project_root = Path(__file__).parent.parent.parent
            cache_dir = project_root / '.thumbnails'
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        logger.info(f"Thumbnail cache directory: {self.cache_dir}")
    
    def _calculate_file_hash(self, image_path: Path) -> str:
        """
        Calculate SHA256 hash of image file.
        
        Args:
            image_path: Path to image file
            
        Returns:
            Hex digest of file hash
        """
        sha256 = hashlib.sha256()
        with open(image_path, 'rb') as f:
            # Read in chunks to handle large files efficiently
            for chunk in iter(lambda: f.read(8192), b''):
                sha256.update(chunk)
        return sha256.hexdigest()
    
    def _get_thumbnail_path(self, image_path: Path) -> Path:
        """
        Get cached thumbnail path for an image.
        
        Args:
            image_path: Path to original image
            
        Returns:
            Path to cached thumbnail
        """
        file_hash = self._calculate_file_hash(image_path)
        thumbnail_filename = f"{file_hash}.jpg"
        return self.cache_dir / thumbnail_filename
    
    def generate_thumbnail(self, image_path: Path) -> Optional[Path]:
        """
        Generate thumbnail for an image, using cache if available.
        
        Args:
            image_path: Path to original image
            
        Returns:
            Path to thumbnail, or None if generation failed
        """
        try:
            image_path = Path(image_path)
            
            # Check if image file exists
            if not image_path.exists():
                logger.error(f"Image file not found: {image_path}")
                return None
            
            # Check cache first
            thumbnail_path = self._get_thumbnail_path(image_path)
            if thumbnail_path.exists():
                logger.debug(f"Using cached thumbnail: {thumbnail_path}")
                return thumbnail_path
            
            # Generate new thumbnail
            logger.info(f"Generating thumbnail for: {image_path.name}")
            
            # Open image with Pillow
            with Image.open(image_path) as img:
                # Auto-rotate based on EXIF orientation
                img = ImageOps.exif_transpose(img)
                
                # Convert to RGB if needed (handles RGBA, L, etc.)
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                
                # Calculate thumbnail dimensions (maintain aspect ratio)
                width, height = img.size
                aspect_ratio = height / width
                thumbnail_height = int(THUMBNAIL_WIDTH * aspect_ratio)
                
                # Resize image
                img.thumbnail((THUMBNAIL_WIDTH, thumbnail_height), Image.Resampling.LANCZOS)
                
                # Save thumbnail
                img.save(
                    thumbnail_path,
                    format=THUMBNAIL_FORMAT,
                    quality=THUMBNAIL_QUALITY,
                    optimize=True
                )
            
            logger.debug(f"Thumbnail saved: {thumbnail_path}")
            return thumbnail_path
            
        except Exception as e:
            logger.error(f"Failed to generate thumbnail for {image_path}: {e}")
            return None
    
    def clear_cache(self):
        """Remove all cached thumbnails."""
        try:
            for thumbnail_file in self.cache_dir.glob('*.jpg'):
                thumbnail_file.unlink()
            logger.info("Thumbnail cache cleared")
        except Exception as e:
            logger.error(f"Failed to clear thumbnail cache: {e}")


def generate_thumbnail(image_path: Path, cache_dir: Optional[Path] = None) -> Optional[Path]:
    """
    Convenience function to generate a single thumbnail.
    
    Args:
        image_path: Path to image file
        cache_dir: Optional cache directory
        
    Returns:
        Path to thumbnail, or None if generation failed
    """
    generator = ThumbnailGenerator(cache_dir=cache_dir)
    return generator.generate_thumbnail(image_path)
