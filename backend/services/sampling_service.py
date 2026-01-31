"""
Sampling service - Intelligent photo sampling

Selects a representative subset of photos for review, ensuring:
- Coverage across all time clusters
- Priority to high-quality photos
- Handling of similar photo groups
"""

from typing import List, Dict, Tuple, Optional
import math
import logging

from models.database import get_db
from models.cluster import get_clusters_by_session
from models.photo import get_photos_by_session
from models.photo_analysis import get_photo_analysis

logger = logging.getLogger(__name__)

# Default configuration
DEFAULT_TARGET_COUNT = 500
DEFAULT_MIN_PER_CLUSTER = 5


def calculate_cluster_importance(
    cluster_id: str,
    photos: List[dict],
    total_photos: int,
    total_duration_minutes: float
) -> dict:
    """
    Calculate importance score for a cluster.
    
    Importance = 0.7 * (size_ratio) + 0.3 * (duration_ratio)
    
    Args:
        cluster_id: Cluster UUID
        photos: List of photo dicts with analysis data
        total_photos: Total number of photos across all clusters
        total_duration_minutes: Total duration across all clusters
        
    Returns:
        Dict with importance metrics
    """
    if not photos or total_photos == 0:
        return {
            'cluster_id': cluster_id,
            'importance_score': 0.0,
            'size_ratio': 0.0,
            'duration_ratio': 0.0,
            'photo_count': 0
        }
    
    # Size factor: proportion of total photos
    size_ratio = len(photos) / total_photos
    
    # Duration factor: estimate from photo count (proportional)
    # If we don't have actual duration, use size as proxy
    duration_ratio = size_ratio
    
    # Weighted importance score
    importance_score = 0.7 * size_ratio + 0.3 * duration_ratio
    
    return {
        'cluster_id': cluster_id,
        'importance_score': importance_score,
        'size_ratio': size_ratio,
        'duration_ratio': duration_ratio,
        'photo_count': len(photos)
    }


def allocate_sample_counts(
    cluster_importance: Dict[str, dict],
    target_count: int,
    min_per_cluster: int = DEFAULT_MIN_PER_CLUSTER
) -> Dict[str, int]:
    """
    Allocate sample counts to clusters proportionally.
    
    Args:
        cluster_importance: Dict mapping cluster_id to importance metrics
        target_count: Target total number of samples
        min_per_cluster: Minimum samples per cluster
        
    Returns:
        Dict mapping cluster_id to allocated sample count
    """
    if not cluster_importance:
        return {}
    
    # Calculate total importance
    total_importance = sum(
        info['importance_score'] 
        for info in cluster_importance.values()
    )
    
    allocation = {}
    total_allocated = 0
    
    # Initial proportional allocation
    for cluster_id, info in cluster_importance.items():
        if total_importance > 0:
            proportion = info['importance_score'] / total_importance
        else:
            proportion = 1.0 / len(cluster_importance)
        
        # Calculate allocation (at least min_per_cluster)
        raw_allocation = target_count * proportion
        allocated = max(min_per_cluster, round(raw_allocation))
        
        # Don't allocate more than cluster size
        cluster_size = info['photo_count']
        allocated = min(allocated, cluster_size)
        
        allocation[cluster_id] = allocated
        total_allocated += allocated
    
    # Adjust to hit target count
    _adjust_allocation(
        allocation,
        cluster_importance,
        target_count,
        total_allocated,
        min_per_cluster
    )
    
    return allocation


def _adjust_allocation(
    allocation: Dict[str, int],
    importance: Dict[str, dict],
    target: int,
    current: int,
    min_per_cluster: int
) -> None:
    """
    Adjust allocation to match target count (in-place).
    
    If over target: reduce from least important clusters
    If under target: add to most important clusters
    """
    diff = current - target
    
    if diff == 0:
        return
    
    # Sort clusters by importance
    sorted_clusters = sorted(
        allocation.keys(),
        key=lambda cid: importance[cid]['importance_score'],
        reverse=(diff < 0)  # Add to most important, remove from least
    )
    
    remaining = abs(diff)
    for cluster_id in sorted_clusters:
        if remaining <= 0:
            break
        
        if diff > 0:
            # Reduce allocation
            can_reduce = allocation[cluster_id] - min_per_cluster
            reduce_by = min(can_reduce, remaining)
            if reduce_by > 0:
                allocation[cluster_id] -= reduce_by
                remaining -= reduce_by
        else:
            # Increase allocation
            cluster_size = importance[cluster_id]['photo_count']
            can_increase = cluster_size - allocation[cluster_id]
            increase_by = min(can_increase, remaining)
            if increase_by > 0:
                allocation[cluster_id] += increase_by
                remaining -= increase_by


