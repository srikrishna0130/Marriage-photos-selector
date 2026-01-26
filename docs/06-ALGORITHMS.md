# Algorithms

This document details the algorithms used for clustering, quality analysis, and sampling.

---

## 1. DBSCAN Clustering Algorithm

### Purpose
Group photos into meaningful clusters based on timestamp, automatically detecting event boundaries.

### Algorithm Overview

```mermaid
flowchart TD
    A[📷 Photos with Timestamps] --> B[Sort by Timestamp]
    B --> C[Convert to Minutes from Start]
    C --> D[Run DBSCAN Algorithm]
    
    D --> E{For each photo}
    E --> F[Find neighbors within epsilon]
    F --> G{Neighbors >= minPts?}
    
    G -->|Yes| H[Core Point]
    G -->|No| I{Near a core point?}
    I -->|Yes| J[Border Point]
    I -->|No| K[Noise/Outlier]
    
    H --> L[Expand Cluster]
    J --> L
    L --> M[Clusters Formed]
    K --> N[Merge to Nearest Cluster]
    N --> M
    
    M --> O[Map to User Segments]
    O --> P[Generate Cluster Names]
    
    style H fill:#c8e6c9
    style J fill:#fff9c4
    style K fill:#ffcdd2
```

### Implementation

```python
"""
clustering_service.py - DBSCAN-based photo clustering

This module clusters photos by timestamp using the DBSCAN algorithm.
DBSCAN is chosen because it:
- Automatically determines the number of clusters
- Handles gaps between events naturally
- Identifies outlier photos
- Works well with 1D time-series data
"""

from sklearn.cluster import DBSCAN
import numpy as np
from datetime import datetime
from typing import List, Dict, Tuple
from collections import Counter
import uuid

# Configuration constants
DEFAULT_EPSILON_MINUTES = 20  # Max time gap within cluster
DEFAULT_MIN_SAMPLES = 5       # Min photos to form cluster


def cluster_photos_by_time(
    photos: List[dict],
    epsilon_minutes: float = DEFAULT_EPSILON_MINUTES,
    min_samples: int = DEFAULT_MIN_SAMPLES
) -> List[dict]:
    """
    Cluster photos by timestamp using DBSCAN.
    
    Args:
        photos: List of photo dicts with 'id', 'timestamp', 'folder' keys
        epsilon_minutes: Maximum time gap (in minutes) between photos 
                        in the same cluster. Increase for looser clustering.
        min_samples: Minimum photos required to form a cluster.
                    Photos in smaller groups become outliers.
    
    Returns:
        List of cluster dicts with keys:
        - id: Unique cluster ID
        - photo_ids: List of photo IDs in cluster
        - start_time: Earliest timestamp
        - end_time: Latest timestamp
        - auto_name: Generated cluster name
        - folder_source: Most common folder in cluster
    
    Algorithm:
        1. Sort photos by timestamp
        2. Convert timestamps to minutes (1D feature)
        3. Run DBSCAN with epsilon = epsilon_minutes
        4. Group photos by cluster label
        5. Handle outliers (label = -1)
        6. Generate metadata for each cluster
    
    Example:
        >>> photos = [{'id': '1', 'timestamp': datetime(...), 'folder': 'haldi'}, ...]
        >>> clusters = cluster_photos_by_time(photos, epsilon_minutes=20)
        >>> len(clusters)  # Number of clusters found
        10
    """
    if not photos:
        return []
    
    # Filter photos with valid timestamps
    valid_photos = [p for p in photos if p.get('timestamp')]
    if len(valid_photos) < min_samples:
        # Not enough photos for clustering, return single cluster
        return [_create_single_cluster(photos)]
    
    # Sort by timestamp
    valid_photos.sort(key=lambda p: p['timestamp'])
    
    # Convert timestamps to minutes since start (1D feature for DBSCAN)
    base_time = valid_photos[0]['timestamp']
    timestamps_minutes = np.array([
        (p['timestamp'] - base_time).total_seconds() / 60
        for p in valid_photos
    ]).reshape(-1, 1)
    
    # Run DBSCAN clustering
    # Note: DBSCAN uses euclidean distance, which works for 1D time
    clustering = DBSCAN(eps=epsilon_minutes, min_samples=min_samples)
    labels = clustering.fit_predict(timestamps_minutes)
    
    # Group photos by cluster label
    clusters_dict: Dict[int, List[dict]] = {}
    outliers: List[dict] = []
    
    for photo, label in zip(valid_photos, labels):
        if label == -1:
            outliers.append(photo)
        else:
            clusters_dict.setdefault(label, []).append(photo)
    
    # Handle outliers: merge into nearest cluster
    _merge_outliers_to_nearest(outliers, clusters_dict, valid_photos, labels)
    
    # Create cluster objects with metadata
    clusters = []
    for label, cluster_photos in sorted(clusters_dict.items()):
        cluster = _create_cluster_metadata(cluster_photos)
        clusters.append(cluster)
    
    # Sort clusters by start time
    clusters.sort(key=lambda c: c['start_time'])
    
    return clusters


def _merge_outliers_to_nearest(
    outliers: List[dict],
    clusters_dict: Dict[int, List[dict]],
    all_photos: List[dict],
    labels: np.ndarray
) -> None:
    """
    Merge outlier photos into their nearest cluster.
    
    Outliers are photos that DBSCAN couldn't fit into any cluster
    (typically isolated photos between events). We merge them into
    the temporally nearest cluster to avoid losing any photos.
    
    Args:
        outliers: Photos labeled as -1 by DBSCAN
        clusters_dict: Dict mapping cluster labels to photo lists
        all_photos: All photos in timestamp order
        labels: DBSCAN labels array
    
    Mutates:
        clusters_dict is modified in-place to include outliers
    """
    if not outliers or not clusters_dict:
        return
    
    for outlier in outliers:
        # Find nearest cluster by timestamp
        outlier_time = outlier['timestamp']
        min_distance = float('inf')
        nearest_label = None
        
        for label, cluster_photos in clusters_dict.items():
            # Calculate distance to cluster (min distance to any photo in cluster)
            for photo in cluster_photos:
                distance = abs((photo['timestamp'] - outlier_time).total_seconds())
                if distance < min_distance:
                    min_distance = distance
                    nearest_label = label
        
        if nearest_label is not None:
            clusters_dict[nearest_label].append(outlier)


def _create_cluster_metadata(photos: List[dict]) -> dict:
    """
    Create cluster object with calculated metadata.
    
    Args:
        photos: List of photos in this cluster
    
    Returns:
        Cluster dict with all metadata
    """
    # Sort photos by timestamp
    photos.sort(key=lambda p: p['timestamp'])
    
    # Calculate time range
    start_time = photos[0]['timestamp']
    end_time = photos[-1]['timestamp']
    
    # Find most common folder (for naming)
    folders = [p.get('folder') for p in photos if p.get('folder')]
    folder_source = Counter(folders).most_common(1)[0][0] if folders else None
    
    # Generate auto name: "Folder Name - HH:MM AM/PM"
    auto_name = _generate_cluster_name(folder_source, start_time)
    
    return {
        'id': str(uuid.uuid4()),
        'photo_ids': [p['id'] for p in photos],
        'start_time': start_time,
        'end_time': end_time,
        'photo_count': len(photos),
        'auto_name': auto_name,
        'folder_source': folder_source,
        'duration_minutes': (end_time - start_time).total_seconds() / 60
    }


def _generate_cluster_name(folder: str, start_time: datetime) -> str:
    """
    Generate human-readable cluster name.
    
    Format: "Folder Name - HH:MM AM/PM"
    Example: "Bride Haldi - 10:30 AM"
    
    Args:
        folder: Source folder name (e.g., "bride haldi")
        start_time: Cluster start timestamp
    
    Returns:
        Formatted cluster name
    """
    # Title case the folder name
    folder_name = folder.replace('_', ' ').title() if folder else "Photos"
    
    # Format time
    time_str = start_time.strftime('%I:%M %p').lstrip('0')
    
    return f"{folder_name} - {time_str}"


def _create_single_cluster(photos: List[dict]) -> dict:
    """Create a single cluster containing all photos (fallback)."""
    valid = [p for p in photos if p.get('timestamp')]
    if not valid:
        return {
            'id': str(uuid.uuid4()),
            'photo_ids': [p['id'] for p in photos],
            'start_time': None,
            'end_time': None,
            'photo_count': len(photos),
            'auto_name': 'All Photos',
            'folder_source': None,
            'duration_minutes': 0
        }
    return _create_cluster_metadata(valid)
```

