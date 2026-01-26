# Implementation Phases

Step-by-step build order with dependencies and checkpoints.

---

## Phase Overview

| Phase | Name | Duration | Deliverable |
|-------|------|----------|-------------|
| 1 | Foundation & MVP | Week 1 | Working photo selector |
| 2 | Intelligent Analysis | Week 2 | Smart clustering & sampling |
| 3 | Testing & Polish | Week 3 | Production-ready app |

---

## Phase 1: Foundation & MVP

### Goal
Build a working photo selector that can display photos, accept categories, save sessions, and export selections.

### Milestone 1.1: Project Setup (4 hours)

**Objective:** Initialize project with all tools configured.

**Tasks:**
- [ ] Create project directory structure
- [ ] Initialize Python virtual environment
- [ ] Create `requirements.txt` with dependencies
- [ ] Initialize React app with Vite
- [ ] Create `package.json` with dependencies
- [ ] Configure pytest and Vitest
- [ ] Create basic Flask app with health endpoint
- [ ] Create basic React app shell
- [ ] Verify both run successfully
- [ ] Create README with setup instructions

**Commands:**
```bash
# Backend setup
cd backend
python -m venv venv
venv\Scripts\activate
pip install flask flask-cors pillow pytest

# Frontend setup
cd frontend
npm create vite@latest . -- --template react
npm install axios
npm install -D vitest @testing-library/react
```

**Checkpoint:** Both servers start without errors.

---

### Milestone 1.2: Database & Models (3 hours)

**Objective:** Set up SQLite database and data models.

**Dependencies:** Milestone 1.1

**Tasks:**
- [ ] Create database initialization script
- [ ] Define Session model
- [ ] Define Photo model
- [ ] Define PhotoSelection model
- [ ] Create database connection utility
- [ ] Write tests for models
- [ ] Document model relationships

**Files to create:**
```
backend/
├── models/
│   ├── __init__.py
│   ├── database.py      # SQLite connection
│   ├── session.py       # Session CRUD
│   └── photo.py         # Photo CRUD
└── tests/
    └── test_models.py
```

**Checkpoint:** Can create/read sessions from database.

---

### Milestone 1.3: Photo Scanning (4 hours)

**Objective:** Scan directory and catalog all photos.

**Dependencies:** Milestone 1.2

**Tasks:**
- [ ] Create photo scanner service
- [ ] Recursively find all JPG files
- [ ] Extract file metadata (size, modified date)
- [ ] Create EXIF reader utility
- [ ] Extract timestamps from EXIF
- [ ] Handle missing EXIF gracefully
- [ ] Store photos in database
- [ ] Write unit tests
- [ ] Add progress logging

**Files to create:**
```
backend/
├── services/
│   └── photo_scanner.py
├── utils/
│   └── exif_reader.py
└── tests/
    ├── test_photo_scanner.py
    └── test_exif_reader.py
```

**Checkpoint:** Can scan wedding photos folder and list all 3,452 photos with timestamps.

---

### Milestone 1.4: Thumbnail Generation (3 hours)

**Objective:** Generate and cache thumbnails for fast display.

**Dependencies:** Milestone 1.3

**Tasks:**
- [ ] Create thumbnail generator service
- [ ] Generate 300px thumbnails with Pillow
- [ ] Create `.thumbnails` cache directory
- [ ] Cache thumbnails by file hash
- [ ] Skip generation if cached
- [ ] Handle image read errors
- [ ] Write tests

**Files to create:**
```
backend/
├── services/
│   └── thumbnail_generator.py
└── tests/
    └── test_thumbnail.py
```

**Checkpoint:** Can generate thumbnails for sample photos.

---

### Milestone 1.5: Basic API (4 hours)

**Objective:** Create REST API endpoints for sessions and photos.

**Dependencies:** Milestones 1.3, 1.4

**Tasks:**
- [ ] Create session endpoints (list, create, get, delete)
- [ ] Create photo list endpoint
- [ ] Create thumbnail endpoint
- [ ] Create category update endpoint
- [ ] Add CORS configuration
- [ ] Add error handling middleware
- [ ] Write API tests
- [ ] Document endpoints