def select_samples_from_cluster(
    photos: List[dict],
    n_samples: int
) -> List[str]:
    """
    Select highest quality photos from a cluster.
    
    Handles similar photo groups by selecting only the best from each group.
    
    Args:
        photos: List of photo dicts with quality_score and similar_group_id
        n_samples: Number of photos to select
        
    Returns:
        List of selected photo IDs
    """
    if not photos:
        return []
    
    # Sort by quality score (descending)
    sorted_photos = sorted(
        photos,
        key=lambda p: p.get('quality_score', 0),
        reverse=True
    )
    
    selected = []
    seen_groups = set()
    
    for photo in sorted_photos:
        if len(selected) >= n_samples:
            break
        
        similar_group = photo.get('similar_group_id')
        
        # If has similar group and we've already selected from it, skip
        if similar_group and similar_group in seen_groups:
            continue
        
        selected.append(photo['id'])
        
        if similar_group:
            seen_groups.add(similar_group)
    
    return selected


def smart_sample_session(
    session_id: str,
    target_count: int = DEFAULT_TARGET_COUNT,
    min_per_cluster: int = DEFAULT_MIN_PER_CLUSTER
) -> dict:
    """
    Main orchestrator function for smart sampling.
    
    Args:
        session_id: Session UUID
        target_count: Target number of photos to sample (~500)
        min_per_cluster: Minimum samples per cluster
        
    Returns:
        Dict with sampling results and statistics
    """
    logger.info(f"Starting smart sampling for session {session_id}")
    logger.info(f"Target: {target_count} photos, min {min_per_cluster} per cluster")
    
    # Get all clusters for session
    clusters = get_clusters_by_session(session_id)
    if not clusters:
        logger.warning(f"No clusters found for session {session_id}")
        return {
            'success': False,
            'error': 'No clusters found. Run clustering first.',
            'sampled_count': 0,
            'cluster_count': 0
        }
    
    logger.info(f"Found {len(clusters)} clusters")
    
    # Get all photos grouped by cluster
    photos_by_cluster = {}
    total_photos = 0
    
    for cluster in clusters:
        cluster_id = cluster.id
        photos = get_photos_by_session(session_id, cluster_id=cluster_id)
        
        # Enrich photos with analysis data
        enriched_photos = []
        for photo in photos:
            analysis = get_photo_analysis(photo.id)
            photo_dict = {
                'id': photo.id,
                'quality_score': analysis.quality_score if analysis else 50,
                'similar_group_id': analysis.similar_group_id if analysis else None,
                'face_count': analysis.face_count if analysis else 0,
                'is_blurry': analysis.is_blurry if analysis else False
            }
            enriched_photos.append(photo_dict)
        
        photos_by_cluster[cluster_id] = enriched_photos
        total_photos += len(enriched_photos)
    
    logger.info(f"Total photos: {total_photos}")
    
    # Calculate importance for each cluster
    cluster_importance = {}
    for cluster in clusters:
        cluster_id = cluster.id
        photos = photos_by_cluster.get(cluster_id, [])
        
        importance = calculate_cluster_importance(
            cluster_id,
            photos,
            total_photos,
            total_duration_minutes=0  # Using size as proxy
        )
        cluster_importance[cluster_id] = importance
    
    # Allocate samples proportionally
    allocation = allocate_sample_counts(
        cluster_importance,
        target_count,
        min_per_cluster
    )
    
    logger.info(f"Sample allocation: {allocation}")
    
    # Select best photos from each cluster
    sampled_photo_ids = []
    allocation_details = {}
    
    for cluster_id, n_samples in allocation.items():
        photos = photos_by_cluster.get(cluster_id, [])
        selected = select_samples_from_cluster(photos, n_samples)
        sampled_photo_ids.extend(selected)
        
        allocation_details[cluster_id] = {
            'cluster_id': cluster_id,
            'cluster_size': len(photos),
            'allocated': n_samples,
            'selected': len(selected),
            'importance_score': cluster_importance[cluster_id]['importance_score']
        }
    
    logger.info(f"Selected {len(sampled_photo_ids)} photos for sampling")
    
    # Update is_sampled flag in database
    _update_sampled_flags(session_id, sampled_photo_ids)
    
    # Update cluster sampled_count
    _update_cluster_sampled_counts(session_id, allocation_details)
    
    # Calculate statistics
    stats = {
        'success': True,
        'session_id': session_id,
        'total_photos': total_photos,
        'sampled_count': len(sampled_photo_ids),
        'reduction_percent': round((1 - len(sampled_photo_ids) / total_photos) * 100, 1),
        'cluster_count': len(clusters),
        'avg_per_cluster': round(len(sampled_photo_ids) / len(clusters), 1),
        'min_allocation': min(a['selected'] for a in allocation_details.values()),
        'max_allocation': max(a['selected'] for a in allocation_details.values()),
        'allocation_details': allocation_details
    }
    
    logger.info(f"Sampling complete: {stats['sampled_count']} photos selected "
                f"({stats['reduction_percent']}% reduction)")
    
    return stats


