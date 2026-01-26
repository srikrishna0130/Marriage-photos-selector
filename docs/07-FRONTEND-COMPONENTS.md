# Frontend Components

## Component Hierarchy

```
App
├── SessionSelector                    # Session management
│   ├── SessionList                    # List existing sessions
│   │   └── SessionCard               # Individual session display
│   └── CreateSessionForm             # New session creation
│
├── ReviewApp                          # Main review interface
│   ├── Header                         # Top bar with controls
│   │   ├── SessionInfo               # Current session name/stats
│   │   ├── ProgressBar               # Review progress
│   │   └── ActionButtons             # Export, settings, etc.
│   │
│   ├── ClusterNavigator              # Left sidebar
│   │   ├── ClusterList               # All clusters
│   │   │   └── ClusterCard           # Individual cluster
│   │   └── ClusterTimeline           # Visual timeline
│   │
│   ├── PhotoViewer                    # Center - main viewer
│   │   ├── PhotoDisplay              # The actual image
│   │   ├── PhotoMetadata             # Timestamp, camera, etc.
│   │   ├── QualityIndicators         # Blur/face badges
│   │   ├── CategorySelector          # Category buttons
│   │   └── NavigationControls        # Prev/next arrows
│   │
│   ├── PhotoGrid                      # Bottom/side - thumbnails
│   │   ├── ThumbnailStrip            # Horizontal strip
│   │   │   └── Thumbnail             # Individual thumbnail
│   │   └── SimilarPhotoGroup         # Grouped similar photos
│   │
│   └── FilterPanel                    # Filter controls
│       ├── CategoryFilter            # Filter by category
│       ├── QualityFilter             # Filter by blur/faces
│       └── ClusterFilter             # Filter by cluster
│
├── ExportDialog                       # Export modal
│   ├── CategoryPicker                # Select categories to export
│   ├── FolderPicker                  # Output directory
│   └── ExportProgress                # Progress bar
│
└── SamplingDashboard                  # Sampling visualization
    ├── SamplingStats                 # Overall stats
    └── ClusterBreakdown              # Per-cluster allocation
```

---

## Component Specifications

### App.jsx

Root component managing routing and global state.

```jsx
/**
 * App - Root component for Wedding Photo Selector
 * 
 * Responsibilities:
 * - Provide SessionContext to all children
 * - Route between SessionSelector and ReviewApp
 * - Handle global error boundaries
 * 
 * State:
 * - currentSession: Currently loaded session or null
 * 
 * Routes:
 * - / : SessionSelector (no session loaded)
 * - /review : ReviewApp (session loaded)
 */

import { useState, useEffect } from 'react';
import { SessionProvider } from './context/SessionContext';
import SessionSelector from './components/SessionSelector';
import ReviewApp from './components/ReviewApp';

function App() {
    const [currentSession, setCurrentSession] = useState(null);
    const [loading, setLoading] = useState(true);
    
    useEffect(() => {
        // Check for previously active session
        const lastSessionId = localStorage.getItem('lastSessionId');
        if (lastSessionId) {
            loadSession(lastSessionId);
        } else {
            setLoading(false);
        }
    }, []);
    
    const loadSession = async (sessionId) => {
        // Load session from API
    };
    
    const handleSessionSelect = (session) => {
        setCurrentSession(session);
        localStorage.setItem('lastSessionId', session.id);
    };
    
    const handleExitSession = () => {
        setCurrentSession(null);
        localStorage.removeItem('lastSessionId');
    };
    
    if (loading) {
        return <LoadingSpinner />;
    }
    
    return (
        <SessionProvider value={{ currentSession, setCurrentSession }}>
            {currentSession ? (
                <ReviewApp 
                    session={currentSession} 
                    onExit={handleExitSession} 
                />
            ) : (
                <SessionSelector onSessionSelect={handleSessionSelect} />
            )}
        </SessionProvider>
    );
}
```

---

### SessionSelector.jsx

Session management interface.

