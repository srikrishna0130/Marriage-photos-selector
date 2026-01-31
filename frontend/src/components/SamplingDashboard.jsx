import React, { useState } from 'react';
import { sessionAPI } from '../services/api';
import './SamplingDashboard.css';

/**
 * SamplingDashboard - Component for configuring and running smart sampling
 * 
 * Displays:
 * - Sampling configuration (target count, min per cluster)
 * - Run sampling button
 * - Results after sampling (clusters, samples per cluster)
 * - Before/after statistics
 * - Filter toggle for sampled photos
 */
const SamplingDashboard = ({ sessionId, totalPhotos, onSamplingComplete }) => {
  const [targetCount, setTargetCount] = useState(500);
  const [minPerCluster, setMinPerCluster] = useState(5);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const handleRunSampling = async () => {
    setIsRunning(true);
    setError(null);
    setResult(null);

    try {
      const response = await sessionAPI.sampleSession(sessionId, targetCount, minPerCluster);
      
      if (response.status === 'ready') {
        setResult({
          statistics: response.statistics,
          allocationDetails: response.allocation_details
        });
        
        // Notify parent component
        if (onSamplingComplete) {
          onSamplingComplete(response.statistics);
        }
      } else {
        throw new Error('Sampling did not complete successfully');
      }
    } catch (err) {
      setError(err.message || 'Failed to run sampling');
      console.error('Sampling error:', err);
    } finally {
      setIsRunning(false);
    }
  };

  const handleTargetCountChange = (e) => {
    const value = parseInt(e.target.value, 10);
    if (value >= 10 && value <= totalPhotos) {
      setTargetCount(value);
    }
  };

  const handleMinPerClusterChange = (e) => {
    const value = parseInt(e.target.value, 10);
    if (value >= 1 && value <= 50) {
      setMinPerCluster(value);
    }
  };

  const reductionPercent = totalPhotos > 0 
    ? ((1 - targetCount / totalPhotos) * 100).toFixed(1)
    : 0;

  return (
    <div className="sampling-dashboard">
      <div className="sampling-header">
        <h2>Smart Sampling</h2>
        <p className="sampling-description">
          Reduce the number of photos to review by intelligently selecting
          representative samples from each cluster.
        </p>
      </div>

      <div className="sampling-config">
        <h3>Configuration</h3>
        
        <div className="config-row">
          <label htmlFor="target-count">
            Target Count:
            <span className="label-hint">
              Number of photos to sample (~{reductionPercent}% reduction)
            </span>
          </label>
          <div className="input-group">
            <input
              id="target-count"
              type="number"
              min="10"
              max={totalPhotos}
              value={targetCount}
              onChange={handleTargetCountChange}
              disabled={isRunning}
            />
            <span className="input-suffix">photos</span>
          </div>
          <input
            type="range"
            min="10"
            max={totalPhotos}
            value={targetCount}
            onChange={handleTargetCountChange}
            disabled={isRunning}
            className="range-slider"
          />
        </div>

        <div className="config-row">
          <label htmlFor="min-per-cluster">
            Minimum per Cluster:
            <span className="label-hint">
              Ensures every cluster is represented
            </span>
          </label>
          <div className="input-group">
            <input
              id="min-per-cluster"
              type="number"
              min="1"
              max="50"
              value={minPerCluster}
              onChange={handleMinPerClusterChange}
              disabled={isRunning}
            />
            <span className="input-suffix">photos</span>
          </div>
        </div>

        <button
          className="run-sampling-button"
          onClick={handleRunSampling}
          disabled={isRunning || totalPhotos === 0}
        >
          {isRunning ? 'Running Sampling...' : 'Run Smart Sampling'}
        </button>

        {error && (
          <div className="sampling-error">
            <strong>Error:</strong> {error}
          </div>
        )}
      </div>

      {result && (
        <div className="sampling-results">
          <h3>Sampling Results</h3>
          
          <div className="statistics-grid">
            <div className="stat-card">
              <div className="stat-label">Total Photos</div>
              <div className="stat-value">{result.statistics.total_photos}</div>
            </div>
            
            <div className="stat-card highlight">
              <div className="stat-label">Sampled</div>
              <div className="stat-value">{result.statistics.sampled_count}</div>
            </div>
            
            <div className="stat-card">
              <div className="stat-label">Reduction</div>
              <div className="stat-value">{result.statistics.reduction_percent}%</div>
            </div>
            
            <div className="stat-card">
              <div className="stat-label">Clusters</div>
              <div className="stat-value">{result.statistics.cluster_count}</div>
            </div>
            
            <div className="stat-card">
              <div className="stat-label">Avg per Cluster</div>
              <div className="stat-value">{result.statistics.avg_per_cluster}</div>
            </div>
            
            <div className="stat-card">
              <div className="stat-label">Min / Max Allocation</div>
              <div className="stat-value">
                {result.statistics.min_allocation} / {result.statistics.max_allocation}
              </div>
            </div>
          </div>

          <div className="allocation-details">
            <h4>Samples per Cluster</h4>
            <div className="allocation-list">
              {Object.values(result.allocationDetails).map((detail) => (
                <div key={detail.cluster_id} className="allocation-item">
                  <div className="allocation-info">
                    <span className="cluster-id">{detail.cluster_id.substring(0, 8)}</span>
                    <span className="cluster-size">
                      {detail.selected} / {detail.cluster_size} photos
                    </span>
                  </div>
                  <div className="allocation-bar">
                    <div
                      className="allocation-fill"
                      style={{
                        width: `${(detail.selected / detail.cluster_size) * 100}%`
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="sampling-actions">
            <p className="action-hint">
              Use the filter toggle in the photo viewer to show only sampled photos.
            </p>
          </div>
        </div>
      )}

      {!result && !isRunning && totalPhotos === 0 && (
        <div className="sampling-empty">
          <p>No photos available. Please scan a directory first.</p>
        </div>
      )}
    </div>
  );
};

export default SamplingDashboard;
