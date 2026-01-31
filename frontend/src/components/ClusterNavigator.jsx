import React, { useState } from 'react';
import ClusterCard from './ClusterCard';
import ClusterTimeline from './ClusterTimeline';
import './ClusterNavigator.css';

/**
 * ClusterNavigator - Navigate between photo clusters
 * 
 * Features:
 * - List all clusters with stats
 * - Show current cluster
 * - Click to jump to cluster
 * - Visual timeline representation
 * - Edit cluster names
 */
const ClusterNavigator = ({ 
  clusters = [], 
  currentClusterId, 
  onClusterSelect,
  onClusterRename,
  isVisible = true
}) => {
  const [isCollapsed, setIsCollapsed] = useState(false);

  if (!isVisible) {
    return null;
  }

  const handleToggleCollapse = () => {
    setIsCollapsed(!isCollapsed);
  };

  const sortedClusters = [...clusters].sort((a, b) => {
    const timeA = new Date(a.start_time).getTime();
    const timeB = new Date(b.start_time).getTime();
    return timeA - timeB;
  });

  const currentClusterIndex = sortedClusters.findIndex(c => c.id === currentClusterId);
  const totalClusters = sortedClusters.length;

  return (
    <div className={`cluster-navigator ${isCollapsed ? 'collapsed' : ''}`}>
      <div className="cluster-navigator-header">
        <h3 className="navigator-title">
          Clusters
          {totalClusters > 0 && (
            <span className="cluster-count"> ({totalClusters})</span>
          )}
        </h3>
        <button 
          className="btn-toggle-collapse"
          onClick={handleToggleCollapse}
          title={isCollapsed ? 'Expand' : 'Collapse'}
        >
          {isCollapsed ? '▶' : '◀'}
        </button>
      </div>

      {!isCollapsed && (
        <>
          {/* Timeline visualization */}
          {sortedClusters.length > 0 && (
            <ClusterTimeline
              clusters={sortedClusters}
              currentClusterId={currentClusterId}
              onClusterSelect={onClusterSelect}
            />
          )}

          {/* Current cluster indicator */}
          {currentClusterId && currentClusterIndex !== -1 && (
            <div className="current-cluster-info">
              <span className="info-label">Current:</span>
              <span className="info-value">
                {currentClusterIndex + 1} of {totalClusters}
              </span>
            </div>
          )}

          {/* Cluster list */}
          <div className="cluster-list">
            {sortedClusters.length === 0 ? (
              <div className="empty-state">
                <p>No clusters found</p>
                <small>Clusters will appear after running analysis</small>
              </div>
            ) : (
              sortedClusters.map((cluster) => (
                <ClusterCard
                  key={cluster.id}
                  cluster={cluster}
                  isActive={cluster.id === currentClusterId}
                  onClick={() => onClusterSelect(cluster.id)}
                  onRename={onClusterRename}
                />
              ))
            )}
          </div>

          {/* Keyboard shortcuts hint */}
          <div className="keyboard-hint">
            <small>Use ↑↓ or PgUp/PgDn to navigate clusters</small>
          </div>
        </>
      )}

      {isCollapsed && currentClusterId && (
        <div className="collapsed-indicator">
          <span className="indicator-number">
            {currentClusterIndex + 1}/{totalClusters}
          </span>
        </div>
      )}
    </div>
  );
};

export default ClusterNavigator;
