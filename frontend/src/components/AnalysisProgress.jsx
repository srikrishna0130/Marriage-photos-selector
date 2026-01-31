import React from 'react';
import './AnalysisProgress.css';

const PHASE_INFO = {
  idle: { label: 'Idle', icon: '⏸️', description: 'Waiting to start' },
  scanning: { label: 'Scanning Photos', icon: '🔍', description: 'Finding all photos in directory' },
  clustering: { label: 'Clustering', icon: '📊', description: 'Grouping photos by time' },
  analyzing_quality: { label: 'Analyzing Quality', icon: '🔬', description: 'Detecting blur and faces' },
  grouping_similar: { label: 'Finding Similar Photos', icon: '🖼️', description: 'Grouping duplicate images' },
  calculating_scores: { label: 'Calculating Scores', icon: '⭐', description: 'Computing quality scores' },
  sampling: { label: 'Smart Sampling', icon: '🎯', description: 'Selecting best photos for review' },
  complete: { label: 'Complete', icon: '✅', description: 'Analysis finished successfully' },
  error: { label: 'Error', icon: '❌', description: 'Analysis failed' },
};

const formatTime = (seconds) => {
  if (!seconds || seconds <= 0) return 'calculating...';
  
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  
  if (mins > 0) {
    return `${mins}m ${secs}s`;
  }
  return `${secs}s`;
};

const AnalysisProgress = ({ progress, onClose }) => {
  if (!progress) return null;

  const phaseInfo = PHASE_INFO[progress.phase] || PHASE_INFO.idle;
  const isComplete = progress.phase === 'complete';
  const isError = progress.phase === 'error';
  const isRunning = !isComplete && !isError && progress.phase !== 'idle';

  // Define phases for checklist
  const phases = [
    'scanning',
    'clustering',
    'analyzing_quality',
    'grouping_similar',
    'calculating_scores',
    'sampling',
  ];

  const currentPhaseIndex = phases.indexOf(progress.phase);

  return (
    <div className="analysis-progress-overlay">
      <div className="analysis-progress-modal">
        <div className="analysis-progress-header">
          <h2>
            <span className="phase-icon">{phaseInfo.icon}</span>
            {phaseInfo.label}
          </h2>
          {isComplete && onClose && (
            <button className="close-button" onClick={onClose} aria-label="Close">
              ×
            </button>
          )}
        </div>

        <div className="analysis-progress-content">
          {/* Progress bar */}
          {isRunning && (
            <div className="progress-bar-container">
              <div className="progress-bar-track">
                <div
                  className="progress-bar-fill"
                  style={{ width: `${progress.percentage}%` }}
                />
              </div>
              <div className="progress-percentage">
                {Math.round(progress.percentage)}%
              </div>
            </div>
          )}

          {/* Status message */}
          <p className="progress-message">{progress.message || phaseInfo.description}</p>

          {/* ETA */}
          {isRunning && progress.eta_seconds !== null && (
            <p className="progress-eta">
              Estimated time remaining: {formatTime(progress.eta_seconds)}
            </p>
          )}

          {/* Phase checklist */}
          {(isRunning || isComplete) && (
            <div className="phase-checklist">
              <h3>Pipeline Steps</h3>
              <ul>
                {phases.map((phase, index) => {
                  const info = PHASE_INFO[phase];
                  const isCompleted = index < currentPhaseIndex || isComplete;
                  const isCurrent = phase === progress.phase;
                  const isPending = index > currentPhaseIndex && !isComplete;

                  return (
                    <li
                      key={phase}
                      className={`
                        phase-item
                        ${isCompleted ? 'completed' : ''}
                        ${isCurrent ? 'current' : ''}
                        ${isPending ? 'pending' : ''}
                      `}
                    >
                      <span className="phase-status">
                        {isCompleted && '✓'}
                        {isCurrent && '◉'}
                        {isPending && '○'}
                      </span>
                      <span className="phase-label">{info.label}</span>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}

          {/* Error display */}
          {isError && (
            <div className="error-display">
              <p className="error-message">
                <strong>Error:</strong> {progress.error}
              </p>
              <p className="error-help">
                Please check the backend logs for more details or try creating a new session.
              </p>
            </div>
          )}

          {/* Complete message */}
          {isComplete && (
            <div className="complete-display">
              <p className="complete-message">
                Analysis completed successfully! You can now review your photos.
              </p>
              {onClose && (
                <button className="start-review-button" onClick={onClose}>
                  Start Reviewing Photos
                </button>
              )}
            </div>
          )}
        </div>

        {/* Timestamps */}
        {(isComplete || isError) && (
          <div className="analysis-progress-footer">
            {progress.started_at && (
              <div className="timestamp">
                Started: {new Date(progress.started_at).toLocaleString()}
              </div>
            )}
            {progress.completed_at && (
              <div className="timestamp">
                Completed: {new Date(progress.completed_at).toLocaleString()}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default AnalysisProgress;