```jsx
/**
 * SessionSelector - Create or resume review sessions
 * 
 * Features:
 * - List existing sessions with progress stats
 * - Create new session with folder picker
 * - Delete sessions
 * - Resume from last position
 * 
 * Props:
 * - onSessionSelect(session): Called when user selects a session
 */

import { useState, useEffect } from 'react';
import { sessionService } from '../services/sessionService';

function SessionSelector({ onSessionSelect }) {
    const [sessions, setSessions] = useState([]);
    const [showCreateForm, setShowCreateForm] = useState(false);
    const [loading, setLoading] = useState(true);
    
    useEffect(() => {
        loadSessions();
    }, []);
    
    const loadSessions = async () => {
        const response = await sessionService.listSessions();
        setSessions(response.sessions);
        setLoading(false);
    };
    
    const handleCreateSession = async (name, photoDir) => {
        const session = await sessionService.createSession(name, photoDir);
        setSessions([session, ...sessions]);
        setShowCreateForm(false);
    };
    
    const handleDeleteSession = async (sessionId) => {
        if (confirm('Delete this session? This cannot be undone.')) {
            await sessionService.deleteSession(sessionId);
            setSessions(sessions.filter(s => s.id !== sessionId));
        }
    };
    
    return (
        <div className="session-selector">
            <h1>Wedding Photo Selector</h1>
            
            <button onClick={() => setShowCreateForm(true)}>
                + New Session
            </button>
            
            {showCreateForm && (
                <CreateSessionForm 
                    onCreate={handleCreateSession}
                    onCancel={() => setShowCreateForm(false)}
                />
            )}
            
            <div className="session-list">
                {sessions.map(session => (
                    <SessionCard
                        key={session.id}
                        session={session}
                        onSelect={() => onSessionSelect(session)}
                        onDelete={() => handleDeleteSession(session.id)}
                    />
                ))}
            </div>
        </div>
    );
}
```

---

### PhotoViewer.jsx

Main photo viewing and categorization component.

```jsx
/**
 * PhotoViewer - Display and categorize current photo
 * 
 * Features:
 * - Display full-size photo
 * - Show metadata (timestamp, camera, etc.)
 * - Display quality indicators (blur, faces)
 * - Category selection with keyboard shortcuts
 * - Navigate to prev/next photo
 * 
 * Props:
 * - photo: Current photo object with analysis
 * - onCategoryChange(photoId, category): Save category
 * - onNavigate(direction): Navigate prev/next
 * - similarPhotos: Array of similar photos (if any)
 * 
 * Keyboard shortcuts (handled by useKeyboardNav hook):
 * - ← → : Navigate
 * - 1-4 : Set category
 * - Space : Toggle fullscreen
 */

import { useState, useCallback } from 'react';
import { useKeyboardNav } from '../hooks/useKeyboardNav';
import CategorySelector from './CategorySelector';
import QualityIndicators from './QualityIndicators';

function PhotoViewer({ photo, onCategoryChange, onNavigate, similarPhotos }) {
    const [isFullscreen, setIsFullscreen] = useState(false);
    
    // Handle keyboard navigation
    useKeyboardNav({
        onLeft: () => onNavigate('prev'),
        onRight: () => onNavigate('next'),
        onNumber: (num) => {
            const categories = ['MUST_HAVE', 'GOOD', 'MAYBE', 'DISCARD'];
            if (num >= 1 && num <= 4) {
                onCategoryChange(photo.id, categories[num - 1]);
            }
        },
        onSpace: () => setIsFullscreen(!isFullscreen),
        onEscape: () => setIsFullscreen(false)
    });
    
    if (!photo) {
        return <div className="photo-viewer-empty">No photo selected</div>;
    }
    
    return (
        <div className={`photo-viewer ${isFullscreen ? 'fullscreen' : ''}`}>
            {/* Main image display */}
            <div className="photo-display">
                <img 
                    src={isFullscreen ? photo.full_url : photo.preview_url}
                    alt={photo.filename}
                    onClick={() => setIsFullscreen(!isFullscreen)}
                />
            </div>
            
            {/* Metadata bar */}
            <div className="photo-metadata">
                <span className="filename">{photo.filename}</span>
                <span className="timestamp">
                    {formatTimestamp(photo.timestamp)}
                </span>
                <span className="folder">{photo.folder}</span>
            </div>
            
            {/* Quality indicators */}
            <QualityIndicators
                isBlurry={photo.analysis?.is_blurry}
                blurScore={photo.analysis?.blur_score}
                faceCount={photo.analysis?.face_count}
                qualityScore={photo.analysis?.quality_score}
                hasSimilar={similarPhotos?.length > 0}
            />
            
            {/* Category selection */}
            <CategorySelector
                currentCategory={photo.selection?.category}
                onChange={(category) => onCategoryChange(photo.id, category)}
            />
            
            {/* Navigation arrows */}
            <button 
                className="nav-arrow prev" 
                onClick={() => onNavigate('prev')}
            >
                ←
            </button>
            <button 
                className="nav-arrow next" 
                onClick={() => onNavigate('next')}
            >
                →
            </button>
            
            {/* Similar photos panel (if applicable) */}
            {similarPhotos?.length > 0 && (
                <SimilarPhotoGroup
                    photos={similarPhotos}
                    currentPhotoId={photo.id}
                    onSelect={(id) => { /* Navigate to photo */ }}
                />
            )}
        </div>
    );
}
```

