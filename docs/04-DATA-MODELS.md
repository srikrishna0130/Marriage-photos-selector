# Data Models

## Database Schema (SQLite)

### Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────────┐
│    sessions     │       │       photos        │
├─────────────────┤       ├─────────────────────┤
│ id (PK)         │───┐   │ id (PK)             │
│ name            │   │   │ session_id (FK)     │──┐
│ photo_dir       │   │   │ file_path           │  │
│ created_at      │   │   │ filename            │  │
│ updated_at      │   │   │ folder              │  │
│ status          │   │   │ timestamp           │  │
│ total_photos    │   │   │ file_size           │  │
│ reviewed_count  │   │   │ width               │  │
│ settings_json   │   │   │ height              │  │
└─────────────────┘   │   │ camera_model        │  │
                      │   │ cluster_id (FK)     │──│──┐
                      │   └─────────────────────┘  │  │
                      │                            │  │
                      │   ┌─────────────────────┐  │  │
                      │   │   photo_analysis    │  │  │
                      │   ├─────────────────────┤  │  │
                      │   │ id (PK)             │  │  │
                      └───│ photo_id (FK)       │──┘  │
                          │ blur_score          │     │
                          │ is_blurry           │     │
                          │ face_count          │     │
                          │ quality_score       │     │
                          │ perceptual_hash     │     │
                          │ similar_group_id    │     │
                          └─────────────────────┘     │
                                                      │
┌─────────────────────┐       ┌─────────────────────┐ │
│  photo_selections   │       │      clusters       │ │
├─────────────────────┤       ├─────────────────────┤ │
│ id (PK)             │       │ id (PK)             │─┘
│ session_id (FK)     │───┐   │ session_id (FK)     │───┐
│ photo_id (FK)       │──┐│   │ name                │   │
│ category            │  ││   │ auto_name           │   │
│ is_sampled          │  ││   │ start_time          │   │
│ reviewed_at         │  ││   │ end_time            │   │
│ notes               │  ││   │ photo_count         │   │
└─────────────────────┘  ││   │ sampled_count       │   │
                         ││   │ importance_score    │   │
                         ││   │ folder_source       │   │
                         ││   └─────────────────────┘   │
                         ││                             │
                         │└─────────────────────────────┘
                         └──────────────────────────────
```

---

## Table Definitions

### sessions

Primary table for review sessions.

```sql
CREATE TABLE sessions (
    id              TEXT PRIMARY KEY,           -- UUID
    name            TEXT NOT NULL,              -- User-given or auto-generated name
    photo_dir       TEXT NOT NULL,              -- Source directory path
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    status          TEXT DEFAULT 'created',     -- created, analyzing, ready, completed
    total_photos    INTEGER DEFAULT 0,
    reviewed_count  INTEGER DEFAULT 0,
    settings_json   TEXT                        -- JSON blob for session settings
);

-- Indexes
CREATE INDEX idx_sessions_status ON sessions(status);
CREATE INDEX idx_sessions_updated ON sessions(updated_at DESC);
```

**Status Values:**
- `created` - Session created, not yet analyzed
- `analyzing` - Running clustering/quality analysis
- `ready` - Analysis complete, ready for review
- `completed` - User finished review

**settings_json Example:**
```json
{
    "target_sample_count": 500,
    "min_per_cluster": 5,
    "blur_threshold": 100,
    "similarity_threshold": 10,
    "cluster_epsilon_minutes": 20
}
```

---

### photos

All photos in a session with metadata.

```sql
CREATE TABLE photos (
    id              TEXT PRIMARY KEY,           -- UUID
    session_id      TEXT NOT NULL,              -- FK to sessions
    file_path       TEXT NOT NULL,              -- Full path to file
    filename        TEXT NOT NULL,              -- Just filename
    folder          TEXT,                       -- Parent folder name
    timestamp       DATETIME,                   -- EXIF or file timestamp
    file_size       INTEGER,                    -- Bytes
    width           INTEGER,                    -- Pixels
    height          INTEGER,                    -- Pixels
    camera_model    TEXT,                       -- From EXIF
    cluster_id      TEXT,                       -- FK to clusters
    
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (cluster_id) REFERENCES clusters(id)
);

