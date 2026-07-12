import React, { useState, useEffect, useRef, useCallback, useLayoutEffect } from 'react';
import { photoAPI } from '../services/api';
import CategorySelector from './CategorySelector';
import TagsDialog from './TagsDialog';
import { useKeyboardNav } from '../hooks/useKeyboardNav';
import { useSession } from '../context/SessionContext';

const FILTER_LABELS = {
  decision: {
    YES: '✓ Yes',
    NO: '✗ No',
    MAYBE: '? Maybe',
    UNTAGGED: 'Untagged',
  },
  side: {
    BRIDE: '👰 Bride',
    GROOM: '🤵 Groom',
    COMMON: '💑 Common',
    UNSIDED: 'Unsided',
  },
};

const getActiveFilterLabels = (activeFilter = {}) => {
  const toArray = (value) =>
    Array.isArray(value) ? value : value == null || value === '' ? [] : [value];
  return [
    ...toArray(activeFilter.decision).map((d) => FILTER_LABELS.decision[d]),
    ...toArray(activeFilter.side).map((s) => FILTER_LABELS.side[s]),
  ].filter(Boolean);
};

// Rotation is purely a viewer-side preference (the file on disk is never
// rewritten), so we persist it in localStorage keyed by session + photo.
// Survives navigation, folder switches, and page reloads.
const ROTATIONS_STORAGE_PREFIX = 'wedding_photo_selector_session_';
const ROTATIONS_STORAGE_SUFFIX = '_rotations';
const rotationsKey = (sessionId) =>
  `${ROTATIONS_STORAGE_PREFIX}${sessionId}${ROTATIONS_STORAGE_SUFFIX}`;