---

### CategorySelector.jsx

Category buttons with visual feedback.

```jsx
/**
 * CategorySelector - Category selection buttons
 * 
 * Displays 4 category buttons with:
 * - Visual indication of current selection
 * - Keyboard shortcut hints
 * - Color coding for each category
 * 
 * Props:
 * - currentCategory: Currently selected category or null
 * - onChange(category): Called when category changes
 * - disabled: Disable interaction
 */

const CATEGORIES = [
    { key: 'MUST_HAVE', label: 'Must Have', shortcut: '1', color: '#22c55e' },
    { key: 'GOOD', label: 'Good', shortcut: '2', color: '#3b82f6' },
    { key: 'MAYBE', label: 'Maybe', shortcut: '3', color: '#f59e0b' },
    { key: 'DISCARD', label: 'Discard', shortcut: '4', color: '#ef4444' }
];

function CategorySelector({ currentCategory, onChange, disabled = false }) {
    return (
        <div className="category-selector">
            {CATEGORIES.map(cat => (
                <button
                    key={cat.key}
                    className={`category-btn ${currentCategory === cat.key ? 'selected' : ''}`}
                    style={{ 
                        '--category-color': cat.color,
                        borderColor: currentCategory === cat.key ? cat.color : 'transparent'
                    }}
                    onClick={() => onChange(cat.key)}
                    disabled={disabled}
                >
                    <span className="shortcut">{cat.shortcut}</span>
                    <span className="label">{cat.label}</span>
                </button>
            ))}
        </div>
    );
}
```

---

### ClusterNavigator.jsx

Cluster list and navigation.