-- Indexes
CREATE INDEX idx_photos_session ON photos(session_id);
CREATE INDEX idx_photos_cluster ON photos(cluster_id);
CREATE INDEX idx_photos_timestamp ON photos(timestamp);
CREATE UNIQUE INDEX idx_photos_path ON photos(session_id, file_path);
```

---

### photo_analysis

Quality analysis results for each photo.

```sql
CREATE TABLE photo_analysis (
    id              TEXT PRIMARY KEY,           -- UUID
    photo_id        TEXT NOT NULL UNIQUE,       -- FK to photos
    blur_score      REAL,                       -- Laplacian variance (higher = sharper)
    is_blurry       BOOLEAN DEFAULT FALSE,      -- Below threshold?
    face_count      INTEGER DEFAULT 0,          -- Number of faces detected
    quality_score   REAL,                       -- Composite 0-100 score
    perceptual_hash TEXT,                       -- pHash as hex string
    similar_group_id TEXT,                      -- Groups similar photos together
    
    FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX idx_analysis_photo ON photo_analysis(photo_id);
CREATE INDEX idx_analysis_quality ON photo_analysis(quality_score DESC);
CREATE INDEX idx_analysis_similar ON photo_analysis(similar_group_id);
CREATE INDEX idx_analysis_blurry ON photo_analysis(is_blurry);
```

---

### clusters

Time-based photo clusters.

```sql
CREATE TABLE clusters (
    id              TEXT PRIMARY KEY,           -- UUID
    session_id      TEXT NOT NULL,              -- FK to sessions
    name            TEXT,                       -- User-editable name
    auto_name       TEXT,                       -- Auto-generated name
    start_time      DATETIME,                   -- Earliest photo timestamp
    end_time        DATETIME,                   -- Latest photo timestamp
    photo_count     INTEGER DEFAULT 0,          -- Total photos in cluster
    sampled_count   INTEGER DEFAULT 0,          -- How many sampled for review
    importance_score REAL DEFAULT 0,            -- For sampling priority
    folder_source   TEXT,                       -- Most common folder in cluster
    
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX idx_clusters_session ON clusters(session_id);
CREATE INDEX idx_clusters_time ON clusters(start_time);
CREATE INDEX idx_clusters_importance ON clusters(importance_score DESC);
```

---

### photo_selections

User's category selections.

```sql
CREATE TABLE photo_selections (
    id              TEXT PRIMARY KEY,           -- UUID
    session_id      TEXT NOT NULL,              -- FK to sessions
    photo_id        TEXT NOT NULL,              -- FK to photos
    category        TEXT,                       -- MUST_HAVE, GOOD, MAYBE, DISCARD, NULL
    is_sampled      BOOLEAN DEFAULT FALSE,      -- In sample set?
    reviewed_at     DATETIME,                   -- When user reviewed
    notes           TEXT,                       -- Optional user notes
    
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE,
    UNIQUE(session_id, photo_id)
);

-- Indexes
CREATE INDEX idx_selections_session ON photo_selections(session_id);
CREATE INDEX idx_selections_category ON photo_selections(category);
CREATE INDEX idx_selections_sampled ON photo_selections(is_sampled);
```

**Category Values:**
- `MUST_HAVE` - Essential photos
- `GOOD` - Include in selection
- `MAYBE` - Borderline, review later
- `DISCARD` - Exclude
- `NULL` - Not yet reviewed

---

## Python Data Classes

### Session Model

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

class SessionStatus(Enum):
    CREATED = "created"
    ANALYZING = "analyzing"
    READY = "ready"
    COMPLETED = "completed"

@dataclass
class Session:
    """
    Represents a photo review session.
    
    Attributes:
        id: Unique identifier (UUID)
        name: Display name for session
        photo_dir: Source directory for photos
        status: Current session status
        total_photos: Count of all photos
        reviewed_count: Photos user has reviewed
        settings: Configuration dict
    """
    id: str
    name: str
    photo_dir: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    status: SessionStatus = SessionStatus.CREATED
    total_photos: int = 0
    reviewed_count: int = 0
    settings: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            "id": self.id,
            "name": self.name,
            "photo_dir": self.photo_dir,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "status": self.status.value,
            "total_photos": self.total_photos,
            "reviewed_count": self.reviewed_count,
            "settings": self.settings
        }
```

### Photo Model

```python
@dataclass
class Photo:
    """
    Represents a photo file with metadata.
    
    Attributes:
        id: Unique identifier
        session_id: Parent session
        file_path: Full path to image file
        filename: Just the filename
        folder: Parent folder name (for categorization)
        timestamp: When photo was taken (EXIF or file time)
        cluster_id: Assigned cluster
    """
    id: str
    session_id: str
    file_path: str
    filename: str
    folder: Optional[str] = None
    timestamp: Optional[datetime] = None
    file_size: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    camera_model: Optional[str] = None
    cluster_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "file_path": self.file_path,
            "filename": self.filename,
            "folder": self.folder,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "file_size": self.file_size,
            "width": self.width,
            "height": self.height,
            "camera_model": self.camera_model,
            "cluster_id": self.cluster_id
        }
```

### PhotoAnalysis Model

```python
@dataclass
class PhotoAnalysis:
    """
    Quality analysis results for a photo.
    
    Attributes:
        blur_score: Laplacian variance (higher = sharper)
        is_blurry: True if below threshold
        face_count: Number of faces detected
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
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "photo_id": self.photo_id,
            "blur_score": self.blur_score,
            "is_blurry": self.is_blurry,
            "face_count": self.face_count,
            "quality_score": self.quality_score,
            "perceptual_hash": self.perceptual_hash,
            "similar_group_id": self.similar_group_id
        }
```

### Cluster Model

```python
@dataclass
class Cluster:
    """
    Time-based photo cluster.
    
    Attributes:
        name: User-editable display name
        auto_name: System-generated name
        start_time: Earliest photo in cluster
        end_time: Latest photo in cluster
        photo_count: Total photos
        sampled_count: Photos selected for review
        importance_score: For sampling priority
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
    
    def to_dict(self) -> Dict[str, Any]:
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
```

### Category Enum

```python
class Category(Enum):
    """
    Photo category for selection.
    
    Values ordered by priority for export.
    """
    MUST_HAVE = "MUST_HAVE"   # Essential photos
    GOOD = "GOOD"             # Include in selection
    MAYBE = "MAYBE"           # Borderline
    DISCARD = "DISCARD"       # Exclude
    
    @classmethod
    def exportable(cls) -> list:
        """Categories to include in default export."""
        return [cls.MUST_HAVE, cls.GOOD]
```

### PhotoSelection Model

```python
@dataclass
class PhotoSelection:
    """
    User's selection for a photo.
    
    Attributes:
        category: Selected category (or None if unreviewed)
        is_sampled: In the sample set for review
        reviewed_at: When user reviewed
        notes: Optional user notes
    """
    id: str
    session_id: str
    photo_id: str
    category: Optional[Category] = None
    is_sampled: bool = False
    reviewed_at: Optional[datetime] = None
    notes: Optional[str] = None
    
    @property
    def is_reviewed(self) -> bool:
        return self.category is not None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "photo_id": self.photo_id,
            "category": self.category.value if self.category else None,
            "is_sampled": self.is_sampled,
            "is_reviewed": self.is_reviewed,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "notes": self.notes
        }
```

---

## TypeScript Interfaces (Frontend)

```typescript
// types.ts

export type SessionStatus = 'created' | 'analyzing' | 'ready' | 'completed';
export type Category = 'MUST_HAVE' | 'GOOD' | 'MAYBE' | 'DISCARD';

export interface Session {
    id: string;
    name: string;
    photo_dir: string;
    created_at: string;  // ISO datetime
    updated_at: string;
    status: SessionStatus;
    total_photos: number;
    reviewed_count: number;
    settings: SessionSettings;
}

export interface SessionSettings {
    target_sample_count: number;
    min_per_cluster: number;
    blur_threshold: number;
    similarity_threshold: number;
    cluster_epsilon_minutes: number;
}

export interface Photo {
    id: string;
    session_id: string;
    file_path: string;
    filename: string;
    folder: string | null;
    timestamp: string | null;
    file_size: number | null;
    width: number | null;
    height: number | null;
    camera_model: string | null;
    cluster_id: string | null;
}

export interface PhotoAnalysis {
    id: string;
    photo_id: string;
    blur_score: number | null;
    is_blurry: boolean;
    face_count: number;
    quality_score: number | null;
    perceptual_hash: string | null;
    similar_group_id: string | null;
}

export interface Cluster {
    id: string;
    session_id: string;
    name: string | null;
    auto_name: string | null;
    display_name: string;
    start_time: string | null;
    end_time: string | null;
    duration_minutes: number | null;
    photo_count: number;
    sampled_count: number;
    importance_score: number;
    folder_source: string | null;
}

export interface PhotoSelection {
    id: string;
    session_id: string;
    photo_id: string;
    category: Category | null;
    is_sampled: boolean;
    is_reviewed: boolean;
    reviewed_at: string | null;
    notes: string | null;
}

// Combined photo with analysis and selection
export interface PhotoWithDetails extends Photo {
    analysis: PhotoAnalysis | null;
    selection: PhotoSelection | null;
    thumbnail_url: string;
    similar_photos?: PhotoWithDetails[];
}

// Cluster with its photos
export interface ClusterWithPhotos extends Cluster {
    photos: PhotoWithDetails[];
    sampled_photos: PhotoWithDetails[];
}
```

---

## API Response Types

```typescript
// api-types.ts

export interface SessionListResponse {
    sessions: Session[];
    total: number;
}

export interface SessionDetailResponse extends Session {
    clusters: Cluster[];
    progress: {
        total_photos: number;
        sampled_count: number;
        reviewed_count: number;
        by_category: {
            MUST_HAVE: number;
            GOOD: number;
            MAYBE: number;
            DISCARD: number;
        };
    };
}

export interface PhotoListResponse {
    photos: PhotoWithDetails[];
    total: number;
    page: number;
    per_page: number;
}

export interface ClusterListResponse {
    clusters: ClusterWithPhotos[];
    total: number;
}

export interface SamplingResponse {
    sampled_photos: string[];  // Photo IDs
    cluster_breakdown: {
        [cluster_id: string]: {
            allocated: number;
            cluster_size: number;
            importance: number;
        };
    };
    total_sampled: number;
}

export interface ExportResponse {
    success: boolean;
    exported_count: number;
    output_dir: string;
    manifest_path: string;
    errors: string[];
}
```
