# Requirements Specification

## Problem Statement

User has **3,452 wedding photos** across multiple folders representing wedding segments:
- `bride haldi/` - Bride's haldi ceremony
- `groom haldi/` - Groom's haldi ceremony  
- `groom entry/` - Groom's baraat entry
- `wedding Photos/` - Main wedding ceremony and reception

**Goal:** Select 200-300 best photos that represent all major moments, using intelligent clustering and a two-phase review process.

## Constraints

| Constraint | Value |
|------------|-------|
| Total photos | 3,452 |
| Photo format | JPG only |
| Target selection | 200-300 photos |
| Priority sample size | 500 photos (first pass) |
| Remaining photos | Smart-ordered (second pass) |
| Photo location | `C:\Users\srikr\OneDrive\Documents\Marriage\Marriage Photos` |

## User Journey

```mermaid
flowchart TD
    A[🚀 Start New Session] --> B[📁 Load Photos from Folders]
    B --> C[✏️ Define Event Segments Upfront]
    C --> D[⚙️ Run DBSCAN Timestamp Clustering]
    D --> E[🗺️ Map Clusters to User Segments]
    E --> F[📸 Review Priority Photos - 500 samples]
    
    F --> G{Categorize Photo}
    G -->|1 - Keep| H[Mark for Export]
    G -->|2 - Maybe| I[Flag for Later]
    G -->|3 - Discard| J[Skip Photo]
    G -->|4 - Skip| K[Review Later]
    
    H --> L{More priority photos?}
    I --> L
    J --> L
    K --> L
    
    L -->|Yes| F
    L -->|No, 500 done| M{Review remaining?}
    
    M -->|Yes| N[📸 Review Remaining - Smart Order]
    M -->|No, skip| P
    
    N --> O{More photos?}
    O -->|Yes| N
    O -->|No| P
    
    P[📦 Export Selected Photos] --> Q[Create Segment Subfolders]
    Q --> R[Copy 'Keep' Photos to Subfolders]
    R --> S[✅ Session Complete]
```

## Review Flow Explained

### Phase 1: Priority Review (500 photos)
- DBSCAN clusters photos by timestamp
- Stratified sampling selects 500 representative photos
- User reviews these first (highest importance)

### Phase 2: Remaining Review (optional)
- Remaining photos presented in smart order
- Clusters with more unreviewed photos shown first
- User can stop anytime and export

### What Happens to Categories

| Category | Action |
|----------|--------|
| **Keep** | Exported to segment subfolders |
| **Maybe** | Optionally exported to separate folder |
| **Discard** | Not exported |
| **Skip** | Remains unreviewed, can revisit |

## Functional Requirements

### FR1: Photo Management
- **FR1.1:** Scan photos from specified directory recursively
- **FR1.2:** Extract EXIF metadata (timestamp, camera info)
- **FR1.3:** Generate and cache thumbnails for fast display
- **FR1.4:** Display photos in web interface

### FR2: Session Management
- **FR2.1:** Create new review sessions
- **FR2.2:** Resume existing sessions
- **FR2.3:** List all sessions with progress stats
- **FR2.4:** Delete unwanted sessions
- **FR2.5:** Auto-save selections in real-time

### FR3: Event Segment Management
- **FR3.1:** User defines segment names upfront before clustering
  - Examples: Pellukoduku, Pellukuthuru, Edurukollu, Main Ceremony
- **FR3.2:** Map auto-detected clusters to user-defined segments
- **FR3.3:** Allow renaming segments at any time
- **FR3.4:** Segments determine export folder structure

### FR4: Photo Categorization
- **FR4.1:** Four category system:
  - `KEEP` - Selected for export
  - `MAYBE` - Uncertain, review later or export separately
  - `DISCARD` - Not exported
  - `SKIP` - Not yet reviewed
- **FR4.2:** Keyboard shortcuts for quick categorization (1-4 keys)
- **FR4.3:** Visual indicators for current category
- **FR4.4:** Category counts shown in progress bar

