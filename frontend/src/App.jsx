import React, { useState, useEffect } from 'react';
import { SessionProvider, useSession } from './context/SessionContext';
import SessionSelector from './components/SessionSelector';
import PhotoViewer from './components/PhotoViewer';
import PhotoGrid from './components/PhotoGrid';
import './App.css';

function AppContent() {
  const {
    currentSession,
    photos,
    currentPhotoIndex,
    currentPhoto,
    loading,
    error,
    loadSession,
    clearSession,
    nextPhoto,
    prevPhoto,
    goToPhoto,
    updatePhotoCategory,
    setError,
  } = useSession();

  const [showGrid, setShowGrid] = useState(true);

  useEffect(() => {
    // Check for previously active session
    const lastSessionId = localStorage.getItem('lastSessionId');
    if (lastSessionId) {
      loadSession(lastSessionId).catch((err) => {
        console.error('Failed to load last session:', err);
        localStorage.removeItem('lastSessionId');
      });
    }
  }, [loadSession]);

  const handleSessionSelect = async (session) => {
    try {
      await loadSession(session.id);
      localStorage.setItem('lastSessionId', session.id);
    } catch (err) {
      console.error('Failed to load session:', err);
    }
  };

  const handleExitSession = () => {
    clearSession();
    localStorage.removeItem('lastSessionId');
  };

  const handleNavigate = (direction) => {
    if (direction === 'next') {
      nextPhoto();
    } else if (direction === 'prev') {
      prevPhoto();
    }
  };

  const handlePhotoClick = (index) => {
    goToPhoto(index);
  };

  const handleCategoryChange = async (photoId, category) => {
    try {
      await updatePhotoCategory(photoId, category);
    } catch (err) {
      console.error('Failed to update category:', err);
    }
  };

  // Keyboard shortcuts
  useEffect(() => {
    if (!currentSession) return;

    const handleKeyDown = (e) => {
      // Ignore if typing in input field
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
        return;
      }

      switch (e.key) {
        case 'ArrowLeft':
          e.preventDefault();
          prevPhoto();
          break;
        case 'ArrowRight':
          e.preventDefault();
          nextPhoto();
          break;
        case '1':
          e.preventDefault();
          if (currentPhoto) handleCategoryChange(currentPhoto.id, 'KEEP');
          break;
        case '2':
          e.preventDefault();
          if (currentPhoto) handleCategoryChange(currentPhoto.id, 'MAYBE');
          break;
        case '3':
          e.preventDefault();
          if (currentPhoto) handleCategoryChange(currentPhoto.id, 'SKIP');
          break;
        case '4':
          e.preventDefault();
          if (currentPhoto) handleCategoryChange(currentPhoto.id, 'FLAG');
          break;
        case 'g':
        case 'G':
          e.preventDefault();
          setShowGrid(!showGrid);
          break;
        default:
          break;
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [currentSession, currentPhoto, showGrid, nextPhoto, prevPhoto, handleCategoryChange]);

  if (loading) {
    return (
      <div className="app-loading">
        <div className="spinner"></div>
        <p>Loading...</p>
      </div>
    );
  }

  if (!currentSession) {
    return <SessionSelector onSessionSelect={handleSessionSelect} />;
  }

  return (
    <div className="app-main">
      {error && (
        <div className="error-banner">
          <span>⚠️ {error}</span>
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      <div className="review-container">
        <div className="viewer-section">
          <PhotoViewer
            photo={currentPhoto}
            photoIndex={currentPhotoIndex}
            totalPhotos={photos.length}
            onCategoryChange={handleCategoryChange}
            onNavigate={handleNavigate}
          />
        </div>

        {showGrid && (
          <div className="grid-section">
            <PhotoGrid
              photos={photos}
              currentIndex={currentPhotoIndex}
              onPhotoClick={handlePhotoClick}
            />
          </div>
        )}
      </div>

      <button
        className="toggle-grid-btn"
        onClick={() => setShowGrid(!showGrid)}
        title="Toggle photo grid (G)"
      >
        {showGrid ? '⊟ Hide Grid' : '⊞ Show Grid'}
      </button>
    </div>
  );
}

function App() {
  return (
    <SessionProvider>
      <AppContent />
    </SessionProvider>
  );
}

export default App;
