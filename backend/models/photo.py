"""
Photo model and CRUD operations.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List

from .database import get_db


@dataclass
class Photo:
    """
    Represents a photo file with metadata.
    
    Attributes:
        id: Unique identifier
        session_id: Parent session
        file_path: Full path to image file
        filename: Just the filename
        folder: Parent folder name (for categorization)
        timestamp: When photo was taken (EXIF or file time)
        cluster_id: Assigned cluster
    """
    id: str
    session_id: str
    file_path: str
    filename: str
    folder: Optional[str] = None
    timestamp: Optional[datetime] = None
    file_size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    camera_model: Optional[str] = None
    cluster_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "file_path": self.file_path,
            "filename": self.filename,
            "folder": self.folder,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "file_size": self.file_size,
            "width": self.width,
            "height": self.height,
            "camera_model": self.camera_model,
            "cluster_id": self.cluster_id
        }
    
    @classmethod
    def from_db_row(cls, row) -> 'Photo':
        """Create Photo from database row."""
        timestamp = None
        if row['timestamp']:
            try:
                timestamp = datetime.fromisoformat(row['timestamp'])
            except (ValueError, TypeError):
                pass
        
        return cls(
            id=row['id'],
            session_id=row['session_id'],
            file_path=row['file_path'],
            filename=row['filename'],
            folder=row['folder'],
            timestamp=timestamp,
            file_size=row['file_size'],
            width=row['width'],
            height=row['height'],
            camera_model=row['camera_model'],
            cluster_id=row['cluster_id']
        )


def create_photo(
    session_id: str,
    file_path: str,
    filename: str,
    folder: Optional[str] = None,
    timestamp: Optional[datetime] = None,
    file_size: Optional[int] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    camera_model: Optional[str] = None,
    cluster_id: Optional[str] = None
) -> Photo:
    """
    Create a new photo record.
    
    Args:
        session_id: Parent session UUID
        file_path: Full path to image file
        filename: Just the filename
        folder: Parent folder name (optional)
        timestamp: When photo was taken (optional)
        file_size: File size in bytes (optional)
        width: Image width in pixels (optional)
        height: Image height in pixels (optional)
        camera_model: Camera model from EXIF (optional)
        cluster_id: Assigned cluster UUID (optional)
        
    Returns:
        Photo: Created photo object
    """
    photo_id = str(uuid.uuid4())
    
    photo = Photo(
        id=photo_id,
        session_id=session_id,
        file_path=file_path,
        filename=filename,
        folder=folder,
        timestamp=timestamp,
        file_size=file_size,
        width=width,
        height=height,
        camera_model=camera_model,
        cluster_id=cluster_id
    )
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO photos (
            id, session_id, file_path, filename, folder, timestamp,
            file_size, width, height, camera_model, cluster_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        photo.id,
        photo.session_id,
        photo.file_path,
        photo.filename,
        photo.folder,
        photo.timestamp.isoformat() if photo.timestamp else None,
        photo.file_size,
        photo.width,
        photo.height,
        photo.camera_model,
        photo.cluster_id
    ))
    
    conn.commit()
    
    return photo


def get_photo(photo_id: str) -> Optional[Photo]:
    """
    Get a photo by ID.
    
    Args:
        photo_id: Photo UUID
        
    Returns:
        Photo: Photo object or None if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM photos WHERE id = ?", (photo_id,))
    row = cursor.fetchone()
    
    if row is None:
        return None
    
    return Photo.from_db_row(row)


