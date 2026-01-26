# Design Decisions

This document explains key design choices and their rationale. Reference this when making changes to understand why things are built a certain way.

---

## DD1: Clustering Algorithm - DBSCAN

### Decision
Use DBSCAN (Density-Based Spatial Clustering) for grouping photos by timestamp.

### Alternatives Considered

| Algorithm | Pros | Cons |
|-----------|------|------|
| **Fixed intervals (30 min)** | Simple, predictable | Splits events awkwardly, creates empty clusters |
| **K-means** | Well-known | Requires specifying K upfront, sensitive to outliers |
| **DBSCAN** ✅ | Auto-detects clusters, handles gaps, noise-resistant | Requires epsilon tuning |
| **Hierarchical** | Creates nested structure | Slow O(n²), complex |

### Rationale
- DBSCAN automatically finds natural event boundaries
- Handles gaps between ceremonies (e.g., 2-hour break)
- Groups dense photo bursts (50 photos in 2 min)
- Labels outlier photos as noise (can merge later)
- Fast O(n log n) for 1D timestamp data

### Parameters
```python
epsilon = 20 minutes  # Max time gap within cluster
min_samples = 5       # Min photos to form cluster
```

### Trade-offs
- Need to tune epsilon for specific photo distribution
- May need adjustment if events have unusual timing

---

## DD2: Quality Detection - Laplacian Variance for Blur

### Decision
Use Laplacian variance to detect blurry photos.

### Algorithm
```python
def detect_blur(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    variance = laplacian.var()
    return variance  # Lower = blurrier
```

### Rationale
- Simple, fast, effective
- Works well for motion blur and out-of-focus
- Single threshold to tune
- No ML model needed

### Threshold
```python
BLUR_THRESHOLD = 100  # Below this = blurry
```

### Trade-offs
- May flag intentionally blurred backgrounds
- Threshold needs calibration for specific camera/conditions
- Doesn't detect specific blur types (motion vs focus)

---

## DD3: Face Detection - OpenCV Haar Cascades

### Decision
Use OpenCV Haar Cascade classifiers for face detection.

### Alternatives Considered

| Method | Pros | Cons |
|--------|------|------|
| **Haar Cascades** ✅ | Fast, built into OpenCV, no extra deps | Some false positives |
| **dlib HOG** | More accurate | Slower, extra dependency |
| **face_recognition** | Most accurate | Heavy deps, slow, complex setup |
| **MTCNN/RetinaFace** | State-of-art | Requires TensorFlow, overkill |

### Rationale
- Sufficient accuracy for prioritization (not identification)
- Fast enough for 3,452 photos
- No additional ML dependencies
- False positives acceptable (just affects ranking)

### Configuration
```python
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)
faces = face_cascade.detectMultiScale(
    gray_image,
    scaleFactor=1.1,
    minNeighbors=5,
    minSize=(30, 30)
)
```

### Trade-offs
- Misses side profiles and small faces
- Some false positives in textured areas
- Acceptable for ranking/prioritization use case

---

## DD4: Similar Photo Detection - Perceptual Hashing

### Decision
Use perceptual hashing (pHash) with imagehash library.

### Algorithm
```python
import imagehash
from PIL import Image

def get_hash(image_path):
    img = Image.open(image_path)
    return imagehash.phash(img)

def are_similar(hash1, hash2, threshold=10):
    return hash1 - hash2 < threshold  # Hamming distance
```

### Rationale
- Fast O(1) comparison after hash computation
- Robust to minor changes (resize, compression)
- Handles burst shots well
- Simple threshold tuning

### Threshold
```python
SIMILARITY_THRESHOLD = 10  # Hamming distance (0-64 scale)
# < 5: Nearly identical
# < 10: Very similar (burst shots)
# < 15: Somewhat similar
```

### Trade-offs
- May miss similar photos with different crops
- Doesn't understand semantic similarity
- Good enough for burst/duplicate detection

---

## DD5: Sampling Strategy - Weighted Proportional

### Decision
Sample photos proportionally based on cluster importance.

### Algorithm
```python
def calculate_importance(cluster):
    size_score = len(cluster.photos) * 0.4
    quality_score = avg(photo.quality for photo in cluster) * 0.3
    face_score = avg(photo.face_count for photo in cluster) * 0.3
    return size_score + quality_score + face_score

def allocate_samples(clusters, target=500):
    total_importance = sum(c.importance for c in clusters)
    for cluster in clusters:
        proportion = cluster.importance / total_importance
        cluster.samples = max(5, int(target * proportion))
```

### Rationale
- Larger events (more photos) get more representation
- Higher quality clusters get priority
- Events with more people (faces) are prioritized
- Minimum 5 per cluster ensures coverage

### Parameters
```python
TARGET_SAMPLE_COUNT = 500
MIN_SAMPLES_PER_CLUSTER = 5
WEIGHT_SIZE = 0.4
WEIGHT_QUALITY = 0.3
WEIGHT_FACES = 0.3
```

### Trade-offs
- May under-represent small but important clusters
- Minimum samples may push total above target
- Tunable weights allow adjustment

---

## DD6: Database - SQLite

### Decision
Use SQLite for persistent storage.

### Alternatives Considered

| Storage | Pros | Cons |
|---------|------|------|
| **JSON files** | Simple, human-readable | No queries, slow for updates |
| **SQLite** ✅ | Fast, queryable, single file | Slightly more complex |
| **PostgreSQL** | Full featured | Overkill, requires server |