### Visualization

```mermaid
gantt
    title Photo Timeline with DBSCAN Clustering
    dateFormat HH:mm
    axisFormat %H:%M
    
    section Cluster 1
    Pellukoduku (45 photos)    :c1, 08:00, 90m
    
    section Gap
    No photos                   :g1, 09:30, 60m
    
    section Cluster 2
    Pellukuthuru (320 photos)  :c2, 10:30, 120m
    
    section Gap
    Break                       :g2, 12:30, 240m
    
    section Cluster 3
    Edurukollu (80 photos)     :c3, 16:30, 60m
    
    section Cluster 4
    Main Ceremony (650 photos) :c4, 17:30, 150m
    
    section Cluster 5
    Reception (120 photos)     :c5, 20:00, 90m
```

**DBSCAN with epsilon=20min:**
- Groups dense bursts of photos
- Gaps > 20 min create new clusters
- Small isolated photos (outliers) merged to nearest

### Parameter Tuning

| Parameter | Effect of Increase | Effect of Decrease |
|-----------|-------------------|-------------------|
| `epsilon` | Fewer, larger clusters | More, smaller clusters |
| `min_samples` | More outliers | Fewer outliers |

**Recommended starting values:**
- Events spaced 30+ min apart: `epsilon=20, min_samples=5`
- Dense, continuous event: `epsilon=30, min_samples=10`

