import React, { useState, useEffect, useRef } from 'react';
import { photoAPI } from '../services/api';
import CategorySelector from './CategorySelector';
import SaveStatusIndicator from './SaveStatusIndicator';
import ExportDialog from './ExportDialog';
import ClusterNavigator from './ClusterNavigator';
import QualityIndicators from './QualityIndicators';
import SimilarPhotoGroup from './SimilarPhotoGroup';
import './ClusterNavigator.css';
import { useKeyboardNav } from '../hooks/useKeyboardNav';
import { useAutoSave } from '../hooks/useAutoSave';
import { useSession } from '../context/SessionContext';

const PhotoViewer = ({ photo, onCategoryChange, onNavigate, photoIndex, totalPhotos }) => {
  const [imageError, setImageError] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showHelp, setShowHelp] = useState(false);
  const [showExportDialog, setShowExportDialog] = useState(false);
  const [showClusterPanel, setShowClusterPanel] = useState(true);
  const [rotation, setRotation] = useState(0);
  const containerRef = useRef(null);
  const { 
    currentSession, 
    savePosition, 
    clusters, 
    currentClusterId,
    currentCluster,
    goToCluster,
    nextCluster,
    prevCluster,
    updateClusterName,
    sampledOnly,
    toggleSampledFilter
  } = useSession();

  // Auto-save current position
  const { saveStatus, error: saveError } = useAutoSave(
    async (position) => {
      if (currentSession) {
        await savePosition(currentSession.id, position);
      }
    },
    photoIndex,
    {
      debounceMs: 2000,
      enabled: !!currentSession,
    }
  );

  useEffect(() => {
    setImageError(false);
    setRotation(0);
  }, [photo]);

  // Handle fullscreen changes
  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };

    document.addEventListener('fullscreenchange', handleFullscreenChange);
    return () => document.removeEventListener('fullscreenchange', handleFullscreenChange);
  }, []);

  // Toggle category: set it, or clear if already set
  const toggleCategory = (category) => {
    if (!photo) return;
    if (photo.selection?.category === category) {
      onCategoryChange(photo.id, null);
    } else {
      onCategoryChange(photo.id, category);
    }
  };

  const handleRotate = () => {
    setRotation((prev) => (prev + 90) % 360);
  };

  const handleClear = () => {
    if (photo) {
      onCategoryChange(photo.id, null);
    }
  };

  const toggleFullscreen = async () => {
    if (!containerRef.current) return;

    try {
      if (!document.fullscreenElement) {
        await containerRef.current.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch (err) {
      console.error('Error toggling fullscreen:', err);
    }
  };

  const exitFullscreen = async () => {
    if (document.fullscreenElement) {
      try {
        await document.exitFullscreen();
      } catch (err) {
        console.error('Error exiting fullscreen:', err);
      }
    } else if (showHelp) {
      setShowHelp(false);
    }
  };

  const handleNavigate = (direction) => {
    if (direction === 'prev' && photoIndex > 0) {
      onNavigate('prev');
    } else if (direction === 'next' && photoIndex < totalPhotos - 1) {
      onNavigate('next');
    }
  };

  // Keyboard navigation
  useKeyboardNav({
    onLeft: () => handleNavigate('prev'),
    onRight: () => handleNavigate('next'),
    onUp: () => prevCluster(),
    onDown: () => nextCluster(),
    onPageUp: () => prevCluster(),
    onPageDown: () => nextCluster(),
    onY: () => toggleCategory('YES'),
    onN: () => toggleCategory('NO'),
    onM: () => toggleCategory('MAYBE'),
    onB: () => toggleCategory('BRIDE'),
    onG: () => toggleCategory('GROOM'),
    onC: () => toggleCategory('COMMON'),
    onX: handleClear,
    onR: handleRotate,
    onP: () => setShowClusterPanel(!showClusterPanel),
    onSpace: toggleFullscreen,
    onEscape: exitFullscreen,
    onQuestionMark: () => setShowHelp(!showHelp),
    enabled: true,
  });

  if (!photo) {
    return (
      <div className="photo-viewer">
        <div className="no-photo">
          <p>No photo selected</p>
        </div>
      </div>
    );
  }

  const formatDate = (dateString) => {
    if (!dateString) return 'No date';
    return new Date(dateString).toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const handleCategoryChange = (category) => {
    onCategoryChange(photo.id, category);
  };

  const imageUrl = photoAPI.getFullImageUrl(photo.id);

  const handleExportSuccess = (stats) => {
    console.log('Export successful:', stats);
    // Could show a toast notification here
  };

  return (
    <div className={`photo-viewer ${isFullscreen ? 'fullscreen' : ''} ${showClusterPanel ? 'with-cluster-panel' : ''}`} ref={containerRef}>
      {/* Cluster Navigator Panel */}
      <ClusterNavigator
        clusters={clusters}
        currentClusterId={currentClusterId}
        onClusterSelect={goToCluster}
        onClusterRename={updateClusterName}
        isVisible={showClusterPanel && !isFullscreen}
      />

      <div className="photo-viewer-main">
        <div className="photo-viewer-header">
          <div className="photo-info">
            <h2 className="photo-filename">{photo.filename}</h2>
            <div className="photo-metadata">
              <span className="metadata-item">
                📅 {formatDate(photo.timestamp)}
              </span>
              {photo.folder && (
                <span className="metadata-item">
                  📁 {photo.folder}
                </span>
              )}
              <span className="metadata-item">
                📊 {photoIndex + 1} / {totalPhotos}
              </span>
              {currentCluster && (
                <span className="metadata-item cluster-indicator">
                  🗂️ {currentCluster.display_name || currentCluster.auto_name}
                </span>
              )}
              {photo.selection?.is_sampled && (
                <span className="metadata-item sampled-indicator">
                  ⭐ Sampled
                </span>
              )}
            </div>
          </div>

        <div className="header-actions">
          <SaveStatusIndicator status={saveStatus} error={saveError} />
          
          <button
            className={`btn-toggle ${sampledOnly ? 'active' : ''}`}
            onClick={toggleSampledFilter}
            title="Toggle sampled photos filter"
          >
            ⭐ {sampledOnly ? 'Sampled Only' : 'All Photos'}
          </button>
          
          <button
            className="btn-toggle"
            onClick={() => setShowClusterPanel(!showClusterPanel)}
            title="Toggle cluster panel (P)"
          >
            🗂️ {showClusterPanel ? 'Hide' : 'Show'} Clusters
          </button>
          
          <button
            className="btn-export"
            onClick={() => setShowExportDialog(true)}
            title="Export selected photos"
          >
            📦 Export
          </button>
          
          <button
            className="btn-icon"
            onClick={toggleFullscreen}
            title="Toggle fullscreen (Space)"
          >
            {isFullscreen ? '⊖' : '⊕'}
          </button>
          <button
            className="btn-icon"
            onClick={() => setShowHelp(!showHelp)}
            title="Show keyboard shortcuts (?)"
          >
            ?
          </button>
          <button
            className="btn-secondary close-btn"
            onClick={() => window.history.back()}
            title="Back to sessions"
          >
            ← Back
          </button>
        </div>
      </div>

      <div className="photo-display-container">
        <button
          className="nav-arrow nav-prev"
          onClick={() => onNavigate('prev')}
          disabled={photoIndex === 0}
          title="Previous photo (←)"
        >
          ‹
        </button>

        <div className="photo-display">
          {imageError ? (
            <div className="photo-error">
              <p>Failed to load image</p>
              <small>{photo.filename}</small>
            </div>
          ) : (
            <img
              src={imageUrl}
              alt={photo.filename}
              onError={() => setImageError(true)}
              className="photo-image"
              style={{ transform: rotation ? `rotate(${rotation}deg)` : undefined }}
            />
          )}
        </div>

        <button
          className="nav-arrow nav-next"
          onClick={() => onNavigate('next')}
          disabled={photoIndex >= totalPhotos - 1}
          title="Next photo (→)"
        >
          ›
        </button>
      </div>

      {/* Cluster progress bar */}
      {currentCluster && !isFullscreen && (
        <div className="cluster-progress">
          <div className="cluster-progress-label">
            {currentCluster.display_name || currentCluster.auto_name}
          </div>
          <div className="cluster-progress-bar">
            <div 
              className="cluster-progress-fill"
              style={{ 
                width: `${((currentCluster.sampled_count || 0) / currentCluster.photo_count) * 100}%` 
              }}
            />
          </div>
          <div className="cluster-progress-stats">
            {currentCluster.sampled_count || 0} / {currentCluster.photo_count} photos
          </div>
        </div>
      )}

      <div className="photo-viewer-footer">
        <CategorySelector
          currentCategory={photo.selection?.category}
          onChange={handleCategoryChange}
        />

        {!isFullscreen && (
          <div className="keyboard-hints">
            <span>Y/N/M Select</span>
            <span>B/G/C Side</span>
            <span>X Clear</span>
            <span>R Rotate</span>
            <span>← → Navigate</span>
            <span>Esc Close</span>
            <span>? Help</span>
          </div>
        )}
      </div>

      {showHelp && (
        <div className="keyboard-help-overlay" onClick={() => setShowHelp(false)}>
          <div className="keyboard-help-panel" onClick={(e) => e.stopPropagation()}>
            <div className="help-header">
              <h3>Keyboard Shortcuts</h3>
              <button
                className="btn-close"
                onClick={() => setShowHelp(false)}
                title="Close (Esc)"
              >
                ×
              </button>
            </div>
            <div className="help-content">
              <div className="help-section">
                <h4>Selection (toggle on/off)</h4>
                <div className="help-item">
                  <kbd>Y</kbd>
                  <span>Yes — keep this photo</span>
                </div>
                <div className="help-item">
                  <kbd>N</kbd>
                  <span>No — skip this photo</span>
                </div>
                <div className="help-item">
                  <kbd>M</kbd>
                  <span>Maybe — decide later</span>
                </div>
              </div>

              <div className="help-section">
                <h4>Side (toggle on/off)</h4>
                <div className="help-item">
                  <kbd>B</kbd>
                  <span>Bride side</span>
                </div>
                <div className="help-item">
                  <kbd>G</kbd>
                  <span>Groom side</span>
                </div>
                <div className="help-item">
                  <kbd>C</kbd>
                  <span>Common (both sides)</span>
                </div>
              </div>

              <div className="help-section">
                <h4>Actions</h4>
                <div className="help-item">
                  <kbd>X</kbd>
                  <span>Clear selection</span>
                </div>
                <div className="help-item">
                  <kbd>R</kbd>
                  <span>Rotate image 90°</span>
                </div>
              </div>
              
              <div className="help-section">
                <h4>Navigation</h4>
                <div className="help-item">
                  <kbd>←</kbd> <kbd>→</kbd>
                  <span>Previous / Next photo</span>
                </div>
                <div className="help-item">
                  <kbd>↑</kbd> <kbd>↓</kbd>
                  <span>Previous / Next cluster</span>
                </div>
                <div className="help-item">
                  <kbd>PgUp</kbd> <kbd>PgDn</kbd>
                  <span>Previous / Next cluster (alt)</span>
                </div>
              </div>
              
              <div className="help-section">
                <h4>View Controls</h4>
                <div className="help-item">
                  <kbd>P</kbd>
                  <span>Toggle cluster panel</span>
                </div>
                <div className="help-item">
                  <kbd>Space</kbd>
                  <span>Toggle fullscreen</span>
                </div>
                <div className="help-item">
                  <kbd>Esc</kbd>
                  <span>Exit fullscreen / Close dialogs</span>
                </div>
                <div className="help-item">
                  <kbd>?</kbd>
                  <span>Show / Hide this help</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Quality Indicators - Enhanced */}
      {photo.analysis && (
        <QualityIndicators
          isBlurry={photo.analysis.is_blurry}
          blurScore={photo.analysis.blur_score}
          faceCount={photo.analysis.face_count}
          qualityScore={photo.analysis.quality_score}
          uniquenessType={photo.analysis.uniqueness_type}
          similarCount={photo.analysis.similar_count}
          compact={false}
        />
      )}

      {/* Similar Photo Group - if photo has similar photos */}
      {photo.analysis?.similar_group_id && photo.similar_photos && photo.similar_photos.length > 0 && (
        <SimilarPhotoGroup
          photos={photo.similar_photos}
          currentPhotoId={photo.id}
          onSelect={(photoId) => {
            // Find photo index and navigate to it
            const photoIndex = photo.similar_photos.findIndex(p => p.id === photoId);
            if (photoIndex !== -1) {
              // This would require updating parent to navigate to specific photo
              // For now, we'll just log it
              console.log('Navigate to photo:', photoId);
            }
          }}
          onCategoryChange={onCategoryChange}
        />
      )}

      {/* Export Dialog */}
      {showExportDialog && currentSession && (
        <ExportDialog
          sessionId={currentSession.id}
          sessionName={currentSession.name}
          onClose={() => setShowExportDialog(false)}
          onSuccess={handleExportSuccess}
        />
      )}
      </div>
    </div>
  );
};

export default PhotoViewer;
