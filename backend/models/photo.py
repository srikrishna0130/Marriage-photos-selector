"""Photo model and CRUD operations."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any, List

from .database import get_db


@dataclass
class Photo:
    """A photo file with extracted metadata."""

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

    def to_dict(self) -> Dict[str, Any]:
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
        }

    @classmethod
    def from_db_row(cls, row) -> 'Photo':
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
) -> Photo:
    """Insert a new photo row and return the populated Photo dataclass."""
    photo = Photo(
        id=str(uuid.uuid4()),
        session_id=session_id,
        file_path=file_path,
        filename=filename,
        folder=folder,
        timestamp=timestamp,
        file_size=file_size,
        width=width,
        height=height,
        camera_model=camera_model,
    )

    conn = get_db()
    conn.execute(
        """
        INSERT INTO photos (
            id, session_id, file_path, filename, folder, timestamp,
            file_size, width, height, camera_model
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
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
        ),
    )
    conn.commit()
    return photo


def get_photo(photo_id: str) -> Optional[Photo]:
    conn = get_db()
    row = conn.execute("SELECT * FROM photos WHERE id = ?", (photo_id,)).fetchone()
    return Photo.from_db_row(row) if row else None


def update_photo(
    photo_id: str,
    folder: Optional[str] = None,
    timestamp: Optional[datetime] = None,
    file_size: Optional[int] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    camera_model: Optional[str] = None,
) -> Optional[Photo]:
    photo = get_photo(photo_id)
    if photo is None:
        return None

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

    conn = get_db()
    conn.execute(
        """
        UPDATE photos
        SET folder = ?, timestamp = ?, file_size = ?,
            width = ?, height = ?, camera_model = ?
        WHERE id = ?
        """,
        (
            photo.folder,
            photo.timestamp.isoformat() if photo.timestamp else None,
            photo.file_size,
            photo.width,
            photo.height,
            photo.camera_model,
            photo_id,
        ),
    )
    conn.commit()
    return photo


def delete_photo(photo_id: str) -> bool:
    conn = get_db()
    cursor = conn.execute("DELETE FROM photos WHERE id = ?", (photo_id,))
    conn.commit()
    return cursor.rowcount > 0


def get_photos_by_session(
    session_id: str,
    limit: Optional[int] = None,
    offset: int = 0,
) -> List[Photo]:
    conn = get_db()
    query = "SELECT * FROM photos WHERE session_id = ? ORDER BY timestamp ASC, filename ASC"
    params: list = [session_id]
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    if offset > 0:
        query += " OFFSET ?"
        params.append(offset)

    return [Photo.from_db_row(row) for row in conn.execute(query, params).fetchall()]


def list_photos(limit: Optional[int] = None, offset: int = 0) -> List[Photo]:
    conn = get_db()
    query = "SELECT * FROM photos ORDER BY timestamp ASC, filename ASC"
    params: list = []
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    if offset > 0:
        query += " OFFSET ?"
        params.append(offset)

    return [Photo.from_db_row(row) for row in conn.execute(query, params).fetchall()]


def get_photo_by_path(session_id: str, file_path: str) -> Optional[Photo]:
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM photos WHERE session_id = ? AND file_path = ?",
        (session_id, file_path),
    ).fetchone()
    return Photo.from_db_row(row) if row else None


def bulk_create_photos(photos: List[Photo]) -> int:
    if not photos:
        return 0

    conn = get_db()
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
        )
        for photo in photos
    ]
    conn.executemany(
        """
        INSERT INTO photos (
            id, session_id, file_path, filename, folder, timestamp,
            file_size, width, height, camera_model
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        data,
    )
    conn.commit()
    return len(photos)
