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
      YES: { label: 'Yes', color: '#22c55e', emoji: '✓' },
      NO: { label: 'No', color: '#ef4444', emoji: '✗' },
      MAYBE: { label: 'Maybe', color: '#f59e0b', emoji: '?' },
      BRIDE: { label: 'Bride', color: '#ec4899', emoji: '👰' },
      GROOM: { label: 'Groom', color: '#3b82f6', emoji: '🤵' },
      COMMON: { label: 'Common', color: '#8b5cf6', emoji: '💑' },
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
