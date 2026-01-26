# System Architecture

## High-Level Architecture

```mermaid
flowchart TB
    subgraph Client["🖥️ CLIENT (Browser)"]
        subgraph React["React Application"]
            SM[Session Manager]
            PV[Photo Viewer]
            CN[Cluster Navigator]
            CS[Category Selector]
            QF[Quality Filters]
            ED[Export Dialog]
        end
    end
    
    Client <-->|HTTP REST API| Server
    
    subgraph Server["⚙️ SERVER (Flask)"]
        subgraph API["API Layer"]
            A1["/api/sessions"]
            A2["/api/photos"]
            A3["/api/clusters"]
            A4["/api/export"]
        end
        
        subgraph Services["Service Layer"]
            S1[Photo Scanner]
            S2[Session Service]
            S3[Clustering Service]
            S4[Quality Analyzer]
            S5[Sampling Service]
            S6[Export Service]
        end
        
        subgraph Utils["Utility Layer"]
            U1[EXIF Reader]
            U2[Thumbnail Generator]
            U3[Cluster Naming]
        end
    end
    
    Server <--> DB[(SQLite Database)]
    Server <--> FS[("📁 File System<br/>Photos + Thumbnails")]
```

## Component Breakdown

### Frontend Components

| Component | Responsibility |
|-----------|---------------|
| `App.jsx` | Root component, routing, global state |
| `SessionSelector` | Create/resume/delete sessions |
| `PhotoViewer` | Display single photo with controls |
| `PhotoGrid` | Thumbnail grid for browsing |
| `CategorySelector` | Category buttons and indicators |
| `ClusterNavigator` | Navigate between clusters |
| `ClusterView` | Display cluster info and timeline |
| `QualityIndicators` | Show blur/face/similarity badges |
| `FilterControls` | Filter by quality attributes |
| `ProgressBar` | Show review progress |
| `SimilarPhotoGroup` | Stack of similar photos |
| `ExportDialog` | Export configuration and progress |
| `SamplingDashboard` | Visualize sampling breakdown |

### Backend Services

| Service | Responsibility |
|---------|---------------|
| `photo_scanner` | Scan directory, list photos |
| `thumbnail_generator` | Create/cache thumbnails |
| `session_service` | CRUD for sessions |
| `clustering_service` | DBSCAN clustering on timestamps |
| `quality_analyzer` | Blur and face detection |
| `similarity_detector` | Find duplicate photos |
| `quality_scorer` | Composite quality score |
| `sampling_service` | Select photos for review |
| `export_service` | Copy selected photos |

### Utility Modules

| Module | Responsibility |
|--------|---------------|
| `exif_reader` | Extract EXIF metadata from photos |
| `cluster_naming` | Generate human-readable cluster names |

## Data Flow

### Session Creation Flow

```mermaid
flowchart TD
    A[👤 User clicks 'New Session'] --> B[Create session in DB]
    B --> C[User defines segments]
    C --> D[Scan photo directories]
    D --> E[Read EXIF timestamps]
    D --> F[Generate thumbnails]
    E --> G[Run DBSCAN clustering]
    G --> H[Map clusters to segments]
    H --> I[Sample 500 priority photos]
    I --> J[Session ready for review]
    
    style A fill:#e1f5fe
    style J fill:#c8e6c9
```

### Photo Review Flow

```mermaid
flowchart TD
    A[Load photo from queue] --> B[Display with metadata]
    B --> C[Show quality indicators]
    C --> D{User presses key}
    D -->|1| E[Category = KEEP]
    D -->|2| F[Category = MAYBE]
    D -->|3| G[Category = DISCARD]
    D -->|4| H[Category = SKIP]
    E --> I[Auto-save to DB]
    F --> I
    G --> I
    H --> I
    I --> J{More photos?}
    J -->|Yes| K[Advance to next]
    K --> A
    J -->|No| L[Prompt: Review remaining or Export?]
    
    style E fill:#c8e6c9
    style F fill:#fff9c4
    style G fill:#ffcdd2
    style H fill:#e0e0e0
```

### Export Flow

```mermaid
flowchart TD
    A[👤 User clicks 'Export'] --> B[Show export dialog]
    B --> C[Select output directory]
    C --> D[Query 'KEEP' photos from DB]
    D --> E[Group by segment]
    E --> F[Create segment subfolders]
    F --> G["01_Pellukoduku/"]
    F --> H["02_Pellukuthuru/"]
    F --> I["03_Main_Ceremony/"]
    G --> J[Copy photos]
    H --> J
    I --> J
    J --> K[Generate manifest.json]
    K --> L[✅ Export complete]
    
    style L fill:#c8e6c9
```

## Project Structure

