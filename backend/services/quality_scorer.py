"""
Quality Scorer Service
Composite photo quality scoring combining blur, faces, and uniqueness.
"""

from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)

# Weight distribution for composite score
WEIGHT_BLUR = 0.4      # 40% - sharpness is important
WEIGHT_FACES = 0.3     # 30% - photos with people are prioritized
WEIGHT_UNIQUE = 0.3    # 30% - unique photos over duplicates


def calculate_quality_score(
    blur_score: float,
    face_count: int,
    is_similar: bool = False,
    is_best_in_group: bool = True,
    blur_max: float = 500.0,
    faces_max: int = 5
) -> float:
    """
    Calculate composite quality score (0-100).
    
    Combines blur quality, face presence, and uniqueness into a single
    score for ranking and sampling prioritization.
    
    Args:
        blur_score: Laplacian variance (higher = sharper). Typical range: 0-500+
        face_count: Number of faces detected (0-10+)
        is_similar: True if photo is in a similarity group
        is_best_in_group: True if this is the best photo in its similarity group
        blur_max: Maximum blur score for normalization (default 500)
        faces_max: Maximum face count for normalization (default 5)
    
    Returns:
        Quality score from 0 to 100
    
    Formula:
        score = (blur_component * 0.4) + 
                (face_component * 0.3) + 
                (uniqueness_component * 0.3)
    
    Components (each 0-100):
        - Blur: min(100, blur_score / blur_max * 100)
        - Faces: min(100, face_count / faces_max * 100)
        - Uniqueness: 100 if unique, 50 if in group but best, 20 if in group but not best
    
    Example:
        >>> score = calculate_quality_score(
        ...     blur_score=350.0,  # Sharp
        ...     face_count=3,       # Has faces
        ...     is_similar=False    # Unique
        ... )
        >>> print(f"Quality: {score:.1f}")
        Quality: 86.0
    """
    # Validate inputs
    if blur_score < 0:
        logger.warning(f"Invalid blur_score: {blur_score}, using 0")
        blur_score = 0
    
    if face_count < 0:
        logger.warning(f"Invalid face_count: {face_count}, using 0")
        face_count = 0
    
    # Normalize blur score (0-100)
    # Higher blur_score = sharper = better
    # Cap at blur_max to normalize across typical range
    blur_component = min(100.0, (blur_score / blur_max) * 100.0)
    
    # Normalize face count (0-100)
    # More faces = better, up to faces_max
    # Each face adds value (e.g., 1 face = 20, 2 faces = 40, etc.)
    if face_count > 0:
        face_component = min(100.0, (face_count / faces_max) * 100.0)
    else:
        face_component = 0.0
    
    # Uniqueness component
    # Unique photos get full score
    # Similar photos get reduced score based on whether they're the best
    if not is_similar:
        uniqueness_component = 100.0
    elif is_best_in_group:
        uniqueness_component = 50.0
    else:
        uniqueness_component = 20.0
    
    # Weighted combination
    score = (
        blur_component * WEIGHT_BLUR +
        face_component * WEIGHT_FACES +
        uniqueness_component * WEIGHT_UNIQUE
    )
    
    return round(score, 2)


def calculate_quality_score_simple(
    blur_score: Optional[float] = None,
    face_count: Optional[int] = None,
    similar_group_id: Optional[str] = None,
    is_best_in_group: bool = False
) -> float:
    """
    Calculate quality score with graceful handling of missing data.
    
    This is a convenience wrapper around calculate_quality_score that:
    - Uses default values for missing data
    - Handles None values gracefully
    - Suitable for real-world scenarios where analysis may be incomplete
    
    Args:
        blur_score: Laplacian variance (None = assume average quality)
        face_count: Number of faces detected (None = assume 0)
        similar_group_id: Group ID if photo is similar to others (None = unique)
        is_best_in_group: True if this is the best photo in similarity group
    
    Returns:
        Quality score from 0 to 100
    
    Example:
        >>> # Photo with missing blur analysis
        >>> score = calculate_quality_score_simple(
        ...     blur_score=None,
        ...     face_count=2,
        ...     similar_group_id=None
        ... )
    """
    # Use reasonable defaults for missing data
    # Default blur_score of 250 = middle of typical range (0-500)
    effective_blur_score = blur_score if blur_score is not None else 250.0
    effective_face_count = face_count if face_count is not None else 0
    is_similar = similar_group_id is not None
    
    return calculate_quality_score(
        blur_score=effective_blur_score,
        face_count=effective_face_count,
        is_similar=is_similar,
        is_best_in_group=is_best_in_group
    )