```jsx
/**
 * ClusterNavigator - Navigate between photo clusters
 * 
 * Features:
 * - List all clusters with stats
 * - Show current cluster
 * - Click to jump to cluster
 * - Visual timeline representation
 * - Edit cluster names
 * 
 * Props:
 * - clusters: Array of cluster objects
 * - currentClusterId: Currently selected cluster
 * - onClusterSelect(clusterId): Jump to cluster
 * - onClusterRename(clusterId, newName): Rename cluster
 */

function ClusterNavigator({ 
    clusters, 
    currentClusterId, 
    onClusterSelect,
    onClusterRename 
}) {
    const [editingId, setEditingId] = useState(null);
    const [editName, setEditName] = useState('');
    
    const handleStartEdit = (cluster) => {
        setEditingId(cluster.id);
        setEditName(cluster.display_name);
    };
    
    const handleSaveEdit = () => {
        if (editName.trim()) {
            onClusterRename(editingId, editName.trim());
        }
        setEditingId(null);
    };
    
    return (
        <div className="cluster-navigator">
            <h3>Clusters</h3>
            
            {/* Timeline visualization */}
            <div className="cluster-timeline">
                {clusters.map(cluster => (
                    <div 
                        key={cluster.id}
                        className={`timeline-segment ${cluster.id === currentClusterId ? 'active' : ''}`}
                        style={{ 
                            flex: cluster.photo_count,
                            backgroundColor: getCategoryColor(cluster)
                        }}
                        onClick={() => onClusterSelect(cluster.id)}
                        title={`${cluster.display_name} (${cluster.photo_count} photos)`}
                    />
                ))}
            </div>
            
            {/* Cluster list */}
            <div className="cluster-list">
                {clusters.map(cluster => (
                    <div 
                        key={cluster.id}
                        className={`cluster-card ${cluster.id === currentClusterId ? 'active' : ''}`}
                        onClick={() => onClusterSelect(cluster.id)}
                    >
                        {editingId === cluster.id ? (
                            <input
                                value={editName}
                                onChange={(e) => setEditName(e.target.value)}
                                onBlur={handleSaveEdit}
                                onKeyDown={(e) => e.key === 'Enter' && handleSaveEdit()}
                                autoFocus
                            />
                        ) : (
                            <span 
                                className="cluster-name"
                                onDoubleClick={() => handleStartEdit(cluster)}
                            >
                                {cluster.display_name}
                            </span>
                        )}
                        
                        <div className="cluster-stats">
                            <span>{cluster.sampled_count} / {cluster.photo_count}</span>
                            <span>{formatDuration(cluster.duration_minutes)}</span>
                        </div>
                        
                        <div className="cluster-progress">
                            <div 
                                className="progress-bar"
                                style={{ width: `${getReviewProgress(cluster)}%` }}
                            />
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}
```

---

### ProgressBar.jsx

Overall review progress indicator.

```jsx
/**
 * ProgressBar - Show review progress
 * 
 * Displays:
 * - Overall progress (reviewed / total)
 * - Category breakdown
 * - Estimated time remaining
 * 
 * Props:
 * - progress: { total, reviewed, by_category: { MUST_HAVE, GOOD, MAYBE, DISCARD } }
 */

function ProgressBar({ progress }) {
    const percent = (progress.reviewed / progress.total) * 100;
    
    return (
        <div className="progress-bar-container">
            <div className="progress-text">
                <span>{progress.reviewed} / {progress.total} reviewed</span>
                <span>{percent.toFixed(0)}%</span>
            </div>
            
            <div className="progress-bar">
                {/* Stacked bar showing categories */}
                <div 
                    className="segment must-have"
                    style={{ width: `${(progress.by_category.MUST_HAVE / progress.total) * 100}%` }}
                />
                <div 
                    className="segment good"
                    style={{ width: `${(progress.by_category.GOOD / progress.total) * 100}%` }}
                />
                <div 
                    className="segment maybe"
                    style={{ width: `${(progress.by_category.MAYBE / progress.total) * 100}%` }}
                />
                <div 
                    className="segment discard"
                    style={{ width: `${(progress.by_category.DISCARD / progress.total) * 100}%` }}
                />
            </div>
            
            <div className="category-counts">
                <span className="must-have">✓ {progress.by_category.MUST_HAVE}</span>
                <span className="good">● {progress.by_category.GOOD}</span>
                <span className="maybe">? {progress.by_category.MAYBE}</span>
                <span className="discard">✗ {progress.by_category.DISCARD}</span>
            </div>
        </div>
    );
}
```

---

### QualityIndicators.jsx

Display quality badges on photos.