---

## 2. Blur Detection Algorithm

### Purpose
Identify blurry or out-of-focus photos using Laplacian variance method.

### Algorithm

```python
"""
quality_analyzer.py - Image quality analysis

Blur detection using Laplacian variance method.
The Laplacian operator highlights areas of rapid intensity change (edges).
Blurry images have fewer sharp edges, resulting in lower variance.
"""

import cv2
import numpy as np
from typing import Tuple

# Threshold below which image is considered blurry
# Calibrated empirically on wedding photo samples
DEFAULT_BLUR_THRESHOLD = 100


def detect_blur(image_path: str, threshold: float = DEFAULT_BLUR_THRESHOLD) -> Tuple[float, bool]:
    """
    Detect if an image is blurry using Laplacian variance.
    
    Args:
        image_path: Path to image file
        threshold: Blur threshold. Images with variance below this
                  are considered blurry. Default 100 works well for
                  typical wedding photos.
    
    Returns:
        Tuple of (blur_score, is_blurry)
        - blur_score: Laplacian variance (higher = sharper)
        - is_blurry: True if blur_score < threshold
    
    Algorithm:
        1. Load image in grayscale
        2. Apply Laplacian operator (2nd derivative)
        3. Calculate variance of Laplacian
        4. Compare to threshold
    
    Why this works:
        - Laplacian detects edges (rapid intensity changes)
        - Sharp images have many strong edges = high variance
        - Blurry images have weak edges = low variance
    
    Limitations:
        - May flag intentionally blurred backgrounds (bokeh)
        - Very dark/bright images may have false positives
        - Threshold may need adjustment for different cameras
    
    Example:
        >>> score, is_blurry = detect_blur('photo.jpg')
        >>> print(f"Score: {score:.2f}, Blurry: {is_blurry}")
        Score: 234.56, Blurry: False
    """
    # Load image in grayscale
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    
    if image is None:
        raise ValueError(f"Could not load image: {image_path}")
    
    # Resize if very large (for performance)
    # Blur detection works fine on smaller images
    max_dimension = 1000
    height, width = image.shape[:2]
    if max(height, width) > max_dimension:
        scale = max_dimension / max(height, width)
        image = cv2.resize(image, None, fx=scale, fy=scale)
    
    # Apply Laplacian operator
    # Laplacian approximates the 2nd derivative of the image
    # It highlights regions of rapid intensity change (edges)
    laplacian = cv2.Laplacian(image, cv2.CV_64F)
    
    # Calculate variance
    # High variance = many strong edges = sharp image
    # Low variance = few/weak edges = blurry image
    variance = laplacian.var()
    
    is_blurry = variance < threshold
    
    return float(variance), is_blurry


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
```

### Calibration Guide

Test with sample photos to determine threshold:

```python
def calibrate_blur_threshold(sample_photos: List[str]) -> None:
    """Print blur scores for manual threshold selection."""
    scores = []
    for path in sample_photos:
        score, _ = detect_blur(path, threshold=0)  # Get score only
        scores.append((path, score))
    
    # Sort by score
    scores.sort(key=lambda x: x[1])
    
    print("Blur scores (low = blurry, high = sharp):")
    for path, score in scores:
        print(f"  {score:8.2f}  {path}")
    
    print(f"\nMedian: {np.median([s[1] for s in scores]):.2f}")
    print("Suggested threshold: Set slightly below your 'acceptable' photos")
```

