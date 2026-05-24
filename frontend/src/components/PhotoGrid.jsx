import React, { useEffect, useRef } from 'react';
import { photoAPI } from '../services/api';

const BADGES = {
  YES:    { label: 'Yes',    color: '#22c55e', emoji: '✓' },
  NO:     { label: 'No',     color: '#ef4444', emoji: '✗' },
  MAYBE:  { label: 'Maybe',  color: '#f59e0b', emoji: '?' },
  BRIDE:  { label: 'Bride',  color: '#ec4899', emoji: '👰' },
  GROOM:  { label: 'Groom',  color: '#3b82f6', emoji: '🤵' },
  COMMON: { label: 'Common', color: '#8b5cf6', emoji: '💑' },
};

const PhotoGrid = ({ photos, currentIndex, onPhotoClick }) => {
  const activeRef = useRef(null);

  // Keep the active thumbnail in view as the user navigates. Run after
  // paint so the DOM reflects the new ``active`` class before scrolling.
  // (JSDOM doesn't implement scrollIntoView, hence the type check.)
  useEffect(() => {
    const node = activeRef.current;
    if (!node || typeof node.scrollIntoView !== 'function') return;
    node.scrollIntoView({
      block: 'nearest',
      inline: 'nearest',
      behavior: 'smooth',
    });
  }, [currentIndex]);

  if (!photos || photos.length === 0) {
    return (
      <div className="photo-grid-empty">
        <p>No photos to display</p>
      </div>
    );
  }

  return (
    <div className="photo-grid">
      <div className="photo-grid-header">
        <h3>Photos ({photos.length})</h3>
      </div>
      <div className="photo-grid-container">
        {photos.map((photo, index) => {
          const decisionBadge = BADGES[photo.selection?.category];
          const sideBadge = BADGES[photo.selection?.side];
          const isActive = index === currentIndex;

          return (
            <div
              key={photo.id}
              ref={isActive ? activeRef : null}
              className={`photo-grid-item ${isActive ? 'active' : ''}`}
              onClick={() => onPhotoClick(index)}
              title={photo.filename}
            >
              <div className="photo-thumbnail-wrapper">
                <img
                  src={photoAPI.getThumbnailUrl(photo.id)}
                  alt={photo.filename}
                  className="photo-thumbnail"
                  loading="lazy"
                />
                {sideBadge && (
                  <div
                    className="category-badge category-badge-side"
                    style={{ backgroundColor: sideBadge.color }}
                    title={sideBadge.label}
                  >
                    {sideBadge.emoji}
                  </div>
                )}
                {decisionBadge && (
                  <div
                    className="category-badge category-badge-decision"
                    style={{ backgroundColor: decisionBadge.color }}
                    title={decisionBadge.label}
                  >
                    {decisionBadge.emoji}
                  </div>
                )}
                {isActive && (
                  <div className="active-indicator">
                    <span>▶</span>
                  </div>
                )}
              </div>
              <div className="photo-filename">{photo.filename}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default PhotoGrid;
