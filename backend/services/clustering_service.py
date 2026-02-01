"""
DBSCAN-based photo clustering service.

This module clusters photos by timestamp using the DBSCAN algorithm.
DBSCAN is chosen because it:
- Automatically determines the number of clusters
- Handles gaps between events naturally
- Identifies outlier photos
- Works well with 1D time-series data
"""

import logging
from datetime import datetime
from typing import List, Dict, Optional
from collections import Counter
import numpy as np
from sklearn.cluster import DBSCAN

from models.database import get_db
from models.cluster import create_cluster, delete_clusters_by_session
from models.photo import get_photos_by_session

logger = logging.getLogger(__name__)

# Configuration constants
DEFAULT_EPSILON_MINUTES = 30  # Max time gap within cluster (30 minutes)
DEFAULT_MIN_SAMPLES = 3       # Min photos to form cluster


class ClusteringStatistics:
    """Statistics from clustering operation."""
    
    def __init__(
        self,
        total_photos: int,
        clustered_photos: int,
        num_clusters: int,
        outliers_merged: int,
        epsilon_minutes: float,
        min_samples: int
    ):
        self.total_photos = total_photos
        self.clustered_photos = clustered_photos
        self.num_clusters = num_clusters
        self.total_clusters = num_clusters  # Alias for consistency
        self.outliers_merged = outliers_merged
        self.epsilon_minutes = epsilon_minutes
        self.min_samples = min_samples
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "total_photos": self.total_photos,
            "clustered_photos": self.clustered_photos,
            "num_clusters": self.num_clusters,
            "outliers_merged": self.outliers_merged,
            "parameters": {
                "epsilon_minutes": self.epsilon_minutes,
                "min_samples": self.min_samples
            }
        }


