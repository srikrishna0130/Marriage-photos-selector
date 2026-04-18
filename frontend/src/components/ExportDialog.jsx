import React, { useState, useEffect } from 'react';
import { exportAPI } from '../services/api';
import './ExportDialog.css';

const ExportDialog = ({ sessionId, sessionName, onClose, onSuccess }) => {
  const [selectedCategories, setSelectedCategories] = useState(['YES', 'MAYBE', 'BRIDE', 'GROOM', 'COMMON']);
  const [outputDir, setOutputDir] = useState('');
  const [useDefaultLocation, setUseDefaultLocation] = useState(true);
  const [preview, setPreview] = useState(null);
  const [isExporting, setIsExporting] = useState(false);
  const [exportProgress, setExportProgress] = useState(null);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const categories = [
    { value: 'YES', label: 'Yes', color: '#22c55e' },
    { value: 'NO', label: 'No', color: '#ef4444' },
    { value: 'MAYBE', label: 'Maybe', color: '#f59e0b' },
    { value: 'BRIDE', label: 'Bride', color: '#ec4899' },
    { value: 'GROOM', label: 'Groom', color: '#3b82f6' },
    { value: 'COMMON', label: 'Common', color: '#8b5cf6' },
  ];

  // Load preview when categories change
  useEffect(() => {
    loadPreview();
  }, [selectedCategories, sessionId]);

  const loadPreview = async () => {
    try {
      setError(null);
      const data = await exportAPI.previewExport(sessionId, selectedCategories);
      setPreview(data);
    } catch (err) {
      console.error('Failed to load export preview:', err);
      setError('Failed to load preview: ' + err.message);
    }
  };

  const toggleCategory = (category) => {
    setSelectedCategories((prev) =>
      prev.includes(category)
        ? prev.filter((c) => c !== category)
        : [...prev, category]
    );
  };

  const handleExport = async () => {
    if (selectedCategories.length === 0) {
      setError('Please select at least one category to export');
      return;
    }

    try {
      setIsExporting(true);
      setError(null);
      setSuccess(null);
      setExportProgress({ current: 0, total: preview?.total_photos || 0 });

      const exportDir = useDefaultLocation ? undefined : outputDir;
      const response = await exportAPI.exportSession(sessionId, selectedCategories, exportDir);

      const stats = response.statistics;
      setSuccess({
        message: 'Export completed successfully!',
        path: stats.export_path,
        totalPhotos: stats.total_photos,
        totalSizeMb: stats.total_size_mb,
        duration: stats.duration_seconds,
      });

      // Call success callback after a short delay
      setTimeout(() => {
        if (onSuccess) {
          onSuccess(stats);
        }
      }, 2000);
    } catch (err) {
      console.error('Export failed:', err);
      setError('Export failed: ' + err.message);
    } finally {
      setIsExporting(false);
      setExportProgress(null);
    }
  };

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  return (
    <div className="export-dialog-overlay" onClick={onClose}>
      <div className="export-dialog" onClick={(e) => e.stopPropagation()}>
        <div className="export-dialog-header">
          <h2>Export Photos</h2>
          <button className="btn-close" onClick={onClose} title="Close" disabled={isExporting}>
            ×
          </button>
        </div>

        <div className="export-dialog-body">
          {/* Success Message */}
          {success && (
            <div className="export-success">
              <div className="success-icon">✓</div>
              <h3>{success.message}</h3>
              <div className="success-details">
                <p>
                  <strong>{success.totalPhotos}</strong> photos exported
                </p>
                <p>
                  Total size: <strong>{success.totalSizeMb} MB</strong>
                </p>
                <p>
                  Duration: <strong>{success.duration}s</strong>
                </p>
                <p className="export-path">
                  <small>
                    <strong>Location:</strong>
                    <br />
                    {success.path}
                  </small>
                </p>
              </div>
            </div>
          )}

          {/* Export Form */}
          {!success && (
            <>
              {/* Category Selection */}
              <div className="export-section">
                <h3>Select Categories to Export</h3>
                <div className="category-checkboxes">
                  {categories.map((cat) => (
                    <label
                      key={cat.value}
                      className={`category-checkbox ${
                        selectedCategories.includes(cat.value) ? 'checked' : ''
                      }`}
                      style={{
                        borderColor: selectedCategories.includes(cat.value) ? cat.color : '#ccc',
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={selectedCategories.includes(cat.value)}
                        onChange={() => toggleCategory(cat.value)}
                        disabled={isExporting}
                      />
                      <span className="category-name">{cat.label}</span>
                      {preview && preview.by_category && (
                        <span className="category-count">
                          ({preview.by_category[cat.value] || 0} photos)
                        </span>
                      )}
                    </label>
                  ))}
                </div>
              </div>

              {/* Export Location */}
              <div className="export-section">
                <h3>Export Location</h3>
                <div className="location-options">
                  <label className="location-option">
                    <input
                      type="radio"
                      checked={useDefaultLocation}
                      onChange={() => setUseDefaultLocation(true)}
                      disabled={isExporting}
                    />
                    <span>Use default location (next to source folder)</span>
                  </label>
                  <label className="location-option">
                    <input
                      type="radio"
                      checked={!useDefaultLocation}
                      onChange={() => setUseDefaultLocation(false)}
                      disabled={isExporting}
                    />
                    <span>Custom location:</span>
                  </label>
                  {!useDefaultLocation && (
                    <input
                      type="text"
                      className="export-path-input"
                      value={outputDir}
                      onChange={(e) => setOutputDir(e.target.value)}
                      placeholder="Enter export directory path"
                      disabled={isExporting}
                    />
                  )}
                </div>
              </div>

              {/* Export Preview */}
              {preview && (
                <div className="export-section export-preview">
                  <h3>Export Summary</h3>
                  <div className="preview-stats">
                    <div className="stat-item">
                      <span className="stat-label">Total Photos:</span>
                      <span className="stat-value">{preview.total_photos}</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Total Size:</span>
                      <span className="stat-value">{preview.total_size_mb.toFixed(2)} MB</span>
                    </div>
                    {preview.by_category &&
                      Object.entries(preview.by_category).map(([category, count]) => (
                        <div key={category} className="stat-item stat-category">
                          <span className="stat-label">
                            {categories.find((c) => c.value === category)?.label}:
                          </span>
                          <span className="stat-value">{count}</span>
                        </div>
                      ))}
                  </div>
                </div>
              )}

              {/* Progress Bar */}
              {isExporting && exportProgress && (
                <div className="export-section">
                  <h3>Exporting...</h3>
                  <div className="progress-bar-container">
                    <div
                      className="progress-bar"
                      style={{
                        width: `${
                          exportProgress.total > 0
                            ? (exportProgress.current / exportProgress.total) * 100
                            : 0
                        }%`,
                      }}
                    />
                  </div>
                  <p className="progress-text">
                    Please wait while photos are being exported...
                  </p>
                </div>
              )}

              {/* Error Message */}
              {error && (
                <div className="export-error">
                  <strong>Error:</strong> {error}
                </div>
              )}
            </>
          )}
        </div>

        <div className="export-dialog-footer">
          {!success && (
            <>
              <button className="btn-secondary" onClick={onClose} disabled={isExporting}>
                Cancel
              </button>
              <button
                className="btn-primary"
                onClick={handleExport}
                disabled={isExporting || selectedCategories.length === 0 || !preview}
              >
                {isExporting ? 'Exporting...' : 'Export Photos'}
              </button>
            </>
          )}
          {success && (
            <button className="btn-primary" onClick={onClose}>
              Close
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default ExportDialog;
