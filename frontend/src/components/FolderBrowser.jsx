import React from 'react';

/**
 * FolderBrowser — the "home page" for a session.
 *
 * Lists every folder in the session with its tagging progress so the user
 * can pick which folder to work on next. Clicking a folder opens the
 * PhotoViewer scoped to that folder; the user can come back here from there.
 */
const FolderBrowser = ({
  session,
  folders,
  onOpenFolder,
  onExitSession,
  onExport,
}) => {
  const totalPhotos = folders.reduce((s, f) => s + (f.total || 0), 0);
  const totalReviewed = folders.reduce((s, f) => s + (f.reviewed || 0), 0);
  const sessionPct = totalPhotos > 0 ? Math.round((totalReviewed / totalPhotos) * 100) : 0;

  const formatRange = (folder) => {
    const fmt = (s) => (s ? new Date(s).toLocaleString() : null);
    const start = fmt(folder.first_taken);
    const end = fmt(folder.last_taken);
    if (start && end && start !== end) return `${start} — ${end}`;
    return start || '';
  };

  return (
    <div className="folder-browser">
      <header className="folder-browser-header">
        <div>
          <button
            type="button"
            className="btn-secondary"
            onClick={onExitSession}
            title="Pick a different session"
          >
            ← Sessions
          </button>
        </div>
        <div className="folder-browser-title">
          <h1>{session.name}</h1>
          <p className="folder-browser-subtitle">
            {session.photo_dir}
          </p>
        </div>
        <div className="folder-browser-actions">
          <button
            type="button"
            className="btn-export"
            onClick={onExport}
            title="Export tagged photos"
          >
            📦 Export
          </button>
        </div>
      </header>

      <section className="folder-browser-summary">
        <div className="summary-progress">
          <div className="summary-progress-bar">
            <div
              className="summary-progress-fill"
              style={{ width: `${sessionPct}%` }}
            />
          </div>
          <div className="summary-progress-label">
            {totalReviewed.toLocaleString()} / {totalPhotos.toLocaleString()} tagged
            ({sessionPct}%)
          </div>
        </div>
      </section>

      <main className="folder-browser-grid">
        {folders.length === 0 && (
          <div className="folder-empty">No folders found for this session.</div>
        )}
        {folders.map((folder) => {
          const total = folder.total || 0;
          const reviewed = folder.reviewed || 0;
          const pct = total > 0 ? Math.round((reviewed / total) * 100) : 0;
          const isDone = total > 0 && reviewed >= total;
          const cats = folder.by_category || {};
          const displayName = folder.name || '(root)';

          return (
            <button
              type="button"
              key={folder.key}
              className={`folder-card ${isDone ? 'done' : ''}`}
              onClick={() => onOpenFolder(folder)}
              title={`Open ${displayName}`}
            >
              <div className="folder-card-header">
                <span className="folder-icon" aria-hidden="true">📁</span>
                <span className="folder-name">{displayName}</span>
                {isDone && <span className="folder-done-badge">✓</span>}
              </div>

              <div className="folder-card-progress">
                <div className="folder-progress-bar">
                  <div
                    className="folder-progress-fill"
                    style={{ width: `${pct}%` }}
                  />
                </div>
                <div className="folder-progress-label">
                  {reviewed} / {total} tagged · {pct}%
                </div>
              </div>

              <div className="folder-card-cats">
                {cats.YES > 0 && (
                  <span className="cat-chip cat-yes" title="Yes">
                    ✓ {cats.YES}
                  </span>
                )}
                {cats.NO > 0 && (
                  <span className="cat-chip cat-no" title="No">
                    ✗ {cats.NO}
                  </span>
                )}
                {cats.MAYBE > 0 && (
                  <span className="cat-chip cat-maybe" title="Maybe">
                    ? {cats.MAYBE}
                  </span>
                )}
                {cats.BRIDE > 0 && (
                  <span className="cat-chip cat-bride" title="Bride">
                    👰 {cats.BRIDE}
                  </span>
                )}
                {cats.GROOM > 0 && (
                  <span className="cat-chip cat-groom" title="Groom">
                    🤵 {cats.GROOM}
                  </span>
                )}
                {cats.COMMON > 0 && (
                  <span className="cat-chip cat-common" title="Common">
                    💑 {cats.COMMON}
                  </span>
                )}
              </div>

              {(folder.first_taken || folder.last_taken) && (
                <div className="folder-card-range">
                  {formatRange(folder)}
                </div>
              )}
            </button>
          );
        })}
      </main>
    </div>
  );
};

export default FolderBrowser;
