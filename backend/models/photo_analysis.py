"""
Photo Analysis Model
CRUD operations for photo quality analysis data.
"""

import uuid
from dataclasses import dataclass
from typing import Optional, List
from models.database import get_db


@dataclass
class PhotoAnalysis:
    """
    Quality analysis results for a photo.
    
    Attributes:
        id: Unique identifier
        photo_id: Reference to photo
        blur_score: Laplacian variance (higher = sharper)
        is_blurry: True if below threshold
        face_count: Number of faces detected
        has_faces: True if face_count > 0 (derived property)
        quality_score: Composite score 0-100
        perceptual_hash: pHash for similarity detection
        similar_group_id: Groups similar photos
    """
    id: str
    photo_id: str
    blur_score: Optional[float] = None
    is_blurry: bool = False
    face_count: int = 0
    quality_score: Optional[float] = None
    perceptual_hash: Optional[str] = None
    similar_group_id: Optional[str] = None
    
    @property
    def has_faces(self) -> bool:
        """Returns True if photo has any faces detected."""
        return self.face_count > 0
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'photo_id': self.photo_id,
            'blur_score': self.blur_score,
            'is_blurry': self.is_blurry,
            'face_count': self.face_count,
            'has_faces': self.has_faces,
            'quality_score': self.quality_score,
            'perceptual_hash': self.perceptual_hash,
            'similar_group_id': self.similar_group_id
        }


def create_photo_analysis(
    photo_id: str,
    blur_score: Optional[float] = None,
    is_blurry: bool = False,
    face_count: int = 0,
    quality_score: Optional[float] = None,
    perceptual_hash: Optional[str] = None,
    similar_group_id: Optional[str] = None
) -> PhotoAnalysis:
    """
    Create a new photo analysis record.
    
    Args:
        photo_id: ID of photo being analyzed
        blur_score: Laplacian variance blur score
        is_blurry: Whether photo is blurry
        face_count: Number of faces detected
        quality_score: Composite quality score
        perceptual_hash: Perceptual hash for similarity
        similar_group_id: Group ID for similar photos
    
    Returns:
        Created PhotoAnalysis object
    """
    analysis_id = str(uuid.uuid4())
    
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO photo_analysis (
            id, photo_id, blur_score, is_blurry, face_count,
            quality_score, perceptual_hash, similar_group_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        analysis_id, photo_id, blur_score, is_blurry, face_count,
        quality_score, perceptual_hash, similar_group_id
    ))
    
    conn.commit()
    
    return PhotoAnalysis(
        id=analysis_id,
        photo_id=photo_id,
        blur_score=blur_score,
        is_blurry=is_blurry,
        face_count=face_count,
        quality_score=quality_score,
        perceptual_hash=perceptual_hash,
        similar_group_id=similar_group_id
    )


def get_photo_analysis(photo_id: str) -> Optional[PhotoAnalysis]:
    """
    Get analysis for a specific photo.
    
    Args:
        photo_id: Photo ID
    
    Returns:
        PhotoAnalysis object or None if not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, photo_id, blur_score, is_blurry, face_count,
               quality_score, perceptual_hash, similar_group_id
        FROM photo_analysis
        WHERE photo_id = ?
    """, (photo_id,))
    
    row = cursor.fetchone()
    
    if row is None:
        return None
    
    return PhotoAnalysis(
        id=row['id'],
        photo_id=row['photo_id'],
        blur_score=row['blur_score'],
        is_blurry=bool(row['is_blurry']),
        face_count=row['face_count'],
        quality_score=row['quality_score'],
        perceptual_hash=row['perceptual_hash'],
        similar_group_id=row['similar_group_id']
    )


