import React, { useState, useEffect } from 'react';
import { SessionProvider, useSession } from './context/SessionContext';
import SessionSelector from './components/SessionSelector';
import FolderBrowser from './components/FolderBrowser';
import PhotoViewer from './components/PhotoViewer';
import PhotoGrid from './components/PhotoGrid';
import TagsDialog from './components/TagsDialog';
import './App.css';
import './components/FolderBrowser.css';

function AppContent() {
  const {
    currentSession,
    folders,
    folderSummary,
    currentFolder,
    photos,
    currentPhotoIndex,
    currentPhoto,
    filter,
    loading,
    refreshing,
    error,
    loadSession,
    loadFolders,
    openFolder,
    openAllPhotos,
    closeFolder,
    clearSession,
    setFilter,
    nextPhoto,
    prevPhoto,
    goToPhoto,
    updatePhotoCategory,
    setError,
  } = useSession();

  const [showGrid, setShowGrid] = useState(true);
  const [showTagsDialog, setShowTagsDialog] = useState(false);

  useEffect(() => {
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

  const handleOpenFolder = async (folder) => {
    try {
      await openFolder(folder);
    } catch (err) {
      console.error('Failed to open folder:', err);
    }
  };

  const handleOpenAllPhotos = async () => {
    try {
      await openAllPhotos();
    } catch (err) {
      console.error('Failed to open all photos:', err);
    }
  };

  const handleBackToFolders = async () => {
    try {
      await closeFolder();
    } catch (err) {
      console.error('Failed to return to folder list:', err);
    }
  };

  const handleNavigate = (direction) => {
    if (direction === 'next') nextPhoto();
    else if (direction === 'prev') prevPhoto();
  };

  const handleCategoryChange = async (photoId, category) => {
    try {
      await updatePhotoCategory(photoId, category);
    } catch (err) {
      console.error('Failed to update category:', err);
    }
  };

  // Toggle the thumbnail strip with `T`, but only when we are reviewing photos.
  useEffect(() => {
    if (!currentFolder) return;
    const handleKeyDown = (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
      if (e.key.toLowerCase() === 't' && !e.ctrlKey && !e.altKey && !e.metaKey) {
        e.preventDefault();
        setShowGrid((g) => !g);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [currentFolder]);

  if (loading) {
    return (
      <div className="app-loading">
        <div className="spinner"></div>
        <p>Loading...</p>
      </div>
    );
  }

  // 1) No session selected → session list
  if (!currentSession) {
    return <SessionSelector onSessionSelect={handleSessionSelect} />;
  }

  // 2) Session selected but no folder open → folder browser ("home page")
  if (!currentFolder) {
    return (
      <>
        {error && (
          <div className="error-banner">
            <span>⚠️ {error}</span>
            <button onClick={() => setError(null)}>×</button>
          </div>
        )}
        <FolderBrowser
          session={currentSession}
          folders={folders}
          folderSummary={folderSummary}
          filter={filter}
          refreshing={refreshing}
          setFilter={setFilter}
          onOpenFolder={handleOpenFolder}
          onOpenAllPhotos={handleOpenAllPhotos}
          onExitSession={handleExitSession}
          onExport={() => setShowTagsDialog(true)}
        />
        {showTagsDialog && (
          <TagsDialog
            sessionId={currentSession.id}
            sessionName={currentSession.name}
            onClose={() => setShowTagsDialog(false)}
            onImported={async () => {
              // Refresh folder progress so imported tags show up immediately.
              try { await loadFolders(currentSession.id, filter); } catch {}
            }}
          />
        )}
      </>
    );
  }

  // 3) Folder open → photo viewer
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
            onBack={handleBackToFolders}
            folderName={currentFolder.isAllPhotos ? null : currentFolder.name || '(root)'}
            activeFilter={filter}
            currentFolder={currentFolder}
          />
        </div>

        {showGrid && (
          <div className="grid-section">
            <PhotoGrid
              photos={photos}
              currentIndex={currentPhotoIndex}
              onPhotoClick={goToPhoto}
            />
          </div>
        )}
      </div>

      <button
        className="toggle-grid-btn"
        onClick={() => setShowGrid(!showGrid)}
        title="Toggle photo grid (T)"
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
