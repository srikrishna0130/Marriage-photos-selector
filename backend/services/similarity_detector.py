"""
Similarity Detector Service
Find duplicate or very similar photos using perceptual hashing.
"""

import uuid
import logging
from typing import List, Dict, Optional, Set
from collections import defaultdict
from pathlib import Path

import imagehash
from PIL import Image

logger = logging.getLogger(__name__)

# Hamming distance threshold for similarity
# 0 = identical, 64 = completely different
DEFAULT_SIMILARITY_THRESHOLD = 10


def compute_perceptual_hash(image_path: str) -> str:
    """
    Compute perceptual hash (average hash) for an image.
    
    Uses average hash (aHash) which:
    - Resizes image to 8x8 = 64 pixels
    - Converts to grayscale
    - Computes average pixel value
    - Creates binary hash based on above/below average
    
    Args:
        image_path: Path to image file
    
    Returns:
        Hex string representation of hash (16 characters)
    
    Raises:
        IOError: If file doesn't exist
        ValueError: If image cannot be processed
    
    Example:
        >>> hash_str = compute_perceptual_hash('photo.jpg')
        >>> print(hash_str)
        'a3b4c5d6e7f8a9b0'
    """
    if not Path(image_path).exists():
        raise IOError(f"Image file not found: {image_path}")
    
    try:
        img = Image.open(image_path)
        # Use average hash - simple and fast
        ahash = imagehash.average_hash(img)
        return str(ahash)
    except Exception as e:
        logger.error(f"Failed to compute hash for {image_path}: {e}")
        raise ValueError(f"Could not compute hash: {e}")


def get_hash_distance(hash1: str, hash2: str) -> int:
    """
    Calculate Hamming distance between two hash strings.
    
    Hamming distance counts the number of differing bits.
    Lower distance = more similar images.
    
    Args:
        hash1, hash2: Hex hash strings from compute_perceptual_hash
    
    Returns:
        Hamming distance (0-64, lower = more similar)
    
    Example:
        >>> d = get_hash_distance('a3b4c5d6e7f8a9b0', 'a3b4c5d6e7f8a9b1')
        >>> print(d)
        1
    """
    try:
        h1 = imagehash.hex_to_hash(hash1)
        h2 = imagehash.hex_to_hash(hash2)
        return h1 - h2
    except Exception as e:
        logger.error(f"Failed to calculate hash distance: {e}")
        raise ValueError(f"Invalid hash format: {e}")


def find_similar_photos(
    photos: List[Dict],
    threshold: int = DEFAULT_SIMILARITY_THRESHOLD
) -> List[Dict]:
    """
    Find groups of similar photos using perceptual hashing.
    
    Uses Union-Find algorithm to group photos transitively.
    If photo A is similar to B, and B is similar to C,
    then A, B, and C are all in the same group.
    
    Args:
        photos: List of photo dicts with 'id', 'file_path', and optional
                'perceptual_hash' keys. If perceptual_hash is missing,
                it will be computed.
        threshold: Hamming distance threshold (0-64)
                   Lower = stricter matching
                   10 = good for burst shots and near-duplicates
    
    Returns:
        List of similarity groups, each containing:
        - group_id: Unique identifier (UUID)
        - photo_ids: List of similar photo IDs
        - photo_count: Number of photos in group
    
    Threshold guide:
        - 0-5: Nearly identical (exact duplicates)
        - 5-10: Very similar (burst shots, minor changes)
        - 10-15: Somewhat similar (same scene, different angle)
        - 15+: Different photos
    
    Example:
        >>> groups = find_similar_photos(photos, threshold=10)
        >>> for g in groups:
        ...     print(f"Group {g['group_id']}: {g['photo_count']} photos")
    """
    if len(photos) < 2:
        return []
    
    logger.info(f"Finding similar photos among {len(photos)} photos with threshold={threshold}")
    
    # Compute or retrieve hashes for all photos
    hashes: Dict[str, imagehash.ImageHash] = {}
    
    for photo in photos:
        photo_id = photo['id']
        
        try:
            # Use existing hash if available
            if 'perceptual_hash' in photo and photo['perceptual_hash']:
                hashes[photo_id] = imagehash.hex_to_hash(photo['perceptual_hash'])
            else:
                # Compute hash
                img = Image.open(photo['file_path'])
                hashes[photo_id] = imagehash.average_hash(img)
        except Exception as e:
            logger.warning(f"Could not hash photo {photo_id}: {e}")
            continue
    
    if len(hashes) < 2:
        logger.info("Not enough photos with valid hashes for comparison")
        return []
    
    # Union-Find data structure
    parent: Dict[str, str] = {pid: pid for pid in hashes.keys()}
    
    def find(x: str) -> str:
        """Find root parent with path compression."""
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]
    
    def union(x: str, y: str) -> None:
        """Union two sets."""
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py
    
    # Compare all pairs and union similar photos
    photo_ids = list(hashes.keys())
    comparisons = 0
    similar_pairs = 0
    
    for i in range(len(photo_ids)):
        for j in range(i + 1, len(photo_ids)):
            pid1, pid2 = photo_ids[i], photo_ids[j]
            
            # Calculate Hamming distance between hashes
            distance = hashes[pid1] - hashes[pid2]
            comparisons += 1
            
            if distance <= threshold:
                union(pid1, pid2)
                similar_pairs += 1
    
    logger.info(f"Compared {comparisons} pairs, found {similar_pairs} similar pairs")
    
    # Group photos by their root parent
    groups_dict: Dict[str, List[str]] = defaultdict(list)
    for pid in photo_ids:
        root = find(pid)
        groups_dict[root].append(pid)
    
    # Create result (only groups with 2+ photos)
    result = []
    for root, members in groups_dict.items():
        if len(members) >= 2:
            result.append({
                'group_id': str(uuid.uuid4()),
                'photo_ids': members,
                'photo_count': len(members)
            })
    
    logger.info(f"Found {len(result)} similarity groups")
    
    return result