def update_photo_analysis(
    photo_id: str,
    blur_score: Optional[float] = None,
    is_blurry: Optional[bool] = None,
    face_count: Optional[int] = None,
    quality_score: Optional[float] = None,
    perceptual_hash: Optional[str] = None,
    similar_group_id: Optional[str] = None
) -> bool:
    """
    Update photo analysis record.
    
    Args:
        photo_id: Photo ID
        blur_score: New blur score (optional)
        is_blurry: New blurry flag (optional)
        face_count: New face count (optional)
        quality_score: New quality score (optional)
        perceptual_hash: New perceptual hash (optional)
        similar_group_id: New similar group ID (optional)
    
    Returns:
        True if updated successfully, False if photo analysis not found
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Build UPDATE query dynamically based on provided fields
    updates = []
    params = []
    
    if blur_score is not None:
        updates.append("blur_score = ?")
        params.append(blur_score)
    
    if is_blurry is not None:
        updates.append("is_blurry = ?")
        params.append(is_blurry)
    
    if face_count is not None:
        updates.append("face_count = ?")
        params.append(face_count)
    
    if quality_score is not None:
        updates.append("quality_score = ?")
        params.append(quality_score)
    
    if perceptual_hash is not None:
        updates.append("perceptual_hash = ?")
        params.append(perceptual_hash)
    
    if similar_group_id is not None:
        updates.append("similar_group_id = ?")
        params.append(similar_group_id)
    
    if not updates:
        return False
    
    params.append(photo_id)
    
    cursor.execute(f"""
        UPDATE photo_analysis
        SET {', '.join(updates)}
        WHERE photo_id = ?
    """, params)
    
    conn.commit()
    
    return cursor.rowcount > 0


def upsert_photo_analysis(
    photo_id: str,
    blur_score: Optional[float] = None,
    is_blurry: bool = False,
    face_count: int = 0,
    quality_score: Optional[float] = None,
    perceptual_hash: Optional[str] = None,
    similar_group_id: Optional[str] = None
) -> PhotoAnalysis:
    """
    Create or update photo analysis record.
    
    Args:
        photo_id: Photo ID
        blur_score: Blur score
        is_blurry: Whether blurry
        face_count: Face count
        quality_score: Quality score
        perceptual_hash: Perceptual hash
        similar_group_id: Similar group ID
    
    Returns:
        PhotoAnalysis object
    """
    conn = get_db()
    cursor = conn.cursor()
    
    analysis_id = str(uuid.uuid4())
    
    cursor.execute("""
        INSERT INTO photo_analysis (
            id, photo_id, blur_score, is_blurry, face_count,
            quality_score, perceptual_hash, similar_group_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(photo_id) DO UPDATE SET
            blur_score = excluded.blur_score,
            is_blurry = excluded.is_blurry,
            face_count = excluded.face_count,
            quality_score = excluded.quality_score,
            perceptual_hash = excluded.perceptual_hash,
            similar_group_id = excluded.similar_group_id
    """, (
        analysis_id, photo_id, blur_score, is_blurry, face_count,
        quality_score, perceptual_hash, similar_group_id
    ))
    
    conn.commit()
    
    return get_photo_analysis(photo_id)


def get_analyses_by_session(session_id: str) -> List[PhotoAnalysis]:
    """
    Get all photo analyses for a session.
    
    Args:
        session_id: Session ID
    
    Returns:
        List of PhotoAnalysis objects
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT pa.id, pa.photo_id, pa.blur_score, pa.is_blurry, pa.face_count,
               pa.quality_score, pa.perceptual_hash, pa.similar_group_id
        FROM photo_analysis pa
        JOIN photos p ON pa.photo_id = p.id
        WHERE p.session_id = ?
    """, (session_id,))
    
    analyses = []
    for row in cursor.fetchall():
        analyses.append(PhotoAnalysis(
            id=row['id'],
            photo_id=row['photo_id'],
            blur_score=row['blur_score'],
            is_blurry=bool(row['is_blurry']),
            face_count=row['face_count'],
            quality_score=row['quality_score'],
            perceptual_hash=row['perceptual_hash'],
            similar_group_id=row['similar_group_id']
        ))
    
    return analyses


def delete_photo_analysis(photo_id: str) -> bool:
    """
    Delete photo analysis record.
    
    Args:
        photo_id: Photo ID
    
    Returns:
        True if deleted successfully
    """
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM photo_analysis WHERE photo_id = ?", (photo_id,))
    conn.commit()
    
    return cursor.rowcount > 0