def cluster_session_photos(
    session_id: str,
    epsilon_minutes: float = DEFAULT_EPSILON_MINUTES,
    min_samples: int = DEFAULT_MIN_SAMPLES,
    replace_existing: bool = True
) -> ClusteringStatistics:
    """
    Cluster all photos in a session using DBSCAN.
    
    Args:
        session_id: Session ID to cluster
        epsilon_minutes: Maximum time gap (in minutes) between photos 
                        in the same cluster. Default 30 minutes.
        min_samples: Minimum photos required to form a cluster. Default 3.
        replace_existing: If True, delete existing clusters first.
        
    Returns:
        ClusteringStatistics with results
        
    Algorithm:
        1. Load all photos with timestamps
        2. Sort photos by timestamp
        3. Convert timestamps to minutes (1D feature)
        4. Run DBSCAN with epsilon = epsilon_minutes
        5. Group photos by cluster label
        6. Handle outliers (label = -1) by merging to nearest
        7. Calculate cluster metadata and importance
        8. Store clusters in database
        9. Update photo cluster_id fields
    """
    logger.info(f"Starting clustering for session {session_id} "
                f"(eps={epsilon_minutes}m, min_samples={min_samples})")
    
    # Delete existing clusters if requested
    if replace_existing:
        deleted = delete_clusters_by_session(session_id)
        logger.info(f"Deleted {deleted} existing clusters")
    
    # Load photos with timestamps
    photos = get_photos_by_session(session_id)
    
    if not photos:
        logger.warning(f"No photos found for session {session_id}")
        return ClusteringStatistics(0, 0, 0, 0, epsilon_minutes, min_samples)
    
    # Filter photos with valid timestamps
    valid_photos = [p for p in photos if p.timestamp is not None]
    
    if len(valid_photos) < min_samples:
        logger.info(f"Only {len(valid_photos)} photos with timestamps, creating single cluster")
        cluster = _create_single_cluster(session_id, valid_photos)
        _assign_photos_to_cluster(session_id, [p.id for p in valid_photos], cluster.id)
        return ClusteringStatistics(
            len(photos), len(valid_photos), 1, 0, epsilon_minutes, min_samples
        )
    
    # Sort by timestamp
    valid_photos.sort(key=lambda p: p.timestamp)
    
    # Convert timestamps to minutes since start (1D feature for DBSCAN)
    base_time = valid_photos[0].timestamp
    timestamps_minutes = np.array([
        (p.timestamp - base_time).total_seconds() / 60
        for p in valid_photos
    ]).reshape(-1, 1)
    
    # Run DBSCAN clustering
    logger.info(f"Running DBSCAN on {len(valid_photos)} photos")
    clustering = DBSCAN(eps=epsilon_minutes, min_samples=min_samples)
    labels = clustering.fit_predict(timestamps_minutes)
    
    # Group photos by cluster label
    clusters_dict: Dict[int, List] = {}
    outliers: List = []
    
    for photo, label in zip(valid_photos, labels):
        if label == -1:
            outliers.append(photo)
        else:
            clusters_dict.setdefault(label, []).append(photo)
    
    logger.info(f"DBSCAN found {len(clusters_dict)} clusters, {len(outliers)} outliers")
    
    # Handle outliers: merge into nearest cluster
    outliers_merged = 0
    if outliers and clusters_dict:
        outliers_merged = _merge_outliers_to_nearest(outliers, clusters_dict)
        logger.info(f"Merged {outliers_merged} outliers into nearest clusters")
    
    # Create cluster records with metadata
    cluster_ids = []
    for label in sorted(clusters_dict.keys()):
        cluster_photos = clusters_dict[label]
        cluster = _create_cluster_from_photos(session_id, cluster_photos)
        cluster_ids.append((cluster.id, [p.id for p in cluster_photos]))
    
    logger.info(f"Created {len(cluster_ids)} clusters in database")
    
    # Update photos with cluster_id
    for cluster_id, photo_ids in cluster_ids:
        _assign_photos_to_cluster(session_id, photo_ids, cluster_id)
    
    stats = ClusteringStatistics(
        total_photos=len(photos),
        clustered_photos=len(valid_photos),
        num_clusters=len(cluster_ids),
        outliers_merged=outliers_merged,
        epsilon_minutes=epsilon_minutes,
        min_samples=min_samples
    )
    
    logger.info(f"Clustering complete: {stats.num_clusters} clusters, "
                f"{stats.clustered_photos} photos clustered")
    
    return stats


def _merge_outliers_to_nearest(
    outliers: List,
    clusters_dict: Dict[int, List]
) -> int:
    """
    Merge outlier photos into their nearest cluster.
    
    Outliers are photos that DBSCAN couldn't fit into any cluster
    (typically isolated photos between events). We merge them into
    the temporally nearest cluster to avoid losing any photos.
    
    Args:
        outliers: Photos labeled as -1 by DBSCAN
        clusters_dict: Dict mapping cluster labels to photo lists
        
    Returns:
        Number of outliers merged
        
    Mutates:
        clusters_dict is modified in-place to include outliers
    """
    if not outliers or not clusters_dict:
        return 0
    
    merged_count = 0
    
    for outlier in outliers:
        # Find nearest cluster by timestamp
        outlier_time = outlier.timestamp
        min_distance = float('inf')
        nearest_label = None
        
        for label, cluster_photos in clusters_dict.items():
            # Calculate distance to cluster (min distance to any photo in cluster)
            for photo in cluster_photos:
                distance = abs((photo.timestamp - outlier_time).total_seconds())
                if distance < min_distance:
                    min_distance = distance
                    nearest_label = label
        
        if nearest_label is not None:
            clusters_dict[nearest_label].append(outlier)
            merged_count += 1
    
    return merged_count