### Rationale
- Single file, no server needed
- Fast reads/writes for session data
- SQL queries for filtering/reporting
- Python has built-in support
- Easy backup (copy one file)

### Trade-offs
- Single-writer limitation (not a problem for single user)
- No real-time sync (not needed)

---

## DD7: Frontend State Management - React Context

### Decision
Use React Context API for global state (no Redux/Zustand).

### Rationale
- Sufficient for app complexity
- No additional dependencies
- Familiar pattern for React developers
- Easy to add more contexts if needed

### Structure
```javascript
// SessionContext provides:
- currentSession
- selectedPhotos
- currentPhotoIndex
- saveSelection()
- loadSession()
```

### Trade-offs
- May need refactoring if state grows complex
- No time-travel debugging
- Acceptable for current scope

---

## DD8: Auto-Save - Debounced Real-Time

### Decision
Auto-save each category change with 500ms debounce.

### Algorithm
```javascript
const debouncedSave = useMemo(
    () => debounce(saveSelection, 500),
    [saveSelection]
);

const handleCategoryChange = (category) => {
    setLocalCategory(category);  // Instant UI update
    debouncedSave(photoId, category);  // Debounced API call
};
```

### Rationale
- No explicit "Save" button needed
- Can close browser anytime without data loss
- Debounce prevents excessive API calls during rapid changes
- Local state provides instant UI feedback

### Trade-offs
- Slightly more API calls than batch save
- Network errors need retry handling
- Acceptable for reliability gains

---

## DD9: Thumbnail Strategy - Lazy Generation with Caching

### Decision
Generate thumbnails on-demand and cache to disk.

### Algorithm
```python
def get_thumbnail(photo_path):
    cache_path = f".thumbnails/{hash(photo_path)}.jpg"
    if os.path.exists(cache_path):
        return cache_path
    
    # Generate 300px thumbnail
    img = Image.open(photo_path)
    img.thumbnail((300, 300))
    img.save(cache_path, "JPEG", quality=85)
    return cache_path
```

### Rationale
- First load may be slow, subsequent loads fast
- Disk cache survives app restarts
- 300px balances quality and size
- ~50KB per thumbnail × 3,452 = ~170MB cache

### Parameters
```python
THUMBNAIL_SIZE = (300, 300)
THUMBNAIL_QUALITY = 85
THUMBNAIL_DIR = ".thumbnails"
```

### Trade-offs
- Initial session creation slower (thumbnail generation)
- Uses disk space (~170MB for 3,452 photos)
- Could pre-generate all thumbnails in background

---

## DD10: Export Structure - Cluster-Based Folders

### Decision
Export maintains original structure with cluster-based naming.

### Output Structure
```
Selected_Photos/
├── Bride Haldi - 10:30 AM/
│   ├── photo001.jpg
│   ├── photo002.jpg
│   └── ...
├── Groom Entry - 05:00 PM/
│   ├── photo001.jpg
│   └── ...
└── Wedding Ceremony - 07:30 PM/
    └── ...
```

### Rationale
- Easy to navigate exported photos
- Cluster names provide context
- Maintains temporal organization
- Works well with photo album software

### Trade-offs
- File names reset (not original names)
- Could optionally keep original names

---

## DD11: API Design - REST with JSON

### Decision
Simple REST API with JSON payloads.

### Patterns
```
GET    /api/sessions              # List all
POST   /api/sessions              # Create
GET    /api/sessions/:id          # Get one
DELETE /api/sessions/:id          # Delete

POST   /api/sessions/:id/photos/:photoId/category
Body: { "category": "MUST_HAVE" }

GET    /api/photos/thumbnail/:id  # Binary image response
```

### Rationale
- Simple and well-understood
- Easy to debug (curl, browser)
- Sufficient for single-user local app
- No need for GraphQL complexity

### Trade-offs
- Multiple requests for complex operations
- No real-time updates (polling if needed)
- Acceptable for use case

---

## DD12: Testing Strategy - Pyramid

### Decision
Follow test pyramid: many unit tests, fewer integration, minimal E2E.

### Distribution
```
Unit Tests (70%)
├── Backend services
├── Utility functions
├── React components
└── Hooks

Integration Tests (25%)
├── API endpoints
├── Database operations
└── Component interactions

E2E Tests (5%)
└── Critical workflows only
```

### Rationale
- Fast feedback from unit tests
- Integration tests catch wiring issues
- E2E tests verify critical paths
- 80%+ coverage goal achievable

### Trade-offs
- E2E tests may miss UI edge cases
- Acceptable with manual testing supplement

---

## Decision Log

| ID | Decision | Date | Status |
|----|----------|------|--------|
| DD1 | DBSCAN for clustering | 2026-01-26 | Approved |
| DD2 | Laplacian for blur | 2026-01-26 | Approved |
| DD3 | Haar Cascades for faces | 2026-01-26 | Approved |
| DD4 | pHash for similarity | 2026-01-26 | Approved |
| DD5 | Weighted sampling | 2026-01-26 | Approved |
| DD6 | SQLite database | 2026-01-26 | Approved |
| DD7 | React Context | 2026-01-26 | Approved |
| DD8 | Debounced auto-save | 2026-01-26 | Approved |
| DD9 | Lazy thumbnail cache | 2026-01-26 | Approved |
| DD10 | Cluster-based export | 2026-01-26 | Approved |
| DD11 | REST API | 2026-01-26 | Approved |
| DD12 | Test pyramid | 2026-01-26 | Approved |
