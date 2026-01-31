import React from 'react';

/**
 * ClusterTimeline - Visual timeline of clusters
 * 
 * Features:
 * - Visual timeline bar across day/event
 * - Proportional bar sizes based on photo count
 * - Color coding by importance
 * - Interactive - click to navigate
 */
const ClusterTimeline = ({ 
  clusters, 
  currentClusterId, 
  onClusterSelect 
}) => {
  if (!clusters || clusters.length === 0) {
    return null;
  }

  const getImportanceColor = (score) => {
    if (score >= 0.8) return '#4CAF50'; // High - green
    if (score >= 0.5) return '#2196F3'; // Medium - blue
    return '#9E9E9E'; // Low - gray
  };

  const totalPhotos = clusters.reduce((sum, cluster) => sum + cluster.photo_count, 0);

  return (
    <div className="cluster-timeline">
      <div className="timeline-label">Timeline</div>
      <div className="timeline-bar">
        {clusters.map((cluster) => {
          const widthPercentage = (cluster.photo_count / totalPhotos) * 100;
          const isActive = cluster.id === currentClusterId;
          const backgroundColor = getImportanceColor(cluster.importance_score || 0);

          return (
            <div
              key={cluster.id}
              className={`timeline-segment ${isActive ? 'active' : ''}`}
              style={{
                width: `${widthPercentage}%`,
                backgroundColor: isActive ? backgroundColor : `${backgroundColor}88`, // Add transparency when not active
              }}
              onClick={() => onClusterSelect(cluster.id)}
              title={`${cluster.display_name || cluster.auto_name}\n${cluster.photo_count} photos\n${new Date(cluster.start_time).toLocaleTimeString()} - ${new Date(cluster.end_time).toLocaleTimeString()}`}
            >
              {isActive && <div className="timeline-active-marker">▼</div>}
            </div>
          );
        })}
      </div>
      <div className="timeline-legend">
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#4CAF50' }}></span>
          <span className="legend-text">High importance</span>
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#2196F3' }}></span>
          <span className="legend-text">Medium</span>
        </div>
        <div className="legend-item">
          <span className="legend-color" style={{ backgroundColor: '#9E9E9E' }}></span>
          <span className="legend-text">Low</span>
        </div>
      </div>
    </div>
  );
};

export default ClusterTimeline;
