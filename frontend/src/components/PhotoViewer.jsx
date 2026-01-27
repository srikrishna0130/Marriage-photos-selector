import React, { useState, useEffect } from 'react';
import { photoAPI } from '../services/api';
import CategorySelector from './CategorySelector';

const PhotoViewer = ({ photo, onCategoryChange, onNavigate, photoIndex, totalPhotos }) => {
  const [imageError, setImageError] = useState(false);

  useEffect(() => {
    setImageError(false);
  }, [photo]);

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

  return (
    <div className="photo-viewer">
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
          </div>
        </div>

        <button
          className="btn-secondary close-btn"
          onClick={() => window.history.back()}
          title="Back to sessions"
        >
          ← Back
        </button>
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
          currentCategory={photo.selection?.category}
          onChange={handleCategoryChange}
        />

        <div className="keyboard-hints">
          <span>← → Navigate</span>
          <span>1-4 Categorize</span>
        </div>
      </div>

      {photo.analysis && (
        <div className="quality-indicators">
          {photo.analysis.is_blurry && (
            <span className="indicator warning" title="Blurry photo">
              ⚠️ Blurry
            </span>
          )}
          {photo.analysis.face_count > 0 && (
            <span className="indicator info" title="Faces detected">
              👤 {photo.analysis.face_count} {photo.analysis.face_count === 1 ? 'face' : 'faces'}
            </span>
          )}
          {photo.analysis.quality_score && (
            <span className="indicator" title="Quality score">
              ⭐ {Math.round(photo.analysis.quality_score)}
            </span>
          )}
        </div>
      )}
    </div>
  );
};

export default PhotoViewer;
