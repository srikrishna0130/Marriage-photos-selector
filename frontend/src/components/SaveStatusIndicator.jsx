import React from 'react';
import './SaveStatusIndicator.css';

/**
 * SaveStatusIndicator - Visual feedback for save operations
 * 
 * @param {string} status - Save status: 'idle', 'saving', 'saved', 'error'
 * @param {string} error - Error message if status is 'error'
 * @param {boolean} autoHide - Whether to auto-hide after successful save (default: true)
 */
const SaveStatusIndicator = ({ status, error = null, autoHide = true }) => {
  // Don't show anything when idle (unless autoHide is false)
  if (status === 'idle' && autoHide) {
    return null;
  }

  const getStatusIcon = () => {
    switch (status) {
      case 'saving':
        return (
          <span className="status-icon spinner" title="Saving...">
            ⏳
          </span>
        );
      case 'saved':
        return (
          <span className="status-icon checkmark" title="Saved">
            ✓
          </span>
        );
      case 'error':
        return (
          <span className="status-icon warning" title={error || 'Save failed'}>
            ⚠
          </span>
        );
      default:
        return null;
    }
  };

  const getStatusText = () => {
    switch (status) {
      case 'saving':
        return 'Saving...';
      case 'saved':
        return 'Saved';
      case 'error':
        return error || 'Save failed';
      default:
        return '';
    }
  };

  return (
    <div className={`save-status-indicator status-${status}`}>
      {getStatusIcon()}
      <span className="status-text">{getStatusText()}</span>
    </div>
  );
};

export default SaveStatusIndicator;
