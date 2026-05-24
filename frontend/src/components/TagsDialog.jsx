import React, { useState, useRef } from 'react';
import { tagsAPI } from '../services/api';
import './TagsDialog.css';

/**
 * TagsDialog — lightweight import / export of photo tags.
 *
 * Export side: triggers a browser download of the session's tagged photos
 * as a JSON or CSV file (rows of {folder, filename, category}). No photo
 * files are copied.
 *
 * Import side: uploads a JSON or CSV in the same shape and restores the
 * categories by matching (folder, filename) within the session.
 */
const TagsDialog = ({ sessionId, sessionName, onClose, onImported }) => {
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [importResult, setImportResult] = useState(null);
  const fileInputRef = useRef(null);

  const triggerDownload = (format) => {
    const url = tagsAPI.getDownloadUrl(sessionId, format);
    // Use a hidden anchor so the browser keeps the Content-Disposition filename.
    const a = document.createElement('a');
    a.href = url;
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  const handleImportClick = () => fileInputRef.current?.click();

  const handleFileChosen = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;

    setError(null);
    setImportResult(null);
    setBusy(true);

    try {
      const result = await tagsAPI.importTags(sessionId, file);
      setImportResult(result);
      if (onImported) onImported(result);
    } catch (err) {
      console.error('Tag import failed:', err);
      setError(err.message || 'Import failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="tags-dialog-overlay" onClick={onClose}>
      <div className="tags-dialog" onClick={(e) => e.stopPropagation()}>
        <header className="tags-dialog-header">
          <div>
            <h2>Tags</h2>
            <p className="tags-dialog-subtitle">{sessionName}</p>
          </div>
          <button type="button" className="btn-icon" onClick={onClose} title="Close">
            ×
          </button>
        </header>

        {error && (
          <div className="tags-dialog-error">⚠️ {error}</div>
        )}

        <section className="tags-dialog-section">
          <h3>Export tags</h3>
          <p className="muted">
            Saves every tagged photo as a small file ({'{'} folder, filename, category {'}'}).
            No photo files are copied — this is just your selections, so you can back them up
            or move them to another machine.
          </p>
          <div className="tags-dialog-actions">
            <button
              type="button"
              className="btn-primary"
              onClick={() => triggerDownload('json')}
              disabled={busy}
            >
              ⬇ Download JSON
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => triggerDownload('csv')}
              disabled={busy}
            >
              ⬇ Download CSV
            </button>
          </div>
        </section>

        <section className="tags-dialog-section">
          <h3>Import tags</h3>
          <p className="muted">
            Upload a JSON or CSV exported from this app to restore tags on the photos
            in <strong>{sessionName}</strong>. Photos are matched by folder + filename.
          </p>
          <div className="tags-dialog-actions">
            <button
              type="button"
              className="btn-primary"
              onClick={handleImportClick}
              disabled={busy}
            >
              {busy ? 'Importing…' : '⬆ Choose file…'}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".json,.csv,application/json,text/csv"
              onChange={handleFileChosen}
              hidden
            />
          </div>

          {importResult && (
            <div className="tags-dialog-result">
              <div className="result-row">
                <span className="result-label">Total rows:</span>
                <span>{importResult.total_rows}</span>
              </div>
              <div className="result-row result-ok">
                <span className="result-label">Tags applied:</span>
                <span>{importResult.matched}</span>
              </div>
              {importResult.cleared > 0 && (
                <div className="result-row">
                  <span className="result-label">Tags cleared:</span>
                  <span>{importResult.cleared}</span>
                </div>
              )}
              {importResult.unmatched?.length > 0 && (
                <details className="result-detail">
                  <summary>
                    {importResult.unmatched.length} unmatched (folder + filename not found)
                  </summary>
                  <ul>
                    {importResult.unmatched.slice(0, 20).map((u, i) => (
                      <li key={i}>
                        {u.folder ? `${u.folder} / ` : ''}{u.filename}
                      </li>
                    ))}
                    {importResult.unmatched.length > 20 && (
                      <li>… and {importResult.unmatched.length - 20} more</li>
                    )}
                  </ul>
                </details>
              )}
              {importResult.invalid?.length > 0 && (
                <details className="result-detail">
                  <summary>{importResult.invalid.length} invalid</summary>
                  <ul>
                    {importResult.invalid.slice(0, 20).map((u, i) => (
                      <li key={i}>{u.reason}: {JSON.stringify(u.row)}</li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          )}
        </section>

        <footer className="tags-dialog-footer">
          <button type="button" className="btn-secondary" onClick={onClose}>
            Done
          </button>
        </footer>
      </div>
    </div>
  );
};

export default TagsDialog;