**API Endpoints:**
```
GET    /api/health
GET    /api/sessions
POST   /api/sessions
GET    /api/sessions/:id
DELETE /api/sessions/:id
GET    /api/sessions/:id/photos
GET    /api/photos/:id/thumbnail
PUT    /api/photos/:id/category
```

**Checkpoint:** Can call all endpoints via curl/Postman.

---

### Milestone 1.6: Basic React UI (6 hours)

**Objective:** Create basic photo display and navigation UI.

**Dependencies:** Milestone 1.5

**Tasks:**
- [ ] Create SessionSelector component
- [ ] Create PhotoViewer component
- [ ] Create PhotoGrid component
- [ ] Create CategorySelector component
- [ ] Set up SessionContext
- [ ] Create API service layer
- [ ] Connect components to API
- [ ] Basic CSS styling
- [ ] Write component tests

**Files to create:**
```
frontend/src/
├── components/
│   ├── SessionSelector.jsx
│   ├── PhotoViewer.jsx
│   ├── PhotoGrid.jsx
│   └── CategorySelector.jsx
├── context/
│   └── SessionContext.jsx
├── services/
│   └── api.js
└── tests/
    └── components/
```

**Checkpoint:** Can view photos and see category buttons.

---

### Milestone 1.7: Keyboard Navigation (3 hours)

**Objective:** Enable keyboard shortcuts for fast review.

**Dependencies:** Milestone 1.6

**Tasks:**
- [ ] Create useKeyboardNav hook
- [ ] Implement arrow key navigation
- [ ] Implement number keys for categories
- [ ] Implement space for fullscreen
- [ ] Implement escape to exit
- [ ] Add keyboard shortcut hints in UI
- [ ] Write hook tests

**Keyboard Shortcuts:**
```
← → : Navigate photos
1-4 : Set category
Space : Toggle fullscreen
Escape : Exit fullscreen
```

**Checkpoint:** Can navigate and categorize using only keyboard.

---

### Milestone 1.8: Session Persistence (4 hours)

**Objective:** Save selections and resume sessions.

**Dependencies:** Milestone 1.7

**Tasks:**
- [ ] Implement auto-save with debouncing
- [ ] Create useAutoSave hook
- [ ] Save current position on navigate
- [ ] Resume from last position
- [ ] Add save status indicator
- [ ] Handle save errors
- [ ] Write tests

**Checkpoint:** Can close browser and resume from same photo.

---

### Milestone 1.9: Export (3 hours)

**Objective:** Export selected photos to folder.

**Dependencies:** Milestone 1.8

**Tasks:**
- [ ] Create export service
- [ ] Copy selected photos to output folder
- [ ] Maintain folder structure
- [ ] Generate manifest JSON
- [ ] Create ExportDialog component
- [ ] Add export button
- [ ] Show progress during export
- [ ] Write tests

**Checkpoint:** Can export selected photos to new folder.

---

### Milestone 1.10: MVP Testing (3 hours)

**Objective:** Ensure MVP is stable and complete.

**Dependencies:** All Phase 1 milestones

**Tasks:**
- [ ] Run all backend tests
- [ ] Run all frontend tests
- [ ] Test with real wedding photos
- [ ] Fix any bugs found
- [ ] Measure performance
- [ ] Document any known issues

**Checkpoint:** Complete workflow works end-to-end.

---

## Phase 2: Intelligent Analysis

### Goal
Add clustering, quality analysis, and smart sampling to reduce review from 3,452 to ~500 photos.

### Milestone 2.1: DBSCAN Clustering (6 hours)

**Objective:** Cluster photos by timestamp using DBSCAN.

**Dependencies:** Phase 1 complete

**Tasks:**
- [ ] Install scikit-learn
- [ ] Create clustering service
- [ ] Implement DBSCAN on timestamps
- [ ] Handle outlier photos
- [ ] Generate cluster names
- [ ] Store clusters in database
- [ ] Add Cluster model
- [ ] Update API with cluster endpoints
- [ ] Write comprehensive tests
- [ ] Document algorithm

**Checkpoint:** 3,452 photos grouped into ~10 meaningful clusters.

---

### Milestone 2.2: Cluster UI (4 hours)

**Objective:** Add cluster navigation to frontend.

**Dependencies:** Milestone 2.1

