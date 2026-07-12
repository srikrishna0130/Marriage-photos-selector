import React from 'react';

const DECISION_FILTERS = [
  { value: null, label: 'All' },
  { value: 'UNTAGGED', label: 'Untagged' },
  { value: 'YES', label: '✓ Yes' },
  { value: 'NO', label: '✗ No' },
  { value: 'MAYBE', label: '? Maybe' },
];

const TAG_FILTERS = [
  { value: null, label: 'All' },
  { value: 'UNSIDED', label: 'No tag' },
  { value: 'BRIDE', label: '👰 Bride' },
  { value: 'GROOM', label: '🤵 Groom' },
  { value: 'COMMON', label: '💑 Common' },
];

const toNumber = (value, fallback = 0) => {
  const num = Number(value);
  return Number.isFinite(num) ? num : fallback;
};

const formatNumber = (value) => toNumber(value).toLocaleString();

const getFolderMatching = (folder) =>
  toNumber(
    folder.matching ?? folder.matched ?? folder.filtered ?? folder.matching_count,
    toNumber(folder.total)
  );

const getCountsObject = (source, keys) => {
  const containers = [source, source?.counts, source?.filter_counts, source?.filters];
  for (const container of containers) {
    for (const key of keys) {
      if (container?.[key] && typeof container[key] === 'object') return container[key];
    }
  }
  return {};
};

const getCount = (counts, key, fallback = 0) => {
  if (!key) {
    return toNumber(
      counts.ALL ?? counts.all ?? counts.total ?? counts.TOTAL,
      fallback
    );
  }

  return toNumber(
    counts[key] ?? counts[key.toLowerCase()] ?? counts[key.toUpperCase()],
    fallback
  );
};

const aggregateCounts = (folders) => {
  const decision = { ALL: 0, UNTAGGED: 0, YES: 0, NO: 0, MAYBE: 0 };
  const side = { ALL: 0, UNSIDED: 0, BRIDE: 0, GROOM: 0, COMMON: 0 };

  folders.forEach((folder) => {
    const total = toNumber(folder.total);
    const decisions = getCountsObject(folder, [
      'by_decision',
      'decision_counts',
      'decisions',
      'decision',
      'by_category',
    ]);
    const sides = getCountsObject(folder, [
      'by_side',
      'side_counts',
      'sides',
      'side',
      'by_category',
    ]);

    const yes = getCount(decisions, 'YES');
    const no = getCount(decisions, 'NO');
    const maybe = getCount(decisions, 'MAYBE');
    const bride = getCount(sides, 'BRIDE');
    const groom = getCount(sides, 'GROOM');
    const common = getCount(sides, 'COMMON');

    decision.ALL += getCount(decisions, null, total);
    decision.YES += yes;
    decision.NO += no;
    decision.MAYBE += maybe;
    decision.UNTAGGED += getCount(
      decisions,
      'UNTAGGED',
      Math.max(0, total - yes - no - maybe)
    );

    side.ALL += getCount(sides, null, total);
    side.BRIDE += bride;
    side.GROOM += groom;
    side.COMMON += common;
    side.UNSIDED += getCount(
      sides,
      'UNSIDED',
      Math.max(0, total - bride - groom - common)
    );
  });

  return { decision, side };
};