def update_photo(
    photo_id: str,
    folder: Optional[str] = None,
    timestamp: Optional[datetime] = None,
    file_size: Optional[int] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    camera_model: Optional[str] = None,
    cluster_id: Optional[str] = None
) -> Optional[Photo]:
    """
    Update a photo record.
    
    Args:
        photo_id: Photo UUID
        folder: Parent folder name (optional)
        timestamp: When photo was taken (optional)
        file_size: File size in bytes (optional)
        width: Image width in pixels (optional)
        height: Image height in pixels (optional)
        camera_model: Camera model from EXIF (optional)
        cluster_id: Assigned cluster UUID (optional)
        
    Returns:
        Photo: Updated photo or None if not found
    """
    photo = get_photo(photo_id)
    if photo is None:
        return None
    
    # Update fields if provided
    if folder is not None:
        photo.folder = folder
    if timestamp is not None:
        photo.timestamp = timestamp
    if file_size is not None:
        photo.file_size = file_size
    if width is not None:
        photo.width = width
    if height is not None:
        photo.height = height
    if camera_model is not None:
        photo.camera_model = camera_model
    if cluster_id is not None:
        photo.cluster_id = cluster_id
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE photos 
        SET folder = ?, timestamp = ?, file_size = ?, 
            width = ?, height = ?, camera_model = ?, cluster_id = ?
        WHERE id = ?
    """, (
        photo.folder,
        photo.timestamp.isoformat() if photo.timestamp else None,
        photo.file_size,
        photo.width,
        photo.height,
        photo.camera_model,
        photo.cluster_id,
        photo_id
    ))
    
    conn.commit()
    
    return photo


def delete_photo(photo_id: str) -> bool:
    """
    Delete a photo record.
    
    Args:
        photo_id: Photo UUID
        
    Returns:
        bool: True if photo was deleted, False if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM photos WHERE id = ?", (photo_id,))
    conn.commit()
    
    return cursor.rowcount > 0


def get_photos_by_session(
    session_id: str,
    cluster_id: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0
) -> List[Photo]:
    """
    Get photos for a session.
    
    Args:
        session_id: Session UUID
        cluster_id: Filter by cluster UUID (optional)
        limit: Maximum number of results (optional)
        offset: Number of results to skip (default 0)
        
    Returns:
        List[Photo]: List of photos ordered by timestamp
    """
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM photos WHERE session_id = ?"
    params = [session_id]
    
    if cluster_id is not None:
        query += " AND cluster_id = ?"
        params.append(cluster_id)
    
    query += " ORDER BY timestamp ASC, filename ASC"
    
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    
    if offset > 0:
        query += " OFFSET ?"
        params.append(offset)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    return [Photo.from_db_row(row) for row in rows]


def list_photos(
    limit: Optional[int] = None,
    offset: int = 0
) -> List[Photo]:
    """
    List all photos.
    
    Args:
        limit: Maximum number of results (optional)
        offset: Number of results to skip (default 0)
        
    Returns:
        List[Photo]: List of photos ordered by timestamp
    """
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM photos ORDER BY timestamp ASC, filename ASC"
    params = []
    
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    
    if offset > 0:
        query += " OFFSET ?"
        params.append(offset)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    return [Photo.from_db_row(row) for row in rows]


def get_photo_by_path(session_id: str, file_path: str) -> Optional[Photo]:
    """
    Get a photo by session and file path.
    
    Args:
        session_id: Session UUID
        file_path: Full path to image file
        
    Returns:
        Photo: Photo object or None if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT * FROM photos WHERE session_id = ? AND file_path = ?",
        (session_id, file_path)
    )
    row = cursor.fetchone()
    
    if row is None:
        return None
    
    return Photo.from_db_row(row)


def bulk_create_photos(photos: List[Photo]) -> int:
    """
    Bulk insert multiple photos.
    
    Args:
        photos: List of Photo objects to insert
        
    Returns:
        int: Number of photos inserted
    """
    if not photos:
        return 0
    
    conn = get_db()
    cursor = conn.cursor()
    
    data = [
        (
            photo.id,
            photo.session_id,
            photo.file_path,
            photo.filename,
            photo.folder,
            photo.timestamp.isoformat() if photo.timestamp else None,
            photo.file_size,
            photo.width,
            photo.height,
            photo.camera_model,
            photo.cluster_id
        )
        for photo in photos
    ]
    
    cursor.executemany("""
        INSERT INTO photos (
            id, session_id, file_path, filename, folder, timestamp,
            file_size, width, height, camera_model, cluster_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, data)
    
    conn.commit()
    
    return len(photos)
