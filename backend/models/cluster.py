"""
Cluster model and CRUD operations.
"""

import uuid
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass

from models.database import get_db


@dataclass
class Cluster:
    """
    Time-based photo cluster.
    
    Attributes:
        id: Unique cluster ID
        session_id: Parent session ID
        name: User-editable display name
        auto_name: System-generated name
        start_time: Earliest photo in cluster
        end_time: Latest photo in cluster
        photo_count: Total photos
        sampled_count: Photos selected for review
        importance_score: For sampling priority
        folder_source: Most common folder in cluster
    """
    id: str
    session_id: str
    name: Optional[str] = None
    auto_name: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    photo_count: int = 0
    sampled_count: int = 0
    importance_score: float = 0.0
    folder_source: Optional[str] = None
    
    @property
    def display_name(self) -> str:
        """Return user name if set, else auto name."""
        return self.name or self.auto_name or f"Cluster {self.id[:8]}"
    
    @property
    def duration_minutes(self) -> Optional[float]:
        """Duration of cluster in minutes."""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds() / 60
        return None
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "name": self.name,
            "auto_name": self.auto_name,
            "display_name": self.display_name,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_minutes": self.duration_minutes,
            "photo_count": self.photo_count,
            "sampled_count": self.sampled_count,
            "importance_score": self.importance_score,
            "folder_source": self.folder_source
        }


def create_cluster(
    session_id: str,
    auto_name: str,
    start_time: datetime,
    end_time: datetime,
    photo_count: int,
    importance_score: float = 0.0,
    folder_source: Optional[str] = None,
    name: Optional[str] = None
) -> Cluster:
    """
    Create a new cluster.
    
    Args:
        session_id: Parent session ID
        auto_name: System-generated name
        start_time: Earliest photo timestamp
        end_time: Latest photo timestamp
        photo_count: Number of photos in cluster
        importance_score: Importance score for sampling
        folder_source: Most common folder
        name: Optional user-provided name
        
    Returns:
        Created Cluster object
    """
    cluster_id = str(uuid.uuid4())
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO clusters (
            id, session_id, name, auto_name, start_time, end_time,
            photo_count, sampled_count, importance_score, folder_source
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        cluster_id,
        session_id,
        name,
        auto_name,
        start_time.isoformat() if start_time else None,
        end_time.isoformat() if end_time else None,
        photo_count,
        0,  # sampled_count starts at 0
        importance_score,
        folder_source
    ))
    
    conn.commit()
    
    return Cluster(
        id=cluster_id,
        session_id=session_id,
        name=name,
        auto_name=auto_name,
        start_time=start_time,
        end_time=end_time,
        photo_count=photo_count,
        sampled_count=0,
        importance_score=importance_score,
        folder_source=folder_source
    )


def get_cluster(cluster_id: str) -> Optional[Cluster]:
    """
    Get a cluster by ID.
    
    Args:
        cluster_id: Cluster ID
        
    Returns:
        Cluster object or None if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, session_id, name, auto_name, start_time, end_time,
               photo_count, sampled_count, importance_score, folder_source
        FROM clusters
        WHERE id = ?
    """, (cluster_id,))
    
    row = cursor.fetchone()
    
    if row is None:
        return None
    
    return Cluster(
        id=row['id'],
        session_id=row['session_id'],
        name=row['name'],
        auto_name=row['auto_name'],
        start_time=datetime.fromisoformat(row['start_time']) if row['start_time'] else None,
        end_time=datetime.fromisoformat(row['end_time']) if row['end_time'] else None,
        photo_count=row['photo_count'],
        sampled_count=row['sampled_count'],
        importance_score=row['importance_score'],
        folder_source=row['folder_source']
    )


def get_clusters_by_session(session_id: str) -> List[Cluster]:
    """
    Get all clusters for a session.
    
    Args:
        session_id: Session ID
        
    Returns:
        List of Cluster objects ordered by start_time
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, session_id, name, auto_name, start_time, end_time,
               photo_count, sampled_count, importance_score, folder_source
        FROM clusters
        WHERE session_id = ?
        ORDER BY start_time ASC
    """, (session_id,))
    
    clusters = []
    for row in cursor.fetchall():
        clusters.append(Cluster(
            id=row['id'],
            session_id=row['session_id'],
            name=row['name'],
            auto_name=row['auto_name'],
            start_time=datetime.fromisoformat(row['start_time']) if row['start_time'] else None,
            end_time=datetime.fromisoformat(row['end_time']) if row['end_time'] else None,
            photo_count=row['photo_count'],
            sampled_count=row['sampled_count'],
            importance_score=row['importance_score'],
            folder_source=row['folder_source']
        ))
    
    return clusters


def update_cluster(
    cluster_id: str,
    name: Optional[str] = None,
    photo_count: Optional[int] = None,
    sampled_count: Optional[int] = None,
    importance_score: Optional[float] = None
) -> bool:
    """
    Update cluster fields.
    
    Args:
        cluster_id: Cluster ID
        name: Optional new name
        photo_count: Optional new photo count
        sampled_count: Optional new sampled count
        importance_score: Optional new importance score
        
    Returns:
        True if updated, False if cluster not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Build dynamic update query
    updates = []
    params = []
    
    if name is not None:
        updates.append("name = ?")
        params.append(name)
    
    if photo_count is not None:
        updates.append("photo_count = ?")
        params.append(photo_count)
    
    if sampled_count is not None:
        updates.append("sampled_count = ?")
        params.append(sampled_count)
    
    if importance_score is not None:
        updates.append("importance_score = ?")
        params.append(importance_score)
    
    if not updates:
        return False
    
    params.append(cluster_id)
    
    query = f"UPDATE clusters SET {', '.join(updates)} WHERE id = ?"
    
    cursor.execute(query, params)
    conn.commit()
    
    return cursor.rowcount > 0


def delete_cluster(cluster_id: str) -> bool:
    """
    Delete a cluster.
    
    Args:
        cluster_id: Cluster ID
        
    Returns:
        True if deleted, False if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM clusters WHERE id = ?", (cluster_id,))
    conn.commit()
    
    return cursor.rowcount > 0


def delete_clusters_by_session(session_id: str) -> int:
    """
    Delete all clusters for a session.
    
    Args:
        session_id: Session ID
        
    Returns:
        Number of clusters deleted
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # First, clear cluster_id from all photos in this session
    cursor.execute("""
        UPDATE photos 
        SET cluster_id = NULL 
        WHERE session_id = ?
    """, (session_id,))
    
    # Now delete the clusters
    cursor.execute("DELETE FROM clusters WHERE session_id = ?", (session_id,))
    conn.commit()
    
    return cursor.rowcount