```
wedding-photo-selector/
├── backend/
│   ├── app.py                    # Flask app entry, API routes
│   ├── config.py                 # Configuration (paths, thresholds)
│   ├── requirements.txt          # Python dependencies
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── database.py           # SQLite connection, init
│   │   ├── session.py            # Session model
│   │   ├── photo.py              # Photo model
│   │   ├── cluster.py            # Cluster model
│   │   └── selection.py          # Photo selection model
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── photo_scanner.py      # Scan photos from directory
│   │   ├── thumbnail_generator.py # Generate thumbnails
│   │   ├── session_service.py    # Session CRUD
│   │   ├── clustering_service.py # DBSCAN clustering
│   │   ├── quality_analyzer.py   # Blur detection
│   │   ├── face_detector.py      # Face detection
│   │   ├── similarity_detector.py # Perceptual hashing
│   │   ├── quality_scorer.py     # Composite scoring
│   │   ├── sampling_service.py   # Smart sampling
│   │   └── export_service.py     # Export photos
│   │
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── exif_reader.py        # EXIF extraction
│   │   └── cluster_naming.py     # Name generation
│   │
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py           # Pytest fixtures
│   │   ├── test_photo_scanner.py
│   │   ├── test_exif_reader.py
│   │   ├── test_clustering.py
│   │   ├── test_quality.py
│   │   ├── test_sampling.py
│   │   ├── test_session.py
│   │   └── test_api.py
│   │
│   └── data/
│       ├── sessions.db           # SQLite database
│       └── .thumbnails/          # Thumbnail cache
│
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   │
│   ├── src/
│   │   ├── main.jsx              # Entry point
│   │   ├── App.jsx               # Root component
│   │   ├── App.css               # Global styles
│   │   │
│   │   ├── components/
│   │   │   ├── SessionSelector.jsx
│   │   │   ├── PhotoViewer.jsx
│   │   │   ├── PhotoGrid.jsx
│   │   │   ├── CategorySelector.jsx
│   │   │   ├── ClusterNavigator.jsx
│   │   │   ├── ClusterView.jsx
│   │   │   ├── QualityIndicators.jsx
│   │   │   ├── FilterControls.jsx
│   │   │   ├── ProgressBar.jsx
│   │   │   ├── SimilarPhotoGroup.jsx
│   │   │   ├── ExportDialog.jsx
│   │   │   └── SamplingDashboard.jsx
│   │   │
│   │   ├── context/
│   │   │   └── SessionContext.jsx
│   │   │
│   │   ├── hooks/
│   │   │   ├── useKeyboardNav.js
│   │   │   ├── useAutoSave.js
│   │   │   └── usePhotoNavigation.js
│   │   │
│   │   └── services/
│   │       ├── api.js            # Axios instance
│   │       ├── sessionService.js
│   │       ├── photoService.js
│   │       └── clusterService.js
│   │
│   └── tests/
│       ├── setup.js
│       ├── components/
│       │   ├── SessionSelector.test.jsx
│       │   ├── PhotoViewer.test.jsx
│       │   └── ...
│       └── hooks/
│           └── useKeyboardNav.test.js
│
├── docs/                         # This documentation
│
└── README.md                     # Project overview, setup
```

## Technology Stack

### Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.10+ | Runtime |
| Flask | 3.0 | Web framework |
| Flask-CORS | 4.0 | Cross-origin requests |
| SQLite | 3.x | Database |
| Pillow | 10.1 | Image processing |
| OpenCV | 4.8 | Face/blur detection |
| scikit-learn | 1.3 | DBSCAN clustering |
| NumPy | 1.26 | Numerical operations |
| imagehash | 4.3 | Perceptual hashing |
| piexif | 1.1 | EXIF reading |
| pytest | 7.4 | Testing |

### Frontend

| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.2 | UI framework |
| Vite | 5.0 | Build tool |
| Axios | 1.6 | HTTP client |
| Vitest | 1.0 | Testing |
| React Testing Library | 14.1 | Component testing |

## Deployment

### Development

```bash
# Terminal 1: Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
# Runs on http://localhost:5000

# Terminal 2: Frontend
cd frontend
npm install
npm run dev
# Runs on http://localhost:5173
```

### Production (Local)

```bash
# Build frontend
cd frontend
npm run build

# Copy build to backend static folder
# Run Flask with production server (gunicorn on Linux, waitress on Windows)
cd backend
pip install waitress
waitress-serve --port=5000 app:app
```

## Security Considerations

- **Local only:** No internet access required
- **File access:** Only reads from specified photo directory
- **No authentication:** Single user, local machine
- **Input validation:** Validate all file paths
- **Error handling:** Don't expose stack traces to client
