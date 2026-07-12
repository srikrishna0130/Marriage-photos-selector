"""
Photo scanning service.

Recursively scans directories for photos, extracts metadata, and stores in database.
"""

import hashlib
import logging
import os
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from models.photo import Photo, bulk_create_photos
from models.database import get_db
from utils.exif_reader import extract_exif_data, is_supported_image

logger = logging.getLogger(__name__)


class ScanStatistics:
    """Statistics from a photo scan operation."""
    
    def __init__(self):
        self.total_found = 0
        self.total_processed = 0
        self.total_skipped = 0
        self.total_errors = 0
        self.start_time = datetime.now()
        self.end_time = None
    
    def finish(self):
        """Mark scan as finished."""
        self.end_time = datetime.now()
    
    def duration_seconds(self) -> float:
        """Get scan duration in seconds."""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return (datetime.now() - self.start_time).total_seconds()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'total_found': self.total_found,
            'total_processed': self.total_processed,
            'total_skipped': self.total_skipped,
            'total_errors': self.total_errors,
            'duration_seconds': self.duration_seconds()
        }


def scan_directory(
    session_id: str,
    directory_path: str,
    recursive: bool = True,
    progress_interval: int = 100
) -> ScanStatistics:
    """
    Scan directory for photos and add to database.
    
    Args:
        session_id: Session UUID to associate photos with
        directory_path: Root directory to scan
        recursive: Whether to scan subdirectories
        progress_interval: Log progress every N photos
        
    Returns:
        ScanStatistics: Statistics about the scan operation
        
    Raises:
        ValueError: If directory doesn't exist
    """
    path = Path(directory_path)
    
    if not path.exists() or not path.is_dir():
        raise ValueError(f"Directory does not exist: {directory_path}")
    
    logger.info(f"Starting photo scan of {directory_path} (recursive={recursive})")
    
    stats = ScanStatistics()
    
    # Find all image files
    image_files = _find_image_files(path, recursive)
    stats.total_found = len(image_files)
    
    logger.info(f"Found {stats.total_found} image files")
    
    # Process files in batches. A scan is additive: photos already present
    # in the session are skipped so rescans can safely pick up only new files.
    existing = _get_existing_photo_index(session_id)
    existing_paths = existing['paths']
    existing_keys = existing['keys']
    batch_size = 100
    photos_to_insert = []

    for idx, file_path in enumerate(image_files, 1):
        try:
            absolute_path = str(file_path.absolute())
            normalized_path = _normalize_path_for_match(absolute_path)
            folder_key = (file_path.parent.name or '').strip().lower()
            filename_key = file_path.name.strip().lower()
            identity_key = (folder_key, filename_key)
            if normalized_path in existing_paths or identity_key in existing_keys:
                stats.total_skipped += 1
                continue

            photo = _process_photo_file(session_id, file_path)
            
            if photo:
                photos_to_insert.append(photo)
                existing_paths.add(normalized_path)
                existing_keys.add(identity_key)
                stats.total_processed += 1
                
                # Insert batch when full
                if len(photos_to_insert) >= batch_size:
                    bulk_create_photos(photos_to_insert)
                    photos_to_insert = []
            else:
                stats.total_skipped += 1
                
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            stats.total_errors += 1
        
        # Log progress
        if idx % progress_interval == 0:
            logger.info(f"Progress: {idx}/{stats.total_found} photos processed")
    
    # Insert remaining photos
    if photos_to_insert:
        bulk_create_photos(photos_to_insert)
    
    stats.finish()
    
    logger.info(
        f"Scan complete: {stats.total_processed} processed, "
        f"{stats.total_skipped} skipped, {stats.total_errors} errors "
        f"in {stats.duration_seconds():.1f}s"
    )
    
    return stats


def _find_image_files(directory: Path, recursive: bool) -> List[Path]:
    """
    Find all image files in directory.
    
    Args:
        directory: Directory to scan
        recursive: Whether to scan subdirectories
        
    Returns:
        List of Path objects for image files
    """
    image_files = set()  # Use set to avoid duplicates
    
    if recursive:
        # Recursively find all .jpg and .jpeg files
        for pattern in ['**/*.jpg', '**/*.jpeg', '**/*.JPG', '**/*.JPEG']:
            image_files.update(directory.glob(pattern))
    else:
        # Only scan current directory
        for pattern in ['*.jpg', '*.jpeg', '*.JPG', '*.JPEG']:
            image_files.update(directory.glob(pattern))
    
    # Convert to list and sort by path for consistent ordering
    image_files = sorted(list(image_files))
    
    return image_files


def _normalize_path_for_match(file_path: str) -> str:
    """Normalize a path for case-insensitive path comparison on Windows."""
    return os.path.normcase(os.path.normpath(file_path))


def _get_existing_photo_index(session_id: str) -> Dict[str, set]:
    """Return existing session photos indexed by path and (folder, filename)."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT file_path, folder, filename FROM photos WHERE session_id = ?",
        (session_id,),
    )
    rows = cursor.fetchall()
    paths = {
        _normalize_path_for_match(row['file_path'])
        for row in rows
        if row['file_path']
    }
    keys = {
        ((row['folder'] or '').strip().lower(), (row['filename'] or '').strip().lower())
        for row in rows
        if row['filename']
    }
    return {'paths': paths, 'keys': keys}


def _process_photo_file(session_id: str, file_path: Path) -> Optional[Photo]:
    """
    Process a single photo file and create Photo object.
    
    Args:
        session_id: Session UUID
        file_path: Path to image file
        
    Returns:
        Photo object or None if file should be skipped
    """
    # Verify file is a supported image
    if not is_supported_image(str(file_path)):
        logger.debug(f"Skipping unsupported file: {file_path}")
        return None
    
    # Get file metadata
    file_size = file_path.stat().st_size
    
    # Extract EXIF data
    exif_data = extract_exif_data(str(file_path))
    
    # Get folder name (parent directory name)
    folder = file_path.parent.name
    
    # Create Photo object
    photo = Photo(
        id=str(uuid.uuid4()),
        session_id=session_id,
        file_path=str(file_path.absolute()),
        filename=file_path.name,
        folder=folder,
        timestamp=exif_data['timestamp'],
        file_size=file_size,
        width=exif_data['width'],
        height=exif_data['height'],
        camera_model=exif_data['camera_model'],
    )
    
    return photo


def compute_file_hash(file_path: str, algorithm: str = 'md5') -> str:
    """
    Compute hash of file for deduplication.
    
    Args:
        file_path: Full path to file
        algorithm: Hash algorithm ('md5' or 'sha256')
        
    Returns:
        Hex digest of file hash
        
    Note:
        This function is provided for future deduplication features.
        Currently not used by scan_directory.
    """
    if algorithm == 'md5':
        hasher = hashlib.md5()
    elif algorithm == 'sha256':
        hasher = hashlib.sha256()
    else:
        raise ValueError(f"Unsupported hash algorithm: {algorithm}")
    
    with open(file_path, 'rb') as f:
        # Read file in chunks to handle large files
        while chunk := f.read(8192):
            hasher.update(chunk)
    
    return hasher.hexdigest()