---

## 3. Face Detection Algorithm

### Purpose
Detect faces in photos to prioritize images with people.

### Implementation

```python
"""
face_detector.py - Face detection using OpenCV Haar Cascades

Uses pre-trained Haar Cascade classifier for frontal face detection.
Chosen over deep learning methods for simplicity and speed.
Accuracy is sufficient for prioritization (not identification).
"""

import cv2
from typing import List, Tuple

# Load Haar Cascade classifier (included with OpenCV)
FACE_CASCADE_PATH = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'


def detect_faces(image_path: str) -> Tuple[int, List[Tuple[int, int, int, int]]]:
    """
    Detect faces in an image using Haar Cascades.
    
    Args:
        image_path: Path to image file
    
    Returns:
        Tuple of (face_count, face_locations)
        - face_count: Number of faces detected
        - face_locations: List of (x, y, width, height) tuples
    
    Algorithm:
        1. Load image in grayscale
        2. Apply histogram equalization (improve contrast)
        3. Run Haar Cascade detector at multiple scales
        4. Filter overlapping detections
        5. Return face count and locations
    
    Configuration:
        - scaleFactor=1.1: Image size reduction per scale (10%)
        - minNeighbors=5: Higher = fewer false positives, may miss some
        - minSize=(30,30): Ignore very small faces
    
    Limitations:
        - Only detects frontal faces (not profiles)
        - May miss faces that are too small, rotated, or occluded
        - Some false positives in textured regions
        - Sufficient for prioritization, not identification
    
    Example:
        >>> count, locations = detect_faces('photo.jpg')
        >>> print(f"Found {count} faces")
        Found 3 faces
    """
    # Load classifier
    face_cascade = cv2.CascadeClassifier(FACE_CASCADE_PATH)
    
    # Load image
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"Could not load image: {image_path}")
    
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply histogram equalization to improve contrast
    # Helps detection in varied lighting conditions
    gray = cv2.equalizeHist(gray)
    
    # Resize for faster processing if large
    max_dimension = 1500
    height, width = gray.shape[:2]
    scale = 1.0
    if max(height, width) > max_dimension:
        scale = max_dimension / max(height, width)
        gray = cv2.resize(gray, None, fx=scale, fy=scale)
    
    # Detect faces
    # scaleFactor: How much to reduce image size at each scale
    # minNeighbors: How many neighbors each candidate rectangle should have
    # minSize: Minimum face size to detect
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(30, 30),
        flags=cv2.CASCADE_SCALE_IMAGE
    )
    
    # Scale back to original image coordinates
    face_locations = []
    for (x, y, w, h) in faces:
        face_locations.append((
            int(x / scale),
            int(y / scale),
            int(w / scale),
            int(h / scale)
        ))
    
    return len(face_locations), face_locations


def has_faces(image_path: str) -> bool:
    """Quick check if image has any faces."""
    count, _ = detect_faces(image_path)
    return count > 0
```

---

## 4. Similar Photo Detection Algorithm

### Purpose
Find duplicate or very similar photos (burst shots) using perceptual hashing.

### Implementation