### FR5: Intelligent Clustering
- **FR4.1:** Cluster photos by timestamp using DBSCAN algorithm
- **FR4.2:** Auto-generate cluster names from folder + time
- **FR4.3:** Allow manual editing of cluster names
- **FR4.4:** Display cluster statistics (size, time range)

### FR5: Quality Analysis
- **FR5.1:** Detect blurry photos using Laplacian variance
- **FR5.2:** Detect faces using OpenCV Haar Cascades
- **FR5.3:** Find similar/duplicate photos using perceptual hashing
- **FR5.4:** Calculate composite quality score

### FR6: Smart Sampling & Review
- **FR6.1:** Sample 500 priority photos from all clusters (Phase 1)
- **FR6.2:** Weight sampling by cluster importance (size, quality)
- **FR6.3:** Ensure coverage across all clusters (min 5 per cluster)
- **FR6.4:** After priority review, show remaining photos in smart order (Phase 2)
- **FR6.5:** Allow skipping Phase 2 and proceeding to export

### FR7: Navigation & UI
- **FR7.1:** Keyboard navigation (arrow keys, number keys)
- **FR7.2:** Mouse/click interface
- **FR7.3:** Progress tracking (reviewed count, selections per category)
- **FR7.4:** Filter by quality indicators (blurry, has faces)
- **FR7.5:** Group similar photos together

### FR9: Export
- **FR9.1:** Create subfolders per user-defined segment
  - Example: `01_Pellukoduku/`, `02_Pellukuthuru/`, etc.
- **FR9.2:** Copy 'Keep' photos to segment subfolders
- **FR9.3:** Optionally export 'Maybe' photos to separate folder
- **FR9.4:** Preserve segment ordering (numbered prefixes)
- **FR9.5:** Generate manifest JSON with export summary

## Non-Functional Requirements

### NFR1: Performance
- Photo grid loads in < 2 seconds
- Navigation between photos < 100ms
- Thumbnail generation uses caching
- Handle 3,452 photos without lag

### NFR2: Usability
- Keyboard shortcuts for all common actions
- Clear progress indicators
- Resume from exact position
- No data loss on close

### NFR3: Maintainability
- Clear inline documentation
- Modular code structure
- Comprehensive unit tests (80%+ coverage)
- Easy to modify 6+ months later

### NFR4: Reliability
- Auto-save prevents data loss
- Handle missing EXIF gracefully
- Graceful error handling
- Works offline (local files only)

## Detailed User Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant App as Application
    participant FS as File System
    
    U->>App: Start New Session
    U->>App: Select Photo Folders
    App->>FS: Scan for JPG files
    FS-->>App: Return 3,452 photos
    
    U->>App: Define Segments (Pellukoduku, etc.)
    App->>App: Extract EXIF timestamps
    App->>App: Run DBSCAN clustering
    App->>App: Map clusters to segments
    App->>App: Sample 500 priority photos
    
    loop Phase 1: Priority Review (500 photos)
        App->>U: Show photo with metadata
        U->>App: Press 1/2/3/4 (Keep/Maybe/Discard/Skip)
        App->>App: Auto-save category
    end
    
    U->>App: Continue to remaining photos?
    
    alt Yes - Review Remaining
        loop Phase 2: Remaining Photos
            App->>U: Show photo (smart order)
            U->>App: Categorize photo
        end
    end
    
    U->>App: Export Selected
    App->>FS: Create segment subfolders
    App->>FS: Copy 'Keep' photos
    App-->>U: Export complete!
```

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `←` / `→` | Previous / Next photo |
| `↑` / `↓` | Previous / Next cluster |
| `1` | Mark as KEEP |
| `2` | Mark as MAYBE |
| `3` | Mark as DISCARD |
| `4` or `Space` | SKIP (review later) |
| `F` | Toggle fullscreen view |
| `Escape` | Exit fullscreen |
| `Z` | Undo last categorization |
| `E` | Open export dialog |

## Out of Scope

These features are explicitly NOT included:
- Photo editing (crop, rotate, filters)
- Cloud storage integration
- Multi-user collaboration
- Mobile app version
- Advanced ML-based scoring
- Video support