**Tasks:**
- [ ] Create ClusterNavigator component
- [ ] Create ClusterCard component
- [ ] Add cluster timeline visualization
- [ ] Implement cluster name editing
- [ ] Navigate between clusters
- [ ] Show cluster statistics
- [ ] Add up/down keyboard shortcuts
- [ ] Write component tests

**Checkpoint:** Can see and navigate between clusters.

---

### Milestone 2.3: Blur Detection (4 hours)

**Objective:** Detect and flag blurry photos.

**Dependencies:** Milestone 2.1

**Tasks:**
- [ ] Install opencv-python
- [ ] Create quality analyzer service
- [ ] Implement Laplacian variance blur detection
- [ ] Calibrate threshold with sample photos
- [ ] Store blur scores in database
- [ ] Add PhotoAnalysis model
- [ ] Update API to include blur info
- [ ] Write tests

**Checkpoint:** Blurry photos correctly identified.

---

### Milestone 2.4: Face Detection (4 hours)

**Objective:** Detect faces to prioritize photos with people.

**Dependencies:** Milestone 2.3

**Tasks:**
- [ ] Create face detector service
- [ ] Implement Haar Cascade detection
- [ ] Store face counts in database
- [ ] Update API to include face info
- [ ] Write tests
- [ ] Document detection limitations

**Checkpoint:** Face counts accurate for sample photos.

---

### Milestone 2.5: Similar Photo Detection (4 hours)

**Objective:** Find and group duplicate/similar photos.

**Dependencies:** Milestone 2.3

**Tasks:**
- [ ] Install imagehash
- [ ] Create similarity detector service
- [ ] Compute perceptual hashes
- [ ] Group similar photos
- [ ] Identify best in each group
- [ ] Store in database
- [ ] Update API with similar groups
- [ ] Write tests

**Checkpoint:** Burst shots grouped correctly.

---

### Milestone 2.6: Quality Scoring (3 hours)

**Objective:** Calculate composite quality score.

**Dependencies:** Milestones 2.3, 2.4, 2.5

**Tasks:**
- [ ] Create quality scorer service
- [ ] Combine blur, faces, uniqueness
- [ ] Normalize to 0-100 scale
- [ ] Store in database
- [ ] Update API with quality scores
- [ ] Write tests

**Checkpoint:** All photos have quality scores.

---

### Milestone 2.7: Smart Sampling (6 hours)

**Objective:** Select ~500 representative photos for review.

**Dependencies:** Milestones 2.1, 2.6

**Tasks:**
- [ ] Create sampling service
- [ ] Calculate cluster importance
- [ ] Allocate samples proportionally
- [ ] Select highest quality photos
- [ ] Handle similar photo groups
- [ ] Adjust to target count
- [ ] Store sampled flags in database
- [ ] Add sampling API endpoint
- [ ] Create SamplingDashboard component
- [ ] Write comprehensive tests
- [ ] Document algorithm

**Checkpoint:** ~500 photos selected covering all clusters.

---

### Milestone 2.8: Quality Indicators UI (3 hours)

**Objective:** Display quality info in frontend.

**Dependencies:** Milestones 2.6, 2.7

**Tasks:**
- [ ] Create QualityIndicators component
- [ ] Show blur warning badge
- [ ] Show face count badge
- [ ] Show quality score
- [ ] Create SimilarPhotoGroup component
- [ ] Add filter controls
- [ ] Write component tests

**Checkpoint:** Quality info visible on photos.

---

### Milestone 2.9: Analysis Pipeline (4 hours)

**Objective:** Run complete analysis on session creation.

**Dependencies:** All Phase 2 milestones

**Tasks:**
- [ ] Create analysis orchestrator
- [ ] Chain: scan → cluster → analyze → sample
- [ ] Add progress reporting
- [ ] Handle errors gracefully
- [ ] Add WebSocket for progress (optional)
- [ ] Update session status through pipeline
- [ ] Write integration tests

**Checkpoint:** New session runs full analysis automatically.

---

### Milestone 2.10: Phase 2 Testing (4 hours)

**Objective:** Ensure Phase 2 features work correctly.

**Dependencies:** Milestone 2.9

