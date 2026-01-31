import React, { useState } from 'react';

/**
 * ClusterCard - Display individual cluster with metadata
 * 
 * Features:
 * - Display cluster name (editable on double-click)
 * - Show time range and photo count
 * - Show importance indicator
 * - Click handler to navigate
 * - Visual indicator for current cluster
 */
const ClusterCard = ({ 
  cluster, 
  isActive, 
  onClick, 
  onRename 
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [editName, setEditName] = useState(cluster.display_name || '');

  const handleDoubleClick = (e) => {
    e.stopPropagation();
    setIsEditing(true);
    setEditName(cluster.name || cluster.auto_name || '');
  };

  const handleSave = () => {
    if (editName.trim() && editName !== cluster.name) {
      onRename(cluster.id, editName.trim());
    }
    setIsEditing(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') {
      handleSave();
    } else if (e.key === 'Escape') {
      setIsEditing(false);
      setEditName(cluster.display_name || '');
    }
  };

  const formatTime = (timestamp) => {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  const formatDuration = (minutes) => {
    if (!minutes) return '';
    if (minutes < 60) {
      return `${Math.round(minutes)}m`;
    }
    const hours = Math.floor(minutes / 60);
    const mins = Math.round(minutes % 60);
    return mins > 0 ? `${hours}h ${mins}m` : `${hours}h`;
  };

  const getImportanceLevel = (score) => {
    if (score >= 0.8) return 'high';
    if (score >= 0.5) return 'medium';
    return 'low';
  };

  const importanceLevel = getImportanceLevel(cluster.importance_score || 0);

  return (
    <div 
      className={`cluster-card ${isActive ? 'active' : ''} importance-${importanceLevel}`}
      onClick={onClick}
      title={`${cluster.display_name} - ${cluster.photo_count} photos`}
    >
      <div className="cluster-card-header">
        {isEditing ? (
          <input
            type="text"
            className="cluster-name-input"
            value={editName}
            onChange={(e) => setEditName(e.target.value)}
            onBlur={handleSave}
            onKeyDown={handleKeyDown}
            onClick={(e) => e.stopPropagation()}
            autoFocus
          />
        ) : (
          <h4 
            className="cluster-name"
            onDoubleClick={handleDoubleClick}
            title="Double-click to edit"
          >
            {cluster.display_name || cluster.auto_name || `Cluster ${cluster.id.slice(0, 8)}`}
          </h4>
        )}
        
        <div className="importance-indicator" title={`Importance: ${importanceLevel}`}>
          {importanceLevel === 'high' && '⭐⭐⭐'}
          {importanceLevel === 'medium' && '⭐⭐'}
          {importanceLevel === 'low' && '⭐'}
        </div>
      </div>

      <div className="cluster-card-body">
        <div className="cluster-stat">
          <span className="stat-icon">📷</span>
          <span className="stat-value">{cluster.photo_count}</span>
          <span className="stat-label">photos</span>
        </div>

        {cluster.sampled_count > 0 && (
          <div className="cluster-stat">
            <span className="stat-icon">✓</span>
            <span className="stat-value">{cluster.sampled_count}</span>
            <span className="stat-label">sampled</span>
          </div>
        )}

        <div className="cluster-time-range">
          <div className="time-item">
            <span className="time-icon">🕐</span>
            <span className="time-value">{formatTime(cluster.start_time)}</span>
          </div>
          {cluster.start_time && cluster.end_time && (
            <>
              <span className="time-separator">→</span>
              <div className="time-item">
                <span className="time-value">{formatTime(cluster.end_time)}</span>
              </div>
              {cluster.duration_minutes && (
                <span className="duration">({formatDuration(cluster.duration_minutes)})</span>
              )}
            </>
          )}
        </div>
      </div>

      {isActive && (
        <div className="cluster-active-indicator">
          <span>▶</span>
        </div>
      )}
    </div>
  );
};

export default ClusterCard;