const readRotations = (sessionId) => {
  if (!sessionId || typeof localStorage === 'undefined') return {};
  try {
    const raw = localStorage.getItem(rotationsKey(sessionId));
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
};

const writeRotation = (sessionId, photoId, degrees) => {
  if (!sessionId || !photoId || typeof localStorage === 'undefined') return;
  try {
    const map = readRotations(sessionId);
    if (!degrees) {
      delete map[photoId];
    } else {
      map[photoId] = degrees;
    }
    localStorage.setItem(rotationsKey(sessionId), JSON.stringify(map));
  } catch {
    /* ignore */
  }
};

const PhotoViewer = ({
  photo,
  onCategoryChange,
  onNavigate,
  photoIndex,
  totalPhotos,
  onBack,
  folderName,
  activeFilter,
  currentFolder,
}) => {
  const [imageError, setImageError] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [showHelp, setShowHelp] = useState(false);
  const [showTagsDialog, setShowTagsDialog] = useState(false);
  const [rotation, setRotation] = useState(0);
  const containerRef = useRef(null);
  const photoDisplayRef = useRef(null);
  const imgRef = useRef(null);
  const { currentSession, photos } = useSession();

  // Warm the browser cache for the neighbouring photos so pressing ←/→
  // shows the next image instantly instead of waiting on a fresh download
  // (which, on a cold disk cache after an idle period, is what made the
  // viewer feel like it stalled for ages). We only prefetch the immediate
  // next + previous full images.
  useEffect(() => {
    if (!photos || photos.length === 0) return;
    const neighbours = [photos[photoIndex + 1], photos[photoIndex - 1]].filter(Boolean);
    const preloaders = neighbours.map((p) => {
      const img = new Image();
      img.src = photoAPI.getFullImageUrl(p.id);
      return img;
    });
    return () => {
      // Abort in-flight prefetches we no longer need.
      preloaders.forEach((img) => { img.src = ''; });
    };
  }, [photos, photoIndex]);

  // When the image is rotated 90° or 270° its layout box stays the same but
  // its visual content needs the swapped dimensions to fit, so a landscape
  // photo overflows top/bottom. We measure the container and the image's
  // displayed size, then add a uniform scale to the CSS transform so the
  // rotated bounding box fits.
  const applyRotationTransform = useCallback(() => {
    const img = imgRef.current;
    const wrapper = photoDisplayRef.current;
    if (!img || !wrapper) return;

    const cw = wrapper.clientWidth;
    const ch = wrapper.clientHeight;
    const iw = img.naturalWidth;
    const ih = img.naturalHeight;

    if (!cw || !ch || !iw || !ih) {
      img.style.transform = rotation ? `rotate(${rotation}deg)` : '';
      return;
    }

    // ``object-fit: contain`` displays the image at this scale at 0°.
    const baseScale = Math.min(cw / iw, ch / ih, 1);
    const displayedW = iw * baseScale;
    const displayedH = ih * baseScale;

    let extra = 1;
    if (rotation === 90 || rotation === 270) {
      // After a quarter rotation the bounding box becomes
      // displayedH × displayedW; shrink it to fit cw × ch.
      extra = Math.min(cw / displayedH, ch / displayedW, 1);
    }

    img.style.transform = `rotate(${rotation}deg) scale(${extra})`;
  }, [rotation]);

  // Run the layout calculation after every paint that could affect it.
  useLayoutEffect(() => {
    applyRotationTransform();
  }, [applyRotationTransform, photo, isFullscreen]);

  // Recompute on window resize / fullscreen change.
  useEffect(() => {
    const onResize = () => applyRotationTransform();
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, [applyRotationTransform]);

  // Restore (or default to 0) the rotation whenever the active photo changes.
  useEffect(() => {
    setImageError(false);
    if (!photo || !currentSession) {
      setRotation(0);
      return;
    }
    const stored = readRotations(currentSession.id)[photo.id];
    setRotation(typeof stored === 'number' ? stored : 0);
  }, [photo, currentSession]);

  // Handle fullscreen changes
  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(!!document.fullscreenElement);
    };

    document.addEventListener('fullscreenchange', handleFullscreenChange);
    return () => document.removeEventListener('fullscreenchange', handleFullscreenChange);
  }, []);

  const SIDE_KEYS = ['BRIDE', 'GROOM', 'COMMON'];
  const DECISION_KEYS = ['YES', 'NO', 'MAYBE'];

  const toggleTag = (key) => {
    if (!photo) return;
    const currentDecision = photo.selection?.category ?? null;
    const currentSide = photo.selection?.side ?? null;

    if (SIDE_KEYS.includes(key)) {
      onCategoryChange(
        photo.id,
        currentSide === key ? { side: null } : { side: key }
      );
      return;
    }

    if (DECISION_KEYS.includes(key)) {
      onCategoryChange(
        photo.id,
        currentDecision === key ? { category: null } : { category: key }
      );
    }
  };

  const handleRotate = useCallback(() => {
    setRotation((prev) => {
      const next = (prev + 90) % 360;
      if (photo && currentSession) {
        writeRotation(currentSession.id, photo.id, next);
      }
      return next;
    });
  }, [photo, currentSession]);

  const handleClear = () => {
    if (photo) {
      onCategoryChange(photo.id, { category: null, side: null });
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

  useKeyboardNav({
    onLeft: () => handleNavigate('prev'),
    onRight: () => handleNavigate('next'),
    onY: () => toggleTag('YES'),
    onN: () => toggleTag('NO'),
    onM: () => toggleTag('MAYBE'),
    onB: () => toggleTag('BRIDE'),
    onG: () => toggleTag('GROOM'),
    onC: () => toggleTag('COMMON'),
    onX: handleClear,
    onR: handleRotate,
    onSpace: toggleFullscreen,
    onEscape: () => {
      if (document.fullscreenElement) {
        exitFullscreen();
      } else if (showHelp) {
        setShowHelp(false);
      } else if (onBack) {
        onBack();
      }
    },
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

  const handleCategoryChange = (patch) => {
    onCategoryChange(photo.id, patch);
  };

  const imageUrl = photoAPI.getFullImageUrl(photo.id);
  const activeFilterLabels = getActiveFilterLabels(activeFilter);
  const locationLabel = currentFolder?.isAllPhotos
    ? '📚 All photos'
    : (folderName || photo.folder ? `📁 ${folderName || photo.folder}` : null);

  return (
    <div className={`photo-viewer ${isFullscreen ? 'fullscreen' : ''}`} ref={containerRef}>
      <div className="photo-viewer-main">
        <div className="photo-viewer-header">
          <div className="photo-info">
            <h2 className="photo-filename">{photo.filename}</h2>
            <div className="photo-metadata">
              <span className="metadata-item">
                📅 {formatDate(photo.timestamp)}
              </span>
              {locationLabel && (
                <span className="metadata-item">
                  {locationLabel}
                </span>
              )}
              {activeFilterLabels.map((label) => (
                <span key={label} className="metadata-item metadata-filter">
                  {label}
                </span>
              ))}
              <span className="metadata-item">
                📊 {photoIndex + 1} / {totalPhotos}
              </span>
            </div>
          </div>

        <div className="header-actions">
          <button
            className="btn-export"
            onClick={() => setShowTagsDialog(true)}
            title="Export / import tags"
          >
            📦 Tags
          </button>

          <button
            className="btn-icon"
            onClick={handleRotate}
            title="Rotate 90° (R)"
          >
            ↻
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
            onClick={() => (onBack ? onBack() : window.history.back())}
            title="Back to folders"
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

        <div className="photo-display" ref={photoDisplayRef}>
          {imageError ? (
            <div className="photo-error">
              <p>Failed to load image</p>
              <small>{photo.filename}</small>
            </div>
          ) : (
            <img
              ref={imgRef}
              src={imageUrl}
              alt={photo.filename}
              onError={() => setImageError(true)}
              onLoad={applyRotationTransform}
              className="photo-image"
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

      <div className="photo-viewer-footer">
        <CategorySelector
          currentDecision={photo.selection?.category}
          currentSide={photo.selection?.side}
          onChange={handleCategoryChange}
        />

        {!isFullscreen && (
          <div className="keyboard-hints">
            <span>B/G/C Side</span>
            <span>Y/N/M Decision</span>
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
              </div>

              <div className="help-section">
                <h4>View Controls</h4>
                <div className="help-item">
                  <kbd>T</kbd>
                  <span>Toggle thumbnail strip</span>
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

      {/* Tags Dialog */}
      {showTagsDialog && currentSession && (
        <TagsDialog
          sessionId={currentSession.id}
          sessionName={currentSession.name}
          onClose={() => setShowTagsDialog(false)}
        />
      )}
      </div>
    </div>
  );
};

export default PhotoViewer;