def rank_photos_by_quality(photos: List[Dict]) -> List[Dict]:
    """
    Sort photos by quality score (highest first).
    
    Args:
        photos: List of photo dicts with 'quality_score' key
    
    Returns:
        Sorted list (descending by quality)
    
    Example:
        >>> photos = [
        ...     {'id': 1, 'quality_score': 75.5},
        ...     {'id': 2, 'quality_score': 92.3},
        ...     {'id': 3, 'quality_score': 68.1}
        ... ]
        >>> sorted_photos = rank_photos_by_quality(photos)
        >>> [p['id'] for p in sorted_photos]
        [2, 1, 3]
    """
    return sorted(
        photos,
        key=lambda p: p.get('quality_score', 0) or 0,
        reverse=True
    )


def get_quality_distribution(
    quality_scores: List[float],
    num_bins: int = 10
) -> Dict:
    """
    Calculate distribution of quality scores into histogram bins.
    
    Useful for visualizing quality score distribution in the frontend.
    
    Args:
        quality_scores: List of quality scores (0-100)
        num_bins: Number of histogram bins (default 10)
    
    Returns:
        Dictionary with:
        - bins: List of bin edges (length = num_bins + 1)
        - counts: List of photo counts per bin (length = num_bins)
        - bin_labels: List of bin labels for display
    
    Example:
        >>> scores = [10, 25, 30, 45, 50, 65, 70, 85, 90, 95]
        >>> dist = get_quality_distribution(scores, num_bins=5)
        >>> dist['counts']
        [2, 3, 2, 2, 1]
    """
    if not quality_scores:
        return {
            'bins': [],
            'counts': [],
            'bin_labels': [],
            'statistics': {
                'min': 0,
                'max': 0,
                'mean': 0,
                'median': 0,
                'total': 0
            }
        }
    
    # Filter valid scores
    valid_scores = [s for s in quality_scores if s is not None and 0 <= s <= 100]
    
    if not valid_scores:
        return {
            'bins': [],
            'counts': [],
            'bin_labels': [],
            'statistics': {
                'min': 0,
                'max': 0,
                'mean': 0,
                'median': 0,
                'total': 0
            }
        }
    
    # Calculate bin width
    bin_width = 100.0 / num_bins
    
    # Create bins
    bins = [i * bin_width for i in range(num_bins + 1)]
    counts = [0] * num_bins
    
    # Count photos in each bin
    for score in valid_scores:
        # Determine which bin this score belongs to
        bin_index = min(int(score / bin_width), num_bins - 1)
        counts[bin_index] += 1
    
    # Create bin labels
    bin_labels = []
    for i in range(num_bins):
        lower = bins[i]
        upper = bins[i + 1]
        if i == num_bins - 1:
            bin_labels.append(f"{lower:.0f}-{upper:.0f}")
        else:
            bin_labels.append(f"{lower:.0f}-{upper:.0f}")
    
    # Calculate statistics
    sorted_scores = sorted(valid_scores)
    median_index = len(sorted_scores) // 2
    median = sorted_scores[median_index] if len(sorted_scores) % 2 == 1 else \
             (sorted_scores[median_index - 1] + sorted_scores[median_index]) / 2
    
    return {
        'bins': bins,
        'counts': counts,
        'bin_labels': bin_labels,
        'statistics': {
            'min': round(min(valid_scores), 2),
            'max': round(max(valid_scores), 2),
            'mean': round(sum(valid_scores) / len(valid_scores), 2),
            'median': round(median, 2),
            'total': len(valid_scores)
        }
    }


def get_quality_category(quality_score: float) -> str:
    """
    Categorize quality score into human-readable categories.
    
    Args:
        quality_score: Quality score (0-100)
    
    Returns:
        Category string: 'poor', 'fair', 'good', 'excellent'
    
    Example:
        >>> get_quality_category(35.0)
        'poor'
        >>> get_quality_category(85.0)
        'excellent'
    """
    if quality_score < 40:
        return 'poor'
    elif quality_score < 60:
        return 'fair'
    elif quality_score < 80:
        return 'good'
    else:
        return 'excellent'
