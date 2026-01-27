import React from 'react';
import { photoAPI } from '../services/api';

const PhotoGrid = ({ photos, currentIndex, onPhotoClick }) => {
  if (!photos || photos.length === 0) {
    return (
      <div className="photo-grid-empty">
        <p>No photos to display</p>
      </div>
    );
  }

  const getCategoryBadge = (category) => {
    const badges = {
      KEEP: { label: 'Keep', color: '#22c55e', emoji: '✓' },
      MAYBE: { label: 'Maybe', color: '#f59e0b', emoji: '?' },
      SKIP: { label: 'Skip', color: '#6b7280', emoji: '−' },
      FLAG: { label: 'Flag', color: '#ef4444', emoji: '⚑' },
    };
    return badges[category] || null;
  };

  return (
    <div className="photo-grid">
      <div className="photo-grid-header">
        <h3>Photos ({photos.length})</h3>
      </div>
      <div className="photo-grid-container">
        {photos.map((photo, index) => {
          const badge = getCategoryBadge(photo.selection?.category);
          const isActive = index === currentIndex;

          return (
            <div
              key={photo.id}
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
                {badge && (
                  <div
                    className="category-badge"
                    style={{ backgroundColor: badge.color }}
                    title={badge.label}
                  >
                    {badge.emoji}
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
