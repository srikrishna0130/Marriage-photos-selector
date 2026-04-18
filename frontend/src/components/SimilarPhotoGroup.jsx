import React, { useState } from 'react';
import { photoAPI } from '../services/api';
import './SimilarPhotoGroup.css';

/**
 * SimilarPhotoGroup - Display group of similar photos
 * 
 * When a photo has similar photos (burst shots, duplicates),
 * this component shows them with:
 * - Best photo highlighted
 * - Expand/collapse view
 * - Side-by-side comparison
 * - Quick actions (keep best, mark duplicates)
 * 
 * Props:
 * - photos: Array of similar photos (sorted by quality)
 * - currentPhotoId: Currently displayed photo ID
 * - onSelect(photoId): Switch to different photo
 * - onCategoryChange(photoId, category): Update photo category
 */
const SimilarPhotoGroup = ({ 
  photos, 
  currentPhotoId, 
  onSelect,
  onCategoryChange
}) => {
  const [expanded, setExpanded] = useState(false);
  const [compareMode, setCompareMode] = useState(false);
  const [selectedForCompare, setSelectedForCompare] = useState([]);

  if (!photos || photos.length === 0) {
    return null;
  }

  // Sort by quality score (highest first)
  const sortedPhotos = [...photos].sort(
    (a, b) => (b.analysis?.quality_score || 0) - (a.analysis?.quality_score || 0)
  );
  
  const bestPhoto = sortedPhotos[0];
  const currentIndex = sortedPhotos.findIndex(p => p.id === currentPhotoId);

  const handleSelectBest = () => {
    if (bestPhoto && onCategoryChange) {
      onCategoryChange(bestPhoto.id, 'YES');
      // Mark others as NO
      sortedPhotos.slice(1).forEach(photo => {
        onCategoryChange(photo.id, 'NO');
      });
    }
  };

  const handleDiscardOthers = () => {
    if (onCategoryChange) {
      sortedPhotos.forEach((photo, idx) => {
        if (idx > 0) {
          onCategoryChange(photo.id, 'NO');
        }
      });
    }
  };

  const toggleCompareSelection = (photoId) => {
    setSelectedForCompare(prev => {
      if (prev.includes(photoId)) {
        return prev.filter(id => id !== photoId);
      } else if (prev.length < 4) {
        return [...prev, photoId];
      }
      return prev;
    });
  };

  const enterCompareMode = () => {
    setCompareMode(true);
    setSelectedForCompare([currentPhotoId]);
  };

  const exitCompareMode = () => {
    setCompareMode(false);
    setSelectedForCompare([]);
  };

  const getCategoryBadge = (category) => {
    const badges = {
      YES: { label: '✓', color: '#22c55e' },
      NO: { label: '✗', color: '#ef4444' },
      MAYBE: { label: '?', color: '#f59e0b' },
      BRIDE: { label: '👰', color: '#ec4899' },
      GROOM: { label: '🤵', color: '#3b82f6' },
      COMMON: { label: '💑', color: '#8b5cf6' },
    };
    return badges[category] || null;
  };

  return (
    <div className={`similar-photo-group ${expanded ? 'expanded' : ''} ${compareMode ? 'compare-mode' : ''}`}>
      {/* Header */}
      <div className="group-header" onClick={() => !compareMode && setExpanded(!expanded)}>
        <div className="header-info">
          <span className="group-icon">📷</span>
          <span className="group-title">
            {photos.length} Similar Photos
          </span>
          <span className="group-hint">
            (Burst shots or duplicates)
          </span>
        </div>
        {!compareMode && (
          <button 
            className="btn-expand"
            aria-label={expanded ? 'Collapse' : 'Expand'}
          >
            {expanded ? '▼' : '▶'}
          </button>
        )}
      </div>

      {/* Expanded Content */}
      {expanded && !compareMode && (
        <div className="group-content">
          {/* Thumbnails Grid */}
          <div className="similar-thumbnails">
            {sortedPhotos.map((photo, idx) => {
              const isCurrent = photo.id === currentPhotoId;
              const isBest = idx === 0;
              const badge = getCategoryBadge(photo.selection?.category);

              return (
                <div 
                  key={photo.id}
                  className={`similar-thumb ${isCurrent ? 'current' : ''} ${isBest ? 'best' : ''}`}
                  onClick={() => onSelect(photo.id)}
                  title={photo.filename}
                >
                  <div className="thumb-image-wrapper">
                    <img 
                      src={photoAPI.getThumbnailUrl(photo.id)} 
                      alt={photo.filename}
                      loading="lazy"
                    />
                    {isBest && (
                      <div className="best-badge" title="Highest quality in group">
                        ⭐ Best
                      </div>
                    )}
                    {isCurrent && (
                      <div className="current-badge">
                        ▶ Current
                      </div>
                    )}
                    {badge && (
                      <div 
                        className="category-mini-badge"
                        style={{ backgroundColor: badge.color }}
                        title={photo.selection?.category}
                      >
                        {badge.label}
                      </div>
                    )}
                  </div>
                  <div className="thumb-info">
                    <div className="thumb-quality">
                      ⭐ {Math.round(photo.analysis?.quality_score || 0)}
                    </div>
                    <div className="thumb-filename">
                      {photo.filename?.substring(0, 15)}...
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Quick Actions */}
          <div className="group-actions">
            <button 
              className="btn-action btn-primary"
              onClick={handleSelectBest}
              title="Mark best photo as YES and others as NO"
            >
              ✓ Keep Best Only
            </button>
            <button 
              className="btn-action btn-secondary"
              onClick={handleDiscardOthers}
              title="Mark all except best as NO"
            >
              − Skip Others
            </button>
            <button 
              className="btn-action btn-compare"
              onClick={enterCompareMode}
              title="Compare photos side-by-side"
            >
              ⚏ Compare
            </button>
          </div>

          {/* Navigation within group */}
          <div className="group-navigation">
            <button
              className="nav-btn"
              onClick={() => {
                const prevIdx = currentIndex - 1;
                if (prevIdx >= 0) {
                  onSelect(sortedPhotos[prevIdx].id);
                }
              }}
              disabled={currentIndex <= 0}
              title="Previous in group"
            >
              ← Previous
            </button>
            <span className="nav-position">
              {currentIndex + 1} of {sortedPhotos.length}
            </span>
            <button
              className="nav-btn"
              onClick={() => {
                const nextIdx = currentIndex + 1;
                if (nextIdx < sortedPhotos.length) {
                  onSelect(sortedPhotos[nextIdx].id);
                }
              }}
              disabled={currentIndex >= sortedPhotos.length - 1}
              title="Next in group"
            >
              Next →
            </button>
          </div>
        </div>
      )}

      {/* Compare Mode */}
      {compareMode && (
        <div className="compare-view">
          <div className="compare-header">
            <h3>Select photos to compare (up to 4)</h3>
            <button 
              className="btn-close-compare"
              onClick={exitCompareMode}
            >
              ✕ Exit Compare
            </button>
          </div>

          {/* Selection Grid */}
          <div className="compare-selection">
            {sortedPhotos.map((photo) => {
              const isSelected = selectedForCompare.includes(photo.id);
              return (
                <div
                  key={photo.id}
                  className={`compare-thumb ${isSelected ? 'selected' : ''}`}
                  onClick={() => toggleCompareSelection(photo.id)}
                >
                  <img 
                    src={photoAPI.getThumbnailUrl(photo.id)} 
                    alt={photo.filename}
                  />
                  {isSelected && (
                    <div className="selection-badge">
                      ✓
                    </div>
                  )}
                  <div className="compare-quality">
                    ⭐ {Math.round(photo.analysis?.quality_score || 0)}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Side-by-side comparison */}
          {selectedForCompare.length >= 2 && (
            <div className="comparison-panel">
              {selectedForCompare.map(photoId => {
                const photo = sortedPhotos.find(p => p.id === photoId);
                if (!photo) return null;

                return (
                  <div key={photoId} className="comparison-item">
                    <img 
                      src={photoAPI.getFullImageUrl(photoId)}
                      alt={photo.filename}
                    />
                    <div className="comparison-details">
                      <div className="detail-row">
                        <strong>Quality:</strong>
                        <span className="quality-value">
                          {Math.round(photo.analysis?.quality_score || 0)}/100
                        </span>
                      </div>
                      {photo.analysis?.is_blurry && (
                        <div className="detail-row warning">
                          ⚠️ Blurry
                        </div>
                      )}
                      {photo.analysis?.face_count > 0 && (
                        <div className="detail-row">
                          👥 {photo.analysis.face_count} faces
                        </div>
                      )}
                      <div className="detail-actions">
                        <button
                          className="btn-mini"
                          onClick={() => onSelect(photo.id)}
                        >
                          View Full
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default SimilarPhotoGroup;