const summarizeFolders = (folders, folderSummary) => {
  const totalFromFolders = folders.reduce((sum, f) => sum + toNumber(f.total), 0);
  const matchingFromFolders = folders.reduce((sum, f) => sum + getFolderMatching(f), 0);
  const aggregate = aggregateCounts(folders);

  const decisionCounts = {
    ...aggregate.decision,
    ...getCountsObject(folderSummary, [
      'by_decision',
      'decision_counts',
      'decisions',
      'decision',
      'by_category',
    ]),
  };
  const sideCounts = {
    ...aggregate.side,
    ...getCountsObject(folderSummary, [
      'by_side',
      'side_counts',
      'sides',
      'side',
    ]),
  };

  const total = toNumber(
    folderSummary?.total ?? folderSummary?.total_photos ?? folderSummary?.totalPhotos,
    totalFromFolders
  );
  const matching = toNumber(
    folderSummary?.matching ??
      folderSummary?.matched ??
      folderSummary?.filtered ??
      folderSummary?.matching_photos ??
      folderSummary?.matchingPhotos,
    matchingFromFolders
  );

  decisionCounts.ALL = getCount(decisionCounts, null, total);
  sideCounts.ALL = getCount(sideCounts, null, total);

  return { total, matching, decisionCounts, sideCounts };
};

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
  folderSummary,
  filter = { decision: [], side: [] },
  refreshing = false,
  setFilter,
  onOpenFolder,
  onOpenAllPhotos,
  onExitSession,
  onExport,
}) => {
  // Filters are multi-select (OR within a dimension). Accept arrays, but
  // also tolerate the legacy scalar/null shape so callers/tests passing a
  // single value keep working.
  const toArray = (value) =>
    Array.isArray(value) ? value : value == null || value === '' ? [] : [value];
  const activeFilter = {
    decision: toArray(filter?.decision),
    side: toArray(filter?.side),
  };
  const filterActive =
    activeFilter.decision.length > 0 || activeFilter.side.length > 0;
  const summary = summarizeFolders(folders, folderSummary);
  const totalPhotos = summary.total;
  const matchingPhotos = summary.matching;
  const totalReviewed = folders.reduce((s, f) => s + (f.reviewed || 0), 0);
  // The progress bars on every card always show *tagging progress* — that's
  // the number the user actually cares about ("how much of this is done?").
  // ``matching`` is a count, not a progress fraction, so showing it as a %
  // is meaningless (it would read 100% under no filter, which is noise).
  const sessionPct = totalPhotos > 0 ? Math.round((totalReviewed / totalPhotos) * 100) : 0;

  const formatRange = (folder) => {
    const fmt = (s) => (s ? new Date(s).toLocaleString() : null);
    const start = fmt(folder.first_taken);
    const end = fmt(folder.last_taken);
    if (start && end && start !== end) return `${start} — ${end}`;
    return start || '';
  };

  const handleFilterClick = (dimension, value) => {
    const current = activeFilter[dimension];
    // The "All" chip (value === null) clears every selection in this row.
    if (value === null) {
      setFilter?.({ [dimension]: [] });
      return;
    }
    // Otherwise toggle the clicked value in/out of the OR set.
    const next = current.includes(value)
      ? current.filter((v) => v !== value)
      : [...current, value];
    setFilter?.({ [dimension]: next });
  };

  const renderFilterRow = (dimension, label, chips, counts, ariaLabel = `${label} filters`) => (
    <div className="filter-row" aria-label={ariaLabel}>
      <span className="filter-row-label">{label}</span>
      <div className="filter-chips">
        {chips.map((chip) => {
          const values = activeFilter[dimension];
          // "All" is active only when nothing is selected; value chips are
          // active when present in the OR set (so several can be active).
          const isActive =
            chip.value === null ? values.length === 0 : values.includes(chip.value);
          const count = getCount(counts, chip.value, chip.value === null ? totalPhotos : 0);
          return (
            <button
              type="button"
              key={chip.value ?? 'ALL'}
              className={`filter-chip ${isActive ? 'active' : ''}`}
              aria-pressed={isActive}
              onClick={() => handleFilterClick(dimension, chip.value)}
            >
              {chip.label} ({formatNumber(count)})
            </button>
          );
        })}
      </div>
    </div>
  );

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
            {totalReviewed.toLocaleString()} / {formatNumber(totalPhotos)} tagged
            ({sessionPct}%)
          </div>
        </div>
      </section>

      <section className={`folder-filter-strip ${refreshing ? 'refreshing' : ''}`}>
        <div className="filter-strip-title">
          Show:
          {refreshing && <span className="filter-refreshing-dot" aria-label="Updating">●</span>}
        </div>
        {renderFilterRow('decision', 'Decision', DECISION_FILTERS, summary.decisionCounts)}
        {renderFilterRow('side', 'Tags', TAG_FILTERS, summary.sideCounts, 'Tag filters')}
      </section>

      <main className="folder-browser-grid">
        <button
          type="button"
          className="folder-card all-photos-card"
          onClick={onOpenAllPhotos}
          title="Open all photos"
        >
          <div className="folder-card-header">
            <span className="folder-icon" aria-hidden="true">📚</span>
            <span className="folder-name">All photos</span>
          </div>

          {filterActive ? (
            <div className="all-photos-count">
              {formatNumber(matchingPhotos)} matching
              <span className="muted">
                {' '}· {formatNumber(totalReviewed)} of {formatNumber(totalPhotos)} tagged
              </span>
            </div>
          ) : (
            <div className="all-photos-count">
              {formatNumber(totalReviewed)} of {formatNumber(totalPhotos)} tagged
              <span className="muted"> · {sessionPct}%</span>
            </div>
          )}

          <div className="folder-card-progress">
            <div className="folder-progress-bar">
              <div
                className="folder-progress-fill"
                style={{ width: `${sessionPct}%` }}
              />
            </div>
          </div>
        </button>

        {folders.length === 0 && (
          <div className="folder-empty">No folders found for this session.</div>
        )}
        {folders.map((folder) => {
          const total = toNumber(folder.total);
          const matching = getFolderMatching(folder);
          const reviewed = folder.reviewed || 0;
          // The progress bar tracks *tagging progress* (how much of the
          // folder is reviewed). ``matching`` is a count under the current
          // filter and is shown as a separate number, not as a percentage
          // (showing 100% when nothing is filtered conveys nothing).
          const taggedPct = total > 0 ? Math.round((reviewed / total) * 100) : 0;
          const isDone = total > 0 && reviewed >= total;
          const decisionCats = getCountsObject(folder, [
            'by_decision',
            'decision_counts',
            'decisions',
            'decision',
            'by_category',
          ]);
          const sideCats = getCountsObject(folder, [
            'by_side',
            'side_counts',
            'sides',
            'side',
            'by_category',
          ]);
          const displayName = folder.name || '(root)';

          return (
            <button
              type="button"
              key={folder.key}
              className={`folder-card ${isDone ? 'done' : ''} ${matching === 0 ? 'dimmed' : ''}`}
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
                    style={{ width: `${taggedPct}%` }}
                  />
                </div>
                <div className="folder-progress-label">
                  {filterActive ? (
                    <>
                      {formatNumber(matching)} matching
                      <span className="muted">
                        {' '}· {formatNumber(reviewed)} of {formatNumber(total)} tagged
                      </span>
                    </>
                  ) : (
                    <>
                      {formatNumber(reviewed)} of {formatNumber(total)} tagged
                      <span className="muted"> · {taggedPct}%</span>
                    </>
                  )}
                </div>
              </div>

              <div className="folder-card-cats">
                {getCount(decisionCats, 'YES') > 0 && (
                  <span className="cat-chip cat-yes" title="Yes">
                    ✓ {formatNumber(getCount(decisionCats, 'YES'))}
                  </span>
                )}
                {getCount(decisionCats, 'NO') > 0 && (
                  <span className="cat-chip cat-no" title="No">
                    ✗ {formatNumber(getCount(decisionCats, 'NO'))}
                  </span>
                )}
                {getCount(decisionCats, 'MAYBE') > 0 && (
                  <span className="cat-chip cat-maybe" title="Maybe">
                    ? {formatNumber(getCount(decisionCats, 'MAYBE'))}
                  </span>
                )}
                {getCount(sideCats, 'BRIDE') > 0 && (
                  <span className="cat-chip cat-bride" title="Bride">
                    👰 {formatNumber(getCount(sideCats, 'BRIDE'))}
                  </span>
                )}
                {getCount(sideCats, 'GROOM') > 0 && (
                  <span className="cat-chip cat-groom" title="Groom">
                    🤵 {formatNumber(getCount(sideCats, 'GROOM'))}
                  </span>
                )}
                {getCount(sideCats, 'COMMON') > 0 && (
                  <span className="cat-chip cat-common" title="Common">
                    💑 {formatNumber(getCount(sideCats, 'COMMON'))}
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
