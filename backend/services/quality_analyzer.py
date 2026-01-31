"""
Quality Analyzer Service
Blur detection using Laplacian variance method.
"""

import cv2
import numpy as np
import imagehash
import logging
from typing import Tuple, Optional
from pathlib import Path
from PIL import Image

from services.quality_scorer import calculate_quality_score_simple

logger = logging.getLogger(__name__)

# Threshold below which image is considered blurry
# Calibrated empirically on wedding photo samples
DEFAULT_BLUR_THRESHOLD = 100

# Maximum dimension for resize (performance optimization)
MAX_ANALYSIS_DIMENSION = 500

# Face detection resize dimension (800px optimal for detection accuracy)
FACE_DETECTION_DIMENSION = 800

# Load Haar Cascade classifier for face detection (pre-trained model from OpenCV)
FACE_CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
face_cascade = cv2.CascadeClassifier(FACE_CASCADE_PATH)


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


def detect_faces(
    image_path: str,
    resize_dimension: int = FACE_DETECTION_DIMENSION
) -> Tuple[int, list, bool]:
    """
    Detect faces in an image using Haar Cascade classifier.
    
    Uses OpenCV's pre-trained Haar Cascade for frontal face detection.
    Chosen for simplicity and speed over deep learning methods.
    Accuracy is sufficient for prioritization (not identification).
    
    Args:
        image_path: Path to image file
        resize_dimension: Max dimension for resizing (default 800px for balance
                         between speed and detection accuracy)
    
    Returns:
        Tuple of (face_count, face_boxes, has_faces)
        - face_count: Number of faces detected
        - face_boxes: List of (x, y, width, height) tuples for each face
        - has_faces: True if face_count > 0
    
    Algorithm:
        1. Load image in grayscale
        2. Resize to 800px max dimension (optimal for detection)
        3. Apply histogram equalization to improve contrast
        4. Run Haar Cascade detector at multiple scales
        5. Return face count and bounding boxes
    
    Configuration:
        - scaleFactor=1.1: Image size reduction per scale (10% per level)
        - minNeighbors=5: Higher value = fewer false positives, may miss some faces
                          (each face must be detected 5 times in neighboring regions)
        - minSize=(30,30): Ignore detections smaller than 30x30 pixels
    
    Limitations:
        - Works best with frontal faces (±15 degrees)
        - May miss profile views (>45 degrees rotation)
        - Can produce false positives with patterns, flowers, or decorative elements
        - Performance depends on image quality and lighting conditions
        - Less accurate for faces at extreme angles or with occlusions
        - May struggle with very small faces in group photos
    
    Raises:
        ValueError: If image cannot be loaded
        IOError: If file doesn't exist
    
    Example:
        >>> count, boxes, has_faces = detect_faces('wedding.jpg')
        >>> print(f"Found {count} faces")
        Found 12 faces
        >>> for x, y, w, h in boxes:
        ...     print(f"Face at ({x}, {y}), size {w}x{h}")
    """
    # Validate file exists
    if not Path(image_path).exists():
        raise IOError(f"Image file not found: {image_path}")
    
    try:
        # Load image in grayscale (Haar Cascade works on grayscale)
        image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        # Resize to optimal dimension for face detection
        # 800px provides good balance between speed and accuracy
        height, width = image.shape[:2]
        scale_factor = 1.0
        if max(height, width) > resize_dimension:
            scale_factor = resize_dimension / max(height, width)
            new_width = int(width * scale_factor)
            new_height = int(height * scale_factor)
            image = cv2.resize(image, (new_width, new_height))
            logger.debug(f"Resized image from {width}x{height} to {new_width}x{new_height}")
        
        # Apply histogram equalization to improve contrast
        # This helps detect faces in poorly lit photos
        image = cv2.equalizeHist(image)
        
        # Detect faces using Haar Cascade
        # scaleFactor: Image pyramid scale (1.1 = 10% reduction per level)
        # minNeighbors: Higher = fewer false positives (5 is a good balance)
        # minSize: Minimum face size in pixels
        faces = face_cascade.detectMultiScale(
            image,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        
        # Convert faces to list of tuples (x, y, width, height)
        # Scale coordinates back to original image size
        face_boxes = []
        for (x, y, w, h) in faces:
            if scale_factor < 1.0:
                # Scale coordinates back to original dimensions
                x = int(x / scale_factor)
                y = int(y / scale_factor)
                w = int(w / scale_factor)
                h = int(h / scale_factor)
            face_boxes.append((x, y, w, h))
        
        face_count = len(face_boxes)
        has_faces = face_count > 0
        
        logger.debug(f"Face detection for {Path(image_path).name}: "
                    f"found {face_count} face(s)")
        
        return face_count, face_boxes, has_faces
    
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
    blur_threshold: float = DEFAULT_BLUR_THRESHOLD,
    compute_hash: bool = True,
    similar_group_id: Optional[str] = None,
    is_best_in_group: bool = False
) -> dict:
    """
    Run complete quality analysis on a photo.
    
    Performs:
    - Blur detection using Laplacian variance
    - Face detection using Haar Cascade
    - Perceptual hash computation (for similarity detection)
    - Composite quality score calculation
    
    Args:
        photo_path: Path to photo file
        blur_threshold: Threshold for blur detection
        compute_hash: Whether to compute perceptual hash (default True)
        similar_group_id: Group ID if photo is in similarity group (optional)
        is_best_in_group: True if this is the best photo in similarity group
    
    Returns:
        Dictionary with analysis results:
        {
            'blur_score': float,
            'is_blurry': bool,
            'blur_category': str,
            'face_count': int,
            'has_faces': bool,
            'face_boxes': [(x, y, w, h), ...],
            'quality_score': float,
            'perceptual_hash': str (optional)
        }
    
    Raises:
        ValueError: If image cannot be analyzed
        IOError: If file doesn't exist
    """
    try:
        # Detect blur
        blur_score, is_blurry = detect_blur(photo_path, threshold=blur_threshold)
        blur_category = get_blur_category(blur_score)
        
        # Detect faces
        face_count, face_boxes, has_faces = detect_faces(photo_path)
        
        # Compute perceptual hash
        perceptual_hash = None
        if compute_hash:
            try:
                img = Image.open(photo_path)
                ahash = imagehash.average_hash(img)
                perceptual_hash = str(ahash)
            except Exception as e:
                logger.warning(f"Could not compute hash for {photo_path}: {e}")
        
        # Calculate composite quality score using the quality scorer
        quality_score = calculate_quality_score_simple(
            blur_score=blur_score,
            face_count=face_count,
            similar_group_id=similar_group_id,
            is_best_in_group=is_best_in_group
        )
        
        result = {
            'blur_score': blur_score,
            'is_blurry': is_blurry,
            'blur_category': blur_category,
            'face_count': face_count,
            'has_faces': has_faces,
            'face_boxes': face_boxes,
            'quality_score': quality_score
        }
        
        if perceptual_hash:
            result['perceptual_hash'] = perceptual_hash
        
        return result
    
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