```jsx
/**
 * QualityIndicators - Show quality analysis badges
 * 
 * Displays:
 * - Blur warning (if photo is blurry)
 * - Face count (if faces detected)
 * - Quality score
 * - Similar photo indicator
 * 
 * Props:
 * - isBlurry: boolean
 * - blurScore: number
 * - faceCount: number
 * - qualityScore: number (0-100)
 * - hasSimilar: boolean
 */

function QualityIndicators({ 
    isBlurry, 
    blurScore, 
    faceCount, 
    qualityScore,
    hasSimilar 
}) {
    return (
        <div className="quality-indicators">
            {/* Blur warning */}
            {isBlurry && (
                <span 
                    className="indicator blur-warning" 
                    title={`Blur score: ${blurScore?.toFixed(0)}`}
                >
                    ⚠️ Blurry
                </span>
            )}
            
            {/* Face count */}
            {faceCount > 0 && (
                <span 
                    className="indicator face-count"
                    title={`${faceCount} face(s) detected`}
                >
                    👤 {faceCount}
                </span>
            )}
            
            {/* Quality score */}
            {qualityScore != null && (
                <span 
                    className={`indicator quality-score ${getQualityClass(qualityScore)}`}
                    title={`Quality score: ${qualityScore.toFixed(0)}/100`}
                >
                    ★ {qualityScore.toFixed(0)}
                </span>
            )}
            
            {/* Similar photos */}
            {hasSimilar && (
                <span 
                    className="indicator has-similar"
                    title="Has similar photos"
                >
                    ⧉ Similar
                </span>
            )}
        </div>
    );
}

function getQualityClass(score) {
    if (score >= 80) return 'high';
    if (score >= 50) return 'medium';
    return 'low';
}
```

---

### SimilarPhotoGroup.jsx

Display grouped similar photos.

```jsx
/**
 * SimilarPhotoGroup - Display group of similar photos
 * 
 * When a photo has similar photos (burst shots, duplicates),
 * this component shows them as a stack with:
 * - Best photo highlighted
 * - Expand to view all
 * - Quick select best option
 * 
 * Props:
 * - photos: Array of similar photos
 * - currentPhotoId: Currently displayed photo
 * - onSelect(photoId): Switch to different photo
 * - onSelectBest(): Auto-select best quality as GOOD
 * - onDiscardRest(): Mark all but best as DISCARD
 */

function SimilarPhotoGroup({ 
    photos, 
    currentPhotoId, 
    onSelect,
    onSelectBest,
    onDiscardRest 
}) {
    const [expanded, setExpanded] = useState(false);
    
    // Sort by quality score
    const sortedPhotos = [...photos].sort(
        (a, b) => (b.quality_score || 0) - (a.quality_score || 0)
    );
    const bestPhoto = sortedPhotos[0];
    
    return (
        <div className={`similar-group ${expanded ? 'expanded' : ''}`}>
            <div className="group-header" onClick={() => setExpanded(!expanded)}>
                <span>📷 {photos.length} similar photos</span>
                <span>{expanded ? '▼' : '▶'}</span>
            </div>
            
            {expanded && (
                <>
                    <div className="similar-thumbnails">
                        {sortedPhotos.map((photo, idx) => (
                            <div 
                                key={photo.id}
                                className={`similar-thumb ${photo.id === currentPhotoId ? 'current' : ''} ${idx === 0 ? 'best' : ''}`}
                                onClick={() => onSelect(photo.id)}
                            >
                                <img src={photo.thumbnail_url} alt="" />
                                {idx === 0 && <span className="best-badge">Best</span>}
                                <span className="quality">{photo.quality_score?.toFixed(0)}</span>
                            </div>
                        ))}
                    </div>
                    
                    <div className="quick-actions">
                        <button onClick={onSelectBest}>
                            Keep Best Only
                        </button>
                        <button onClick={onDiscardRest}>
                            Discard Others
                        </button>
                    </div>
                </>
            )}
        </div>
    );
}
```

---

## Custom Hooks

### useKeyboardNav.js

