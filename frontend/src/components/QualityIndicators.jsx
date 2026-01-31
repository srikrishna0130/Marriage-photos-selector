import React from 'react';
import './QualityIndicators.css';

/**
 * QualityIndicators - Show quality analysis badges
 * 
 * Displays:
 * - Blur warning (if photo is blurry)
 * - Face count (if faces detected)
 * - Quality score (0-100 scale with color coding)
 * - Uniqueness indicator (unique, best in group, duplicate)
 * 
 * Props:
 * - isBlurry: boolean - whether photo is detected as blurry
 * - blurScore: number - Laplacian variance blur score
 * - faceCount: number - number of faces detected
 * - qualityScore: number - composite quality score (0-100)
 * - uniquenessType: string - 'unique', 'best_in_group', 'duplicate', null
 * - similarCount: number - count of similar photos in group
 * - compact: boolean - compact display for thumbnails (default: false)
 */
const QualityIndicators = ({ 
  isBlurry, 
  blurScore, 
  faceCount, 
  qualityScore,
  uniquenessType,
  similarCount,
  compact = false
}) => {
  const getQualityClass = (score) => {
    if (score >= 80) return 'quality-high';
    if (score >= 50) return 'quality-medium';
    return 'quality-low';
  };

  const getQualityColor = (score) => {
    if (score >= 80) return '#22c55e'; // green
    if (score >= 50) return '#f59e0b'; // yellow
    return '#ef4444'; // red
  };

  const getUniquenessIcon = () => {
    switch (uniquenessType) {
      case 'unique':
        return { icon: '⭐', label: 'Unique photo', class: 'uniqueness-unique' };
      case 'best_in_group':
        return { icon: '🔗', label: 'Best in similar group', class: 'uniqueness-best' };
      case 'duplicate':
        return { icon: '📋', label: 'Duplicate photo', class: 'uniqueness-duplicate' };
      default:
        return null;
    }
  };

  if (compact) {
    // Compact display for thumbnails
    return (
      <div className="quality-indicators compact">
        {isBlurry && (
          <span className="indicator-badge blur-badge" title="Blurry photo">
            ⚠️
          </span>
        )}
        {faceCount > 0 && (
          <span className="indicator-badge face-badge" title={`${faceCount} face(s)`}>
            👥 {faceCount}
          </span>
        )}
        {qualityScore != null && (
          <span 
            className={`indicator-badge quality-badge ${getQualityClass(qualityScore)}`}
            title={`Quality: ${Math.round(qualityScore)}/100`}
          >
            {Math.round(qualityScore)}
          </span>
        )}
      </div>
    );
  }

  // Full display for photo viewer
  const uniqueness = getUniquenessIcon();

  return (
    <div className="quality-indicators">
      {/* Blur Warning */}
      {isBlurry && (
        <div className="indicator blur-warning" title={`Blur score: ${blurScore?.toFixed(2)}`}>
          <span className="indicator-icon">⚠️</span>
          <span className="indicator-label">Blurry</span>
          {blurScore != null && (
            <span className="indicator-value">{blurScore.toFixed(0)}</span>
          )}
        </div>
      )}
      
      {/* Face Count */}
      {faceCount > 0 && (
        <div className="indicator face-count" title={`${faceCount} face(s) detected`}>
          <span className="indicator-icon">👥</span>
          <span className="indicator-label">{faceCount} {faceCount === 1 ? 'Face' : 'Faces'}</span>
        </div>
      )}
      
      {/* Quality Score */}
      {qualityScore != null && (
        <div 
          className={`indicator quality-score ${getQualityClass(qualityScore)}`}
          title={`Quality score: ${Math.round(qualityScore)}/100`}
          style={{ '--quality-color': getQualityColor(qualityScore) }}
        >
          <span className="indicator-icon">⭐</span>
          <span className="indicator-label">Quality</span>
          <span className="indicator-value">{Math.round(qualityScore)}/100</span>
          <div 
            className="quality-bar"
            style={{ width: `${qualityScore}%` }}
          />
        </div>
      )}
      
      {/* Uniqueness Indicator */}
      {uniqueness && (
        <div 
          className={`indicator uniqueness ${uniqueness.class}`}
          title={uniqueness.label}
        >
          <span className="indicator-icon">{uniqueness.icon}</span>
          <span className="indicator-label">{uniqueness.label}</span>
          {similarCount > 0 && (
            <span className="indicator-value">{similarCount} similar</span>
          )}
        </div>
      )}
    </div>
  );
};

export default QualityIndicators;