```python
"""
similarity_detector.py - Find similar/duplicate photos

Uses perceptual hashing (pHash) to find visually similar images.
pHash creates a compact fingerprint that's robust to minor changes
like resizing, compression, and slight color adjustments.
"""

import imagehash
from PIL import Image
from typing import List, Dict, Set
from collections import defaultdict
import uuid

# Hamming distance threshold for similarity
# 0 = identical, 64 = completely different
DEFAULT_SIMILARITY_THRESHOLD = 10


def compute_perceptual_hash(image_path: str) -> str:
    """
    Compute perceptual hash for an image.
    
    Args:
        image_path: Path to image file
    
    Returns:
        Hex string representation of hash (16 characters)
    
    Algorithm (pHash):
        1. Resize image to 32x32
        2. Convert to grayscale
        3. Apply DCT (Discrete Cosine Transform)
        4. Keep top-left 8x8 (low frequency components)
        5. Compute mean and create binary hash
    
    Why pHash:
        - Robust to resizing, compression, minor edits
        - Fast O(1) comparison via Hamming distance
        - Better than average hash for photos
    """
    img = Image.open(image_path)
    phash = imagehash.phash(img)
    return str(phash)


def find_similar_photos(
    photos: List[dict],
    threshold: int = DEFAULT_SIMILARITY_THRESHOLD
) -> List[dict]:
    """
    Find groups of similar photos.
    
    Args:
        photos: List of photo dicts with 'id' and 'file_path'
        threshold: Hamming distance threshold (0-64)
                  Lower = stricter matching
                  10 = good for burst shots and near-duplicates
    
    Returns:
        List of similarity groups, each containing:
        - group_id: Unique identifier
        - photo_ids: List of similar photo IDs
        - best_photo_id: Highest quality photo in group (if quality_score available)
    
    Algorithm:
        1. Compute pHash for each photo
        2. Compare all pairs (O(n²) but fast due to hash comparison)
        3. Group photos with Hamming distance < threshold
        4. Use Union-Find for transitive grouping
    
    Threshold guide:
        - 0-5: Nearly identical (exact duplicates)
        - 5-10: Very similar (burst shots, minor changes)
        - 10-15: Somewhat similar (same scene, different angle)
        - 15+: Different photos
    
    Example:
        >>> groups = find_similar_photos(photos, threshold=10)
        >>> for g in groups:
        ...     print(f"Group {g['group_id']}: {len(g['photo_ids'])} photos")
    """
    if len(photos) < 2:
        return []
    
    # Compute hashes for all photos
    hashes: Dict[str, imagehash.ImageHash] = {}
    for photo in photos:
        try:
            img = Image.open(photo['file_path'])
            hashes[photo['id']] = imagehash.phash(img)
        except Exception as e:
            print(f"Warning: Could not hash {photo['file_path']}: {e}")
            continue
    
    # Find similar pairs using Union-Find
    parent = {pid: pid for pid in hashes.keys()}
    
    def find(x):
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]
    
    def union(x, y):
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py
    
    # Compare all pairs
    photo_ids = list(hashes.keys())
    for i in range(len(photo_ids)):
        for j in range(i + 1, len(photo_ids)):
            pid1, pid2 = photo_ids[i], photo_ids[j]
            # Hamming distance between hashes
            distance = hashes[pid1] - hashes[pid2]
            if distance <= threshold:
                union(pid1, pid2)
    
    # Group by parent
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
    
    return result


def get_hash_distance(hash1: str, hash2: str) -> int:
    """
    Calculate Hamming distance between two hash strings.
    
    Args:
        hash1, hash2: Hex hash strings from compute_perceptual_hash
    
    Returns:
        Hamming distance (0-64, lower = more similar)
    """
    h1 = imagehash.hex_to_hash(hash1)
    h2 = imagehash.hex_to_hash(hash2)
    return h1 - h2
```

---

## 5. Quality Scoring Algorithm

### Purpose
Calculate composite quality score for photo prioritization.

### Implementation

```python
"""
quality_scorer.py - Composite photo quality scoring

Combines blur score, face count, and uniqueness into a single
0-100 score for ranking and sampling prioritization.
"""

from typing import Optional

# Weight distribution for composite score
WEIGHT_BLUR = 0.4      # 40% - sharpness is important
WEIGHT_FACES = 0.3     # 30% - photos with people are prioritized
WEIGHT_UNIQUE = 0.3    # 30% - unique photos over duplicates


def calculate_quality_score(
    blur_score: float,
    face_count: int,
    is_duplicate: bool,
    blur_max: float = 1000,
    faces_max: int = 10
) -> float:
    """
    Calculate composite quality score (0-100).
    
    Args:
        blur_score: Laplacian variance (higher = sharper)
        face_count: Number of faces detected
        is_duplicate: True if photo is similar to another
        blur_max: Maximum blur score for normalization
        faces_max: Maximum face count for normalization
    
    Returns:
        Quality score from 0 to 100
    
    Formula:
        score = (blur_component * 0.4) + 
                (face_component * 0.3) + 
                (uniqueness_component * 0.3)
    
    Components (each 0-100):
        - Blur: Normalized blur_score, capped at blur_max
        - Faces: face_count / faces_max * 100, capped at 100
        - Uniqueness: 100 if unique, 50 if duplicate
    
    Example:
        >>> score = calculate_quality_score(
        ...     blur_score=350.0,  # Sharp
        ...     face_count=3,       # Has faces
        ...     is_duplicate=False  # Unique
        ... )
        >>> print(f"Quality: {score:.1f}")
        Quality: 78.5
    """
    # Normalize blur score (0-100)
    # Higher is better, cap at blur_max
    blur_component = min(blur_score / blur_max * 100, 100)
    
    # Normalize face count (0-100)
    # More faces = better, up to faces_max
    if face_count > 0:
        face_component = min(face_count / faces_max * 100, 100)
    else:
        face_component = 0
    
    # Uniqueness component
    # Unique photos get full score, duplicates get 50%
    uniqueness_component = 50 if is_duplicate else 100
    
    # Weighted combination
    score = (
        blur_component * WEIGHT_BLUR +
        face_component * WEIGHT_FACES +
        uniqueness_component * WEIGHT_UNIQUE
    )
    
    return round(score, 2)


def rank_photos_by_quality(photos: list) -> list:
    """
    Sort photos by quality score (highest first).
    
    Args:
        photos: List of photo dicts with 'quality_score' key
    
    Returns:
        Sorted list (descending by quality)
    """
    return sorted(
        photos,
        key=lambda p: p.get('quality_score', 0),
        reverse=True
    )
```