def _create_cluster_from_photos(session_id: str, photos: List) -> object:
    """
    Create cluster record with calculated metadata.
    
    Args:
        session_id: Session ID
        photos: List of Photo objects in this cluster
        
    Returns:
        Created Cluster object
    """
    # Sort photos by timestamp
    photos.sort(key=lambda p: p.timestamp)
    
    # Calculate time range
    start_time = photos[0].timestamp
    end_time = photos[-1].timestamp
    duration_minutes = (end_time - start_time).total_seconds() / 60
    
    # Find most common folder (for naming)
    folders = [p.folder for p in photos if p.folder]
    folder_source = Counter(folders).most_common(1)[0][0] if folders else None
    
    # Generate auto name based on time of day and folder
    auto_name = _generate_cluster_name(folder_source, start_time)
    
    # Calculate importance score
    # Based on: cluster size (70%) and duration (30%)
    # Larger clusters and longer durations are more important
    size_score = min(len(photos) / 100, 1.0)  # Normalize to 0-1
    duration_score = min(duration_minutes / 120, 1.0)  # 120 min = max
    importance_score = (size_score * 0.7 + duration_score * 0.3) * 100
    
    # Create cluster record
    cluster = create_cluster(
        session_id=session_id,
        auto_name=auto_name,
        start_time=start_time,
        end_time=end_time,
        photo_count=len(photos),
        importance_score=round(importance_score, 2),
        folder_source=folder_source
    )
    
    return cluster


def _generate_cluster_name(folder: Optional[str], start_time: datetime) -> str:
    """
    Generate human-readable cluster name based on time of day.
    
    Format varies by time:
    - 06:00-11:59: "Morning - [Folder] (HH:MM AM)"
    - 12:00-16:59: "Afternoon - [Folder] (HH:MM PM)"
    - 17:00-20:59: "Evening - [Folder] (HH:MM PM)"
    - 21:00-05:59: "Night - [Folder] (HH:MM)"
    
    Args:
        folder: Source folder name (e.g., "bride haldi")
        start_time: Cluster start timestamp
        
    Returns:
        Formatted cluster name
    """
    hour = start_time.hour
    
    # Determine time of day
    if 6 <= hour < 12:
        time_of_day = "Morning"
    elif 12 <= hour < 17:
        time_of_day = "Afternoon"
    elif 17 <= hour < 21:
        time_of_day = "Evening"
    else:
        time_of_day = "Night"
    
    # Format folder name
    if folder:
        folder_name = folder.replace('_', ' ').replace('-', ' ').title()
    else:
        folder_name = "Photos"
    
    # Format time
    time_str = start_time.strftime('%I:%M %p').lstrip('0')
    
    return f"{time_of_day} - {folder_name} ({time_str})"


def _create_single_cluster(session_id: str, photos: List) -> object:
    """
    Create a single cluster containing all photos (fallback).
    
    Used when there aren't enough photos to run DBSCAN.
    """
    if not photos:
        raise ValueError("Cannot create cluster with no photos")
    
    # Sort by timestamp
    photos.sort(key=lambda p: p.timestamp)
    
    start_time = photos[0].timestamp
    end_time = photos[-1].timestamp
    
    # Find most common folder
    folders = [p.folder for p in photos if p.folder]
    folder_source = Counter(folders).most_common(1)[0][0] if folders else None
    
    # Create cluster
    cluster = create_cluster(
        session_id=session_id,
        auto_name="All Photos",
        start_time=start_time,
        end_time=end_time,
        photo_count=len(photos),
        importance_score=100.0,
        folder_source=folder_source
    )
    
    return cluster


def _assign_photos_to_cluster(session_id: str, photo_ids: List[str], cluster_id: str):
    """
    Update photo records with cluster_id.
    
    Args:
        session_id: Session ID
        photo_ids: List of photo IDs to update
        cluster_id: Cluster ID to assign
    """
    if not photo_ids:
        return
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Use batch update for efficiency
    placeholders = ','.join(['?'] * len(photo_ids))
    query = f"""
        UPDATE photos
        SET cluster_id = ?
        WHERE id IN ({placeholders}) AND session_id = ?
    """
    
    params = [cluster_id] + photo_ids + [session_id]
    cursor.execute(query, params)
    conn.commit()