def _update_sampled_flags(session_id: str, photo_ids: List[str]) -> None:
    """
    Update is_sampled flag for selected photos.
    
    Creates photo_selections records if they don't exist.
    """
    if not photo_ids:
        return
    
    conn = get_db()
    cursor = conn.cursor()
    
    # First, reset all sampled flags for this session
    cursor.execute("""
        UPDATE photo_selections
        SET is_sampled = FALSE
        WHERE session_id = ?
    """, (session_id,))
    
    # Then set sampled=TRUE for selected photos
    # Use INSERT OR REPLACE to handle photos without selection records
    for photo_id in photo_ids:
        cursor.execute("""
            INSERT INTO photo_selections (id, session_id, photo_id, is_sampled)
            VALUES (?, ?, ?, TRUE)
            ON CONFLICT(session_id, photo_id) 
            DO UPDATE SET is_sampled = TRUE
        """, (f"{session_id}_{photo_id}", session_id, photo_id))
    
    conn.commit()
    logger.info(f"Updated is_sampled flags for {len(photo_ids)} photos")


def _update_cluster_sampled_counts(
    session_id: str,
    allocation_details: Dict[str, dict]
) -> None:
    """
    Update sampled_count for each cluster.
    """
    conn = get_db()
    cursor = conn.cursor()
    
    for cluster_id, details in allocation_details.items():
        cursor.execute("""
            UPDATE clusters
            SET sampled_count = ?
            WHERE id = ? AND session_id = ?
        """, (details['selected'], cluster_id, session_id))
    
    conn.commit()
    logger.info(f"Updated sampled_count for {len(allocation_details)} clusters")


def get_sampling_statistics(session_id: str) -> dict:
    """
    Get current sampling statistics for a session.
    
    Args:
        session_id: Session UUID
        
    Returns:
        Dict with sampling statistics
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Get total photos
    cursor.execute("""
        SELECT COUNT(*) 
        FROM photos 
        WHERE session_id = ?
    """, (session_id,))
    total_photos = cursor.fetchone()[0]
    
    # Get sampled count
    cursor.execute("""
        SELECT COUNT(*) 
        FROM photo_selections 
        WHERE session_id = ? AND is_sampled = TRUE
    """, (session_id,))
    sampled_count = cursor.fetchone()[0]
    
    # Get cluster count
    cursor.execute("""
        SELECT COUNT(*) 
        FROM clusters 
        WHERE session_id = ?
    """, (session_id,))
    cluster_count = cursor.fetchone()[0]
    
    # Get allocation per cluster
    cursor.execute("""
        SELECT sampled_count 
        FROM clusters 
        WHERE session_id = ?
    """, (session_id,))
    allocations = [row[0] for row in cursor.fetchall()]
    
    return {
        'total_photos': total_photos,
        'sampled_count': sampled_count,
        'reduction_percent': round((1 - sampled_count / total_photos) * 100, 1) if total_photos > 0 else 0,
        'cluster_count': cluster_count,
        'avg_per_cluster': round(sampled_count / cluster_count, 1) if cluster_count > 0 else 0,
        'min_allocation': min(allocations) if allocations else 0,
        'max_allocation': max(allocations) if allocations else 0
    }