def group_similar_photos(
    photos: List[Dict],
    threshold: int = DEFAULT_SIMILARITY_THRESHOLD
) -> Dict[str, List[str]]:
    """
    Group similar photos and assign group IDs.
    
    Returns a mapping from photo_id to group_id for easy lookup.
    Photos not in any group are not included in the result.
    
    Args:
        photos: List of photo dicts with 'id', 'file_path', and optional
                'perceptual_hash', 'timestamp', 'quality_score' keys
        threshold: Hamming distance threshold
    
    Returns:
        Dictionary mapping photo_id to similar_group_id
    
    Example:
        >>> photo_to_group = group_similar_photos(photos)
        >>> group_id = photo_to_group.get('photo123')
    """
    groups = find_similar_photos(photos, threshold=threshold)
    
    # Create mapping from photo_id to group_id
    photo_to_group: Dict[str, str] = {}
    
    for group in groups:
        group_id = group['group_id']
        for photo_id in group['photo_ids']:
            photo_to_group[photo_id] = group_id
    
    return photo_to_group


def select_best_in_group(
    photos: List[Dict],
    photo_ids: List[str]
) -> Optional[str]:
    """
    Select the best photo in a similarity group.
    
    Selection criteria (in order):
    1. Highest quality_score
    2. Not blurry
    3. Most faces
    4. Earliest timestamp (first in burst)
    
    Args:
        photos: List of all photo dicts with 'id' and optional
                'quality_score', 'is_blurry', 'face_count', 'timestamp'
        photo_ids: List of photo IDs in the group
    
    Returns:
        ID of best photo, or None if no valid photos
    
    Example:
        >>> best_id = select_best_in_group(photos, ['photo1', 'photo2', 'photo3'])
    """
    if not photo_ids:
        return None
    
    # Create lookup for photo details
    photo_dict = {p['id']: p for p in photos}
    
    # Filter to only photos in this group
    group_photos = [photo_dict[pid] for pid in photo_ids if pid in photo_dict]
    
    if not group_photos:
        return None
    
    # Sort by quality criteria
    def sort_key(photo):
        quality_score = photo.get('quality_score', 0) or 0
        is_blurry = photo.get('is_blurry', False)
        face_count = photo.get('face_count', 0) or 0
        timestamp = photo.get('timestamp', '')
        
        # Return tuple for sorting
        # When reverse=True (sort descending):
        # - Higher quality_score = better (comes first)
        # - not is_blurry = True for clear photos (comes first) 
        # - Higher face_count = better (comes first)
        # - Earlier timestamp = better, but need to negate for reverse sort
        # Use negative timestamp so earlier (alphabetically smaller) comes first when reversed
        return (
            quality_score,           # Higher first
            not is_blurry,          # True (not blurry) first
            face_count,             # Higher first
            timestamp if timestamp else 'zzz'  # Earlier timestamp = smaller string = we want first
        )
    
    # Sort by multiple criteria
    # For timestamp, we want earlier first, so do a two-stage sort
    # First sort by timestamp (ascending), then by quality (descending) with stable sort
    group_photos.sort(key=lambda p: p.get('timestamp', 'zzz'))  # Earlier first
    group_photos.sort(
        key=lambda p: (
            p.get('quality_score', 0) or 0,
            not p.get('is_blurry', False),
            p.get('face_count', 0) or 0
        ),
        reverse=True  # Best quality first
    )
    
    best_photo = group_photos[0]
    logger.debug(f"Selected best photo {best_photo['id']} from group of {len(group_photos)}")
    
    return best_photo['id']


def get_similar_groups_with_best(
    photos: List[Dict],
    threshold: int = DEFAULT_SIMILARITY_THRESHOLD
) -> List[Dict]:
    """
    Find similarity groups and identify the best photo in each group.
    
    Args:
        photos: List of photo dicts with 'id', 'file_path', and optional
                'perceptual_hash', 'quality_score', 'is_blurry',
                'face_count', 'timestamp' keys
        threshold: Hamming distance threshold
    
    Returns:
        List of groups with best_photo_id included:
        [
            {
                'group_id': str,
                'photo_ids': [str, ...],
                'photo_count': int,
                'best_photo_id': str
            },
            ...
        ]
    """
    groups = find_similar_photos(photos, threshold=threshold)
    
    # Add best_photo_id to each group
    for group in groups:
        best_id = select_best_in_group(photos, group['photo_ids'])
        group['best_photo_id'] = best_id
    
    return groups


def get_similarity_statistics(groups: List[Dict]) -> Dict:
    """
    Calculate statistics about similarity groups.
    
    Args:
        groups: List of similarity groups from find_similar_photos
    
    Returns:
        Dictionary with statistics:
        {
            'total_groups': int,
            'total_similar_photos': int,
            'largest_group_size': int,
            'average_group_size': float
        }
    """
    if not groups:
        return {
            'total_groups': 0,
            'total_similar_photos': 0,
            'largest_group_size': 0,
            'average_group_size': 0.0
        }
    
    total_photos = sum(g['photo_count'] for g in groups)
    largest = max(g['photo_count'] for g in groups)
    average = total_photos / len(groups)
    
    return {
        'total_groups': len(groups),
        'total_similar_photos': total_photos,
        'largest_group_size': largest,
        'average_group_size': round(average, 2)
    }
