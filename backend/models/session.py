"""
Session model and CRUD operations.
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List

from .database import get_db


class SessionStatus(Enum):
    """Session status values."""
    CREATED = "created"
    ANALYZING = "analyzing"
    READY = "ready"
    COMPLETED = "completed"


@dataclass
class Session:
    """
    Represents a photo review session.
    
    Attributes:
        id: Unique identifier (UUID)
        name: Display name for session
        photo_dir: Source directory for photos
        status: Current session status
        total_photos: Count of all photos
        reviewed_count: Photos user has reviewed
        settings: Configuration dict
    """
    id: str
    name: str
    photo_dir: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    status: SessionStatus = SessionStatus.CREATED
    total_photos: int = 0
    reviewed_count: int = 0
    last_position: int = 0
    settings: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "name": self.name,
            "photo_dir": self.photo_dir,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "status": self.status.value,
            "total_photos": self.total_photos,
            "reviewed_count": self.reviewed_count,
            "last_position": self.last_position,
            "settings": self.settings
        }
    
    @classmethod
    def from_db_row(cls, row) -> 'Session':
        """Create Session from database row."""
        settings = json.loads(row['settings_json']) if row['settings_json'] else {}
        
        return cls(
            id=row['id'],
            name=row['name'],
            photo_dir=row['photo_dir'],
            created_at=datetime.fromisoformat(row['created_at']),
            updated_at=datetime.fromisoformat(row['updated_at']),
            status=SessionStatus(row['status']),
            total_photos=row['total_photos'],
            reviewed_count=row['reviewed_count'],
            last_position=row['last_position'] or 0,
            settings=settings
        )


def create_session(
    name: str,
    photo_dir: str,
    settings: Optional[Dict[str, Any]] = None
) -> Session:
    """
    Create a new session.
    
    Args:
        name: Display name for session
        photo_dir: Source directory for photos
        settings: Optional configuration dict
        
    Returns:
        Session: Created session object
    """
    session_id = str(uuid.uuid4())
    now = datetime.now()
    settings = settings or {}
    
    session = Session(
        id=session_id,
        name=name,
        photo_dir=photo_dir,
        created_at=now,
        updated_at=now,
        status=SessionStatus.CREATED,
        settings=settings
    )
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO sessions (
            id, name, photo_dir, created_at, updated_at,
            status, total_photos, reviewed_count, last_position, settings_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        session.id,
        session.name,
        session.photo_dir,
        session.created_at.isoformat(),
        session.updated_at.isoformat(),
        session.status.value,
        session.total_photos,
        session.reviewed_count,
        session.last_position,
        json.dumps(session.settings)
    ))
    
    conn.commit()
    
    return session


def get_session(session_id: str) -> Optional[Session]:
    """
    Get a session by ID.
    
    Args:
        session_id: Session UUID
        
    Returns:
        Session: Session object or None if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    row = cursor.fetchone()
    
    if row is None:
        return None
    
    return Session.from_db_row(row)


def update_session(
    session_id: str,
    name: Optional[str] = None,
    status: Optional[SessionStatus] = None,
    total_photos: Optional[int] = None,
    reviewed_count: Optional[int] = None,
    last_position: Optional[int] = None,
    settings: Optional[Dict[str, Any]] = None
) -> Optional[Session]:
    """
    Update a session.
    
    Args:
        session_id: Session UUID
        name: New name (optional)
        status: New status (optional)
        total_photos: New total count (optional)
        reviewed_count: New reviewed count (optional)
        last_position: Last viewed photo position (optional)
        settings: New settings (optional)
        
    Returns:
        Session: Updated session or None if not found
    """
    session = get_session(session_id)
    if session is None:
        return None
    
    # Update fields
    if name is not None:
        session.name = name
    if status is not None:
        session.status = status
    if total_photos is not None:
        session.total_photos = total_photos
    if reviewed_count is not None:
        session.reviewed_count = reviewed_count
    if last_position is not None:
        session.last_position = last_position
    if settings is not None:
        session.settings = settings
    
    session.updated_at = datetime.now()
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE sessions 
        SET name = ?, status = ?, total_photos = ?, 
            reviewed_count = ?, last_position = ?, settings_json = ?, updated_at = ?
        WHERE id = ?
    """, (
        session.name,
        session.status.value,
        session.total_photos,
        session.reviewed_count,
        session.last_position,
        json.dumps(session.settings),
        session.updated_at.isoformat(),
        session_id
    ))
    
    conn.commit()
    
    return session


def delete_session(session_id: str) -> bool:
    """
    Delete a session and all related data.
    
    Args:
        session_id: Session UUID
        
    Returns:
        bool: True if session was deleted, False if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    
    return cursor.rowcount > 0


def list_sessions(
    status: Optional[SessionStatus] = None,
    limit: Optional[int] = None,
    offset: int = 0
) -> List[Session]:
    """
    List sessions with optional filtering.
    
    Args:
        status: Filter by status (optional)
        limit: Maximum number of results (optional)
        offset: Number of results to skip (default 0)
        
    Returns:
        List[Session]: List of sessions ordered by updated_at DESC
    """
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM sessions"
    params = []
    
    if status is not None:
        query += " WHERE status = ?"
        params.append(status.value)
    
    query += " ORDER BY updated_at DESC"
    
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    
    if offset > 0:
        query += " OFFSET ?"
        params.append(offset)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    return [Session.from_db_row(row) for row in rows]


def get_session_stats(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Get statistics for a session.
    
    Args:
        session_id: Session UUID
        
    Returns:
        dict: Statistics including photo counts by category
    """
    session = get_session(session_id)
    if session is None:
        return None
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Get category counts
    cursor.execute("""
        SELECT category, COUNT(*) as count
        FROM photo_selections
        WHERE session_id = ?
        GROUP BY category
    """, (session_id,))
    
    category_counts = {row['category']: row['count'] for row in cursor.fetchall() if row['category']}
    
    # Get sampled count
    cursor.execute("""
        SELECT COUNT(*) as count
        FROM photo_selections
        WHERE session_id = ? AND is_sampled = TRUE
    """, (session_id,))
    
    sampled_count = cursor.fetchone()['count']
    
    return {
        'session_id': session_id,
        'total_photos': session.total_photos,
        'reviewed_count': session.reviewed_count,
        'last_position': session.last_position,
        'sampled_count': sampled_count,
        'by_category': {
            'MUST_HAVE': category_counts.get('MUST_HAVE', 0),
            'GOOD': category_counts.get('GOOD', 0),
            'MAYBE': category_counts.get('MAYBE', 0),
            'DISCARD': category_counts.get('DISCARD', 0)
        }
    }