**Tasks:**
- [ ] Test clustering with real photos
- [ ] Verify blur detection accuracy
- [ ] Verify face detection accuracy
- [ ] Test similarity grouping
- [ ] Test sampling coverage
- [ ] Measure analysis performance
- [ ] Fix any bugs
- [ ] Achieve 80% test coverage

**Checkpoint:** Smart selection reduces review to ~500 photos.

---

## Phase 3: Testing & Polish

### Goal
Ensure app is production-ready with comprehensive tests and documentation.

### Milestone 3.1: Backend Testing (4 hours)

**Tasks:**
- [ ] Achieve 80%+ code coverage
- [ ] Add edge case tests
- [ ] Add integration tests
- [ ] Add performance tests
- [ ] Fix any failing tests

---

### Milestone 3.2: Frontend Testing (4 hours)

**Tasks:**
- [ ] Achieve 70%+ code coverage
- [ ] Add component interaction tests
- [ ] Add hook tests
- [ ] Add service tests
- [ ] Fix any failing tests

---

### Milestone 3.3: End-to-End Testing (4 hours)

**Tasks:**
- [ ] Test complete workflow manually
- [ ] Create session, review photos, export
- [ ] Test resume functionality
- [ ] Test edge cases (empty folders, etc.)
- [ ] Document any issues

---

### Milestone 3.4: Performance Optimization (4 hours)

**Tasks:**
- [ ] Profile backend performance
- [ ] Optimize slow queries
- [ ] Add caching where needed
- [ ] Profile frontend performance
- [ ] Add lazy loading
- [ ] Verify smooth navigation

---

### Milestone 3.5: Documentation (4 hours)

**Tasks:**
- [ ] Complete inline code documentation
- [ ] Create USER_GUIDE.md
- [ ] Create DEVELOPER_GUIDE.md
- [ ] Update README
- [ ] Document all keyboard shortcuts
- [ ] Add troubleshooting section

---

### Milestone 3.6: Final Review (2 hours)

**Tasks:**
- [ ] Review all code for quality
- [ ] Review all tests pass
- [ ] Review documentation complete
- [ ] Final test with wedding photos
- [ ] Create release notes

---

## Dependency Graph

```
Phase 1:
1.1 Setup
 ↓
1.2 Database ──→ 1.3 Scanner ──→ 1.4 Thumbnails
                      ↓                ↓
                 1.5 API ←─────────────┘
                      ↓
                 1.6 React UI
                      ↓
                 1.7 Keyboard Nav
                      ↓
                 1.8 Persistence
                      ↓
                 1.9 Export
                      ↓
                 1.10 MVP Testing

Phase 2:
Phase 1 Complete
       ↓
2.1 Clustering ──→ 2.2 Cluster UI
       ↓
2.3 Blur Detection
       ↓
2.4 Face Detection
       ↓
2.5 Similarity Detection
       ↓
2.6 Quality Scoring
       ↓
2.7 Smart Sampling ──→ 2.8 Quality UI
       ↓
2.9 Analysis Pipeline
       ↓
2.10 Phase 2 Testing

Phase 3:
Phase 2 Complete
       ↓
3.1 Backend Tests ─┬─→ 3.3 E2E Tests
3.2 Frontend Tests ┘         ↓
                        3.4 Performance
                             ↓
                        3.5 Documentation
                             ↓
                        3.6 Final Review
```

---

## Success Checklist

### Phase 1 Complete When:
- [ ] Can create new session
- [ ] Can view all photos
- [ ] Can navigate with keyboard
- [ ] Can assign categories
- [ ] Selections auto-save
- [ ] Can resume session
- [ ] Can export to folder
- [ ] All tests pass

### Phase 2 Complete When:
- [ ] Photos clustered into ~10 groups
- [ ] Blur detection identifies blurry photos
- [ ] Face detection counts faces
- [ ] Similar photos grouped
- [ ] Quality scores calculated
- [ ] Sampling reduces to ~500 photos
- [ ] Cluster UI works
- [ ] All tests pass (80%+ coverage)

### Phase 3 Complete When:
- [ ] 80%+ test coverage
- [ ] Documentation complete
- [ ] Performance acceptable
- [ ] No critical bugs
- [ ] Successfully reviewed wedding photos
- [ ] Exported final selection