```jsx
/**
 * useKeyboardNav - Handle keyboard navigation
 * 
 * Provides keyboard event handling for photo navigation
 * and category selection.
 * 
 * Options:
 * - onLeft: Handler for ← key
 * - onRight: Handler for → key
 * - onUp: Handler for ↑ key
 * - onDown: Handler for ↓ key
 * - onNumber(n): Handler for 1-9 keys
 * - onSpace: Handler for spacebar
 * - onEscape: Handler for escape key
 * - enabled: Enable/disable keyboard handling (default true)
 */

import { useEffect, useCallback } from 'react';

export function useKeyboardNav({
    onLeft,
    onRight,
    onUp,
    onDown,
    onNumber,
    onSpace,
    onEscape,
    enabled = true
}) {
    const handleKeyDown = useCallback((event) => {
        // Ignore if typing in input/textarea
        if (event.target.tagName === 'INPUT' || 
            event.target.tagName === 'TEXTAREA') {
            return;
        }
        
        switch (event.key) {
            case 'ArrowLeft':
                event.preventDefault();
                onLeft?.();
                break;
            case 'ArrowRight':
                event.preventDefault();
                onRight?.();
                break;
            case 'ArrowUp':
                event.preventDefault();
                onUp?.();
                break;
            case 'ArrowDown':
                event.preventDefault();
                onDown?.();
                break;
            case ' ':
                event.preventDefault();
                onSpace?.();
                break;
            case 'Escape':
                event.preventDefault();
                onEscape?.();
                break;
            default:
                // Check for number keys
                const num = parseInt(event.key);
                if (!isNaN(num) && num >= 1 && num <= 9) {
                    event.preventDefault();
                    onNumber?.(num);
                }
        }
    }, [onLeft, onRight, onUp, onDown, onNumber, onSpace, onEscape]);
    
    useEffect(() => {
        if (!enabled) return;
        
        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [enabled, handleKeyDown]);
}
```

### useAutoSave.js

```jsx
/**
 * useAutoSave - Debounced auto-save functionality
 * 
 * Automatically saves changes with debouncing to prevent
 * excessive API calls.
 * 
 * Args:
 * - saveFunction: Async function to call for saving
 * - debounceMs: Debounce delay in milliseconds (default 500)
 * 
 * Returns:
 * - save(data): Trigger debounced save
 * - saving: Boolean indicating save in progress
 * - lastSaved: Timestamp of last successful save
 * - error: Error from last failed save
 */

import { useState, useCallback, useRef, useEffect } from 'react';

export function useAutoSave(saveFunction, debounceMs = 500) {
    const [saving, setSaving] = useState(false);
    const [lastSaved, setLastSaved] = useState(null);
    const [error, setError] = useState(null);
    
    const timeoutRef = useRef(null);
    const pendingDataRef = useRef(null);
    
    const executeSave = useCallback(async (data) => {
        setSaving(true);
        setError(null);
        
        try {
            await saveFunction(data);
            setLastSaved(new Date());
        } catch (err) {
            setError(err);
            console.error('Auto-save failed:', err);
        } finally {
            setSaving(false);
        }
    }, [saveFunction]);
    
    const save = useCallback((data) => {
        pendingDataRef.current = data;
        
        // Clear existing timeout
        if (timeoutRef.current) {
            clearTimeout(timeoutRef.current);
        }
        
        // Set new timeout
        timeoutRef.current = setTimeout(() => {
            executeSave(pendingDataRef.current);
        }, debounceMs);
    }, [executeSave, debounceMs]);
    
    // Cleanup on unmount
    useEffect(() => {
        return () => {
            if (timeoutRef.current) {
                clearTimeout(timeoutRef.current);
                // Save any pending data
                if (pendingDataRef.current) {
                    executeSave(pendingDataRef.current);
                }
            }
        };
    }, [executeSave]);
    
    return { save, saving, lastSaved, error };
}
```

---

## Context

### SessionContext.jsx

