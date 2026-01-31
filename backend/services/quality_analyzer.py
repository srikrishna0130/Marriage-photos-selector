"""
Quality Analyzer Service
Blur detection using Laplacian variance method.
"""

import cv2
import numpy as np
import logging
from typing import Tuple, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

# Threshold below which image is considered blurry
# Calibrated empirically on wedding photo samples
DEFAULT_BLUR_THRESHOLD = 100

# Maximum dimension for resize (performance optimization)
MAX_ANALYSIS_DIMENSION = 500


def detect_blur(
    image_path: str,
    threshold: float = DEFAULT_BLUR_THRESHOLD,
    resize_dimension: int = MAX_ANALYSIS_DIMENSION
) -> Tuple[float, bool]:
    """
    Detect if an image is blurry using Laplacian variance.
    
    The Laplacian operator highlights areas of rapid intensity change (edges).
    Blurry images have fewer sharp edges, resulting in lower variance.
    
    Args:
        image_path: Path to image file
        threshold: Blur threshold. Images with variance below this
                  are considered blurry. Default 100 works well for
                  typical wedding photos.
        resize_dimension: Max dimension for resizing (default 500px for speed)
    
    Returns:
        Tuple of (blur_score, is_blurry)
        - blur_score: Laplacian variance (higher = sharper)
        - is_blurry: True if blur_score < threshold
    
    Algorithm:
        1. Load image in grayscale
        2. Resize to max dimension for performance
        3. Apply Laplacian operator (2nd derivative)
        4. Calculate variance of Laplacian
        5. Compare to threshold
    
    Why this works:
        - Laplacian detects edges (rapid intensity changes)
        - Sharp images have many strong edges = high variance
        - Blurry images have weak edges = low variance
    
    Limitations:
        - May flag intentionally blurred backgrounds (bokeh)
        - Very dark/bright images may have false positives
        - Threshold may need adjustment for different cameras
    
    Raises:
        ValueError: If image cannot be loaded
        IOError: If file doesn't exist
    
    Example:
        >>> score, is_blurry = detect_blur('photo.jpg')
        >>> print(f"Score: {score:.2f}, Blurry: {is_blurry}")
        Score: 234.56, Blurry: False
    """
    # Validate file exists
    if not Path(image_path).exists():
        raise IOError(f"Image file not found: {image_path}")
    
    try:
        # Load image in grayscale
        image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        # Resize if very large (for performance)
        # Blur detection works fine on smaller images
        height, width = image.shape[:2]
        if max(height, width) > resize_dimension:
            scale = resize_dimension / max(height, width)
            new_width = int(width * scale)
            new_height = int(height * scale)
            image = cv2.resize(image, (new_width, new_height))
            logger.debug(f"Resized image from {width}x{height} to {new_width}x{new_height}")
        
        # Apply Laplacian operator
        # Laplacian approximates the 2nd derivative of the image
        # It highlights regions of rapid intensity change (edges)
        laplacian = cv2.Laplacian(image, cv2.CV_64F)
        
        # Calculate variance
        # High variance = many strong edges = sharp image
        # Low variance = few/weak edges = blurry image
        variance = laplacian.var()
        
        is_blurry = variance < threshold
        
        logger.debug(f"Blur analysis for {Path(image_path).name}: "
                    f"score={variance:.2f}, is_blurry={is_blurry}")
        
        return float(variance), is_blurry
    
    except cv2.error as e:
        logger.error(f"OpenCV error processing {image_path}: {e}")
        raise ValueError(f"Failed to process image: {e}")
    except Exception as e:
        logger.error(f"Unexpected error processing {image_path}: {e}")
        raise


def get_blur_category(blur_score: float) -> str:
    """
    Categorize blur score into human-readable categories.
    
    Args:
        blur_score: Laplacian variance value
    
    Returns:
        Category string: 'very_blurry', 'blurry', 'acceptable', 'sharp', 'very_sharp'
    """
    if blur_score < 50:
        return 'very_blurry'
    elif blur_score < 100:
        return 'blurry'
    elif blur_score < 200:
        return 'acceptable'
    elif blur_score < 500:
        return 'sharp'
    else:
        return 'very_sharp'


def analyze_photo(
    photo_path: str,
    blur_threshold: float = DEFAULT_BLUR_THRESHOLD
) -> dict:
    """
    Run complete quality analysis on a photo.
    
    Currently only performs blur detection. Will be extended with
    face detection and similarity analysis in future milestones.
    
    Args:
        photo_path: Path to photo file
        blur_threshold: Threshold for blur detection
    
    Returns:
        Dictionary with analysis results:
        {
            'blur_score': float,
            'is_blurry': bool,
            'blur_category': str,
            'face_count': int,
            'quality_score': float
        }
    
    Raises:
        ValueError: If image cannot be analyzed
        IOError: If file doesn't exist
    """
    try:
        # Detect blur
        blur_score, is_blurry = detect_blur(photo_path, threshold=blur_threshold)
        blur_category = get_blur_category(blur_score)
        
        # Initialize other metrics (will be implemented in future milestones)
        face_count = 0
        
        # Calculate simple quality score (0-100)
        # Currently based only on blur, will incorporate faces and uniqueness later
        quality_score = min(100.0, (blur_score / 500.0) * 100.0)
        
        return {
            'blur_score': blur_score,
            'is_blurry': is_blurry,
            'blur_category': blur_category,
            'face_count': face_count,
            'quality_score': quality_score
        }
    
    except Exception as e:
        logger.error(f"Failed to analyze photo {photo_path}: {e}")
        raise


def calibrate_blur_threshold(sample_photos: list) -> dict:
    """
    Analyze sample photos to help determine optimal blur threshold.
    
    Useful for calibrating the threshold with your specific camera/photos.
    
    Args:
        sample_photos: List of photo paths to analyze
    
    Returns:
        Dictionary with statistics:
        {
            'scores': [(path, score), ...],  # Sorted by score
            'median': float,
            'mean': float,
            'std': float,
            'min': float,
            'max': float
        }
    """
    scores = []
    
    for path in sample_photos:
        try:
            score, _ = detect_blur(path, threshold=0)  # Get score only
            scores.append((path, score))
        except Exception as e:
            logger.warning(f"Could not analyze {path}: {e}")
    
    if not scores:
        return {
            'scores': [],
            'median': 0,
            'mean': 0,
            'std': 0,
            'min': 0,
            'max': 0
        }
    
    # Sort by score (lowest = blurriest first)
    scores.sort(key=lambda x: x[1])
    
    # Calculate statistics
    score_values = [s[1] for s in scores]
    
    return {
        'scores': scores,
        'median': float(np.median(score_values)),
        'mean': float(np.mean(score_values)),
        'std': float(np.std(score_values)),
        'min': float(min(score_values)),
        'max': float(max(score_values))
    }