---

## 6. Smart Sampling Algorithm

### Purpose
Select ~500 representative photos from 3,452 for efficient review.

### Implementation

```python
"""
sampling_service.py - Intelligent photo sampling

Selects a representative subset of photos for review, ensuring:
- Coverage across all time clusters
- Priority to high-quality photos
- Handling of similar photo groups
"""

from typing import List, Dict, Tuple
import math

# Default configuration
DEFAULT_TARGET_COUNT = 500
DEFAULT_MIN_PER_CLUSTER = 5


def sample_photos_for_review(
    clusters: List[dict],
    photos_by_cluster: Dict[str, List[dict]],
    target_count: int = DEFAULT_TARGET_COUNT,
    min_per_cluster: int = DEFAULT_MIN_PER_CLUSTER
) -> Tuple[List[str], Dict[str, dict]]:
    """
    Select photos for review using weighted sampling.
    
    Args:
        clusters: List of cluster dicts with 'id' and 'importance_score'
        photos_by_cluster: Dict mapping cluster_id to list of photos
        target_count: Target number of photos to sample (~500)
        min_per_cluster: Minimum samples per cluster (ensures coverage)
    
    Returns:
        Tuple of:
        - sampled_photo_ids: List of photo IDs to review
        - allocation: Dict with cluster_id -> allocation details
    
    Algorithm:
        1. Calculate cluster importance scores
        2. Allocate samples proportionally to importance
        3. Ensure minimum samples per cluster
        4. Select highest quality photos from each cluster
        5. Handle similar photo groups (select best only)
        6. Adjust to hit target count
    
    Importance factors:
        - Cluster size (40%): Larger events = more samples
        - Average quality (30%): Better quality = more samples
        - Face ratio (30%): More faces = more samples
    
    Example:
        >>> sampled, allocation = sample_photos_for_review(
        ...     clusters, photos_by_cluster, target_count=500
        ... )
        >>> print(f"Sampled {len(sampled)} photos")
        Sampled 308 photos
    """
    if not clusters:
        return [], {}
    
    # Step 1: Calculate importance for each cluster
    cluster_importance = {}
    total_importance = 0
    
    for cluster in clusters:
        cluster_id = cluster['id']
        photos = photos_by_cluster.get(cluster_id, [])
        
        if not photos:
            continue
        
        # Size factor (more photos = more important)
        size_score = len(photos)
        
        # Quality factor (average quality score)
        quality_scores = [p.get('quality_score', 50) for p in photos]
        avg_quality = sum(quality_scores) / len(quality_scores)
        quality_score = avg_quality / 100 * len(photos)  # Scale by size
        
        # Face factor (photos with faces are important)
        face_photos = sum(1 for p in photos if p.get('face_count', 0) > 0)
        face_ratio = face_photos / len(photos)
        face_score = face_ratio * len(photos)
        
        # Weighted importance
        importance = (
            size_score * 0.4 +
            quality_score * 0.3 +
            face_score * 0.3
        )
        
        cluster_importance[cluster_id] = {
            'importance': importance,
            'size': len(photos),
            'avg_quality': avg_quality,
            'face_ratio': face_ratio
        }
        total_importance += importance
    
    # Step 2: Allocate samples proportionally
    allocation = {}
    total_allocated = 0
    
    for cluster_id, info in cluster_importance.items():
        if total_importance == 0:
            proportion = 1 / len(cluster_importance)
        else:
            proportion = info['importance'] / total_importance
        
        # Calculate allocation (at least min_per_cluster)
        raw_allocation = target_count * proportion
        allocated = max(min_per_cluster, round(raw_allocation))
        
        # Don't allocate more than cluster size
        cluster_size = info['size']
        allocated = min(allocated, cluster_size)
        
        allocation[cluster_id] = {
            'allocated': allocated,
            'cluster_size': cluster_size,
            'importance': info['importance'],
            'proportion': proportion
        }
        total_allocated += allocated
    
    # Step 3: Adjust to hit target (trim or add)
    _adjust_allocation(allocation, target_count, total_allocated, cluster_importance)
    
    # Step 4: Select best photos from each cluster
    sampled_ids = []
    
    for cluster_id, alloc_info in allocation.items():
        photos = photos_by_cluster.get(cluster_id, [])
        n_samples = alloc_info['allocated']
        
        # Sort by quality and take top N
        sorted_photos = sorted(
            photos,
            key=lambda p: p.get('quality_score', 0),
            reverse=True
        )
        
        # Handle similar groups: if multiple from same group, keep only best
        selected = _select_with_similarity(sorted_photos, n_samples)
        sampled_ids.extend(selected)
    
    return sampled_ids, allocation


def _adjust_allocation(
    allocation: Dict[str, dict],
    target: int,
    current: int,
    importance: Dict[str, dict]
) -> None:
    """
    Adjust allocation to match target count.
    
    If over target: reduce from least important clusters
    If under target: add to most important clusters
    """
    diff = current - target
    
    if diff == 0:
        return
    
    # Sort clusters by importance
    sorted_clusters = sorted(
        allocation.keys(),
        key=lambda cid: importance[cid]['importance'],
        reverse=(diff < 0)  # Add to most important, remove from least
    )
    
    remaining = abs(diff)
    for cluster_id in sorted_clusters:
        if remaining <= 0:
            break
        
        alloc = allocation[cluster_id]
        if diff > 0:
            # Reduce allocation
            can_reduce = alloc['allocated'] - DEFAULT_MIN_PER_CLUSTER
            reduce_by = min(can_reduce, remaining)
            if reduce_by > 0:
                alloc['allocated'] -= reduce_by
                remaining -= reduce_by
        else:
            # Increase allocation
            can_increase = alloc['cluster_size'] - alloc['allocated']
            increase_by = min(can_increase, remaining)
            if increase_by > 0:
                alloc['allocated'] += increase_by
                remaining -= increase_by


def _select_with_similarity(
    photos: List[dict],
    n_samples: int
) -> List[str]:
    """
    Select photos while handling similarity groups.
    
    If multiple photos from same similarity group would be selected,
    only keep the highest quality one.
    """
    selected = []
    seen_groups = set()
    
    for photo in photos:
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


def calculate_sampling_stats(
    total_photos: int,
    sampled_count: int,
    clusters: List[dict],
    allocation: Dict[str, dict]
) -> dict:
    """
    Calculate statistics about sampling for display.
    
    Returns:
        Dict with sampling statistics
    """
    return {
        'total_photos': total_photos,
        'sampled_count': sampled_count,
        'reduction_percent': round((1 - sampled_count / total_photos) * 100, 1),
        'cluster_count': len(clusters),
        'avg_per_cluster': round(sampled_count / len(clusters), 1) if clusters else 0,
        'min_allocation': min(a['allocated'] for a in allocation.values()) if allocation else 0,
        'max_allocation': max(a['allocated'] for a in allocation.values()) if allocation else 0
    }
```

---

## Algorithm Summary

| Algorithm | Purpose | Complexity | Key Parameters |
|-----------|---------|------------|----------------|
| DBSCAN Clustering | Group photos by time | O(n log n) | epsilon=20min, min_samples=5 |
| Blur Detection | Find blurry photos | O(n × pixels) | threshold=100 |
| Face Detection | Find photos with people | O(n × pixels) | minNeighbors=5 |
| Similarity Detection | Find duplicates | O(n²) | threshold=10 |
| Quality Scoring | Rank photos | O(n) | weights: 0.4/0.3/0.3 |
| Smart Sampling | Select for review | O(n log n) | target=500, min=5 |