```jsx
/**
 * SessionContext - Global session state
 * 
 * Provides:
 * - currentSession: Current session object
 * - photos: Sampled photos for review
 * - currentPhotoIndex: Current position
 * - clusters: Session clusters
 * - setCategory(photoId, category): Update photo category
 * - navigate(direction): Move to prev/next photo
 * - loadSession(sessionId): Load a session
 * - refreshSession(): Reload current session
 */

import { createContext, useContext, useState, useCallback } from 'react';
import { sessionService } from '../services/sessionService';
import { photoService } from '../services/photoService';

const SessionContext = createContext(null);

export function SessionProvider({ children }) {
    const [currentSession, setCurrentSession] = useState(null);
    const [photos, setPhotos] = useState([]);
    const [currentPhotoIndex, setCurrentPhotoIndex] = useState(0);
    const [clusters, setClusters] = useState([]);
    const [loading, setLoading] = useState(false);
    
    const loadSession = useCallback(async (sessionId) => {
        setLoading(true);
        try {
            const session = await sessionService.getSession(sessionId);
            const photosResponse = await photoService.getPhotos(sessionId, { 
                sampled_only: true 
            });
            
            setCurrentSession(session);
            setPhotos(photosResponse.photos);
            setClusters(session.clusters);
            setCurrentPhotoIndex(findResumePosition(photosResponse.photos));
        } finally {
            setLoading(false);
        }
    }, []);
    
    const setCategory = useCallback(async (photoId, category) => {
        // Optimistic update
        setPhotos(prev => prev.map(p => 
            p.id === photoId 
                ? { ...p, selection: { ...p.selection, category } }
                : p
        ));
        
        // Save to server
        await photoService.setCategory(photoId, category);
    }, []);
    
    const navigate = useCallback((direction) => {
        setCurrentPhotoIndex(prev => {
            if (direction === 'next') {
                return Math.min(prev + 1, photos.length - 1);
            } else {
                return Math.max(prev - 1, 0);
            }
        });
    }, [photos.length]);
    
    const value = {
        currentSession,
        photos,
        currentPhoto: photos[currentPhotoIndex],
        currentPhotoIndex,
        clusters,
        loading,
        loadSession,
        setCategory,
        navigate,
        totalPhotos: photos.length
    };
    
    return (
        <SessionContext.Provider value={value}>
            {children}
        </SessionContext.Provider>
    );
}

export function useSession() {
    const context = useContext(SessionContext);
    if (!context) {
        throw new Error('useSession must be used within SessionProvider');
    }
    return context;
}

function findResumePosition(photos) {
    // Find first unreviewed photo
    const unreviewed = photos.findIndex(p => !p.selection?.category);
    return unreviewed >= 0 ? unreviewed : 0;
}
```

---

## Service Layer

### photoService.js

```jsx
/**
 * photoService - API client for photo operations
 */

import api from './api';

export const photoService = {
    /**
     * Get photos for a session
     */
    async getPhotos(sessionId, options = {}) {
        const params = new URLSearchParams();
        if (options.sampled_only) params.set('sampled_only', 'true');
        if (options.cluster_id) params.set('cluster_id', options.cluster_id);
        if (options.page) params.set('page', options.page);
        
        const response = await api.get(
            `/sessions/${sessionId}/photos?${params}`
        );
        return response.data.data;
    },
    
    /**
     * Set photo category
     */
    async setCategory(photoId, category, notes = null) {
        const response = await api.put(`/photos/${photoId}/category`, {
            category,
            notes
        });
        return response.data.data;
    },
    
    /**
     * Get photo thumbnail URL
     */
    getThumbnailUrl(photoId) {
        return `${api.defaults.baseURL}/photos/${photoId}/thumbnail`;
    },
    
    /**
     * Get full photo URL
     */
    getFullUrl(photoId) {
        return `${api.defaults.baseURL}/photos/${photoId}/full`;
    }
};
```

---

## Testing Examples

### PhotoViewer.test.jsx

```jsx
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import PhotoViewer from './PhotoViewer';

describe('PhotoViewer', () => {
    const mockPhoto = {
        id: 'photo-1',
        filename: 'IMG_1234.JPG',
        folder: 'bride haldi',
        timestamp: '2026-01-15T10:30:00Z',
        preview_url: '/api/photos/photo-1/preview',
        analysis: {
            is_blurry: false,
            blur_score: 234.5,
            face_count: 3,
            quality_score: 78.5
        },
        selection: {
            category: 'GOOD'
        }
    };
    
    it('displays photo filename', () => {
        render(
            <PhotoViewer 
                photo={mockPhoto} 
                onCategoryChange={vi.fn()}
                onNavigate={vi.fn()}
            />
        );
        
        expect(screen.getByText('IMG_1234.JPG')).toBeInTheDocument();
    });
    
    it('shows current category as selected', () => {
        render(
            <PhotoViewer 
                photo={mockPhoto} 
                onCategoryChange={vi.fn()}
                onNavigate={vi.fn()}
            />
        );
        
        const goodButton = screen.getByText('Good').closest('button');
        expect(goodButton).toHaveClass('selected');
    });
    
    it('calls onCategoryChange when category button clicked', () => {
        const onCategoryChange = vi.fn();
        render(
            <PhotoViewer 
                photo={mockPhoto} 
                onCategoryChange={onCategoryChange}
                onNavigate={vi.fn()}
            />
        );
        
        fireEvent.click(screen.getByText('Must Have'));
        expect(onCategoryChange).toHaveBeenCalledWith('photo-1', 'MUST_HAVE');
    });
    
    it('calls onNavigate when arrow clicked', () => {
        const onNavigate = vi.fn();
        render(
            <PhotoViewer 
                photo={mockPhoto} 
                onCategoryChange={vi.fn()}
                onNavigate={onNavigate}
            />
        );
        
        fireEvent.click(screen.getByText('→'));
        expect(onNavigate).toHaveBeenCalledWith('next');
    });
    
    it('displays quality indicators', () => {
        render(
            <PhotoViewer 
                photo={mockPhoto} 
                onCategoryChange={vi.fn()}
                onNavigate={vi.fn()}
            />
        );
        
        expect(screen.getByText('👤 3')).toBeInTheDocument();
        expect(screen.getByText('★ 79')).toBeInTheDocument();
    });
    
    it('shows blur warning for blurry photos', () => {
        const blurryPhoto = {
            ...mockPhoto,
            analysis: { ...mockPhoto.analysis, is_blurry: true }
        };
        
        render(
            <PhotoViewer 
                photo={blurryPhoto} 
                onCategoryChange={vi.fn()}
                onNavigate={vi.fn()}
            />
        );
        
        expect(screen.getByText(/Blurry/)).toBeInTheDocument();
    });
});
```

### useKeyboardNav.test.js

```jsx
import { renderHook } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { useKeyboardNav } from './useKeyboardNav';

describe('useKeyboardNav', () => {
    it('calls onLeft when left arrow pressed', () => {
        const onLeft = vi.fn();
        renderHook(() => useKeyboardNav({ onLeft }));
        
        fireEvent.keyDown(window, { key: 'ArrowLeft' });
        expect(onLeft).toHaveBeenCalled();
    });
    
    it('calls onNumber with correct number', () => {
        const onNumber = vi.fn();
        renderHook(() => useKeyboardNav({ onNumber }));
        
        fireEvent.keyDown(window, { key: '3' });
        expect(onNumber).toHaveBeenCalledWith(3);
    });
    
    it('ignores keys when typing in input', () => {
        const onLeft = vi.fn();
        renderHook(() => useKeyboardNav({ onLeft }));
        
        const input = document.createElement('input');
        document.body.appendChild(input);
        
        fireEvent.keyDown(input, { key: 'ArrowLeft' });
        expect(onLeft).not.toHaveBeenCalled();
        
        document.body.removeChild(input);
    });
    
    it('does nothing when disabled', () => {
        const onLeft = vi.fn();
        renderHook(() => useKeyboardNav({ onLeft, enabled: false }));
        
        fireEvent.keyDown(window, { key: 'ArrowLeft' });
        expect(onLeft).not.toHaveBeenCalled();
    });
});
```
