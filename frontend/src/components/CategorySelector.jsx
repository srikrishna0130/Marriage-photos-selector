import React from 'react';

const DECISIONS = [
  { key: 'YES', label: 'Yes', shortcut: 'Y', color: '#22c55e', emoji: '✓' },
  { key: 'NO', label: 'No', shortcut: 'N', color: '#ef4444', emoji: '✗' },
  { key: 'MAYBE', label: 'Maybe', shortcut: 'M', color: '#f59e0b', emoji: '?' },
];

const SIDES = [
  { key: 'BRIDE', label: 'Bride', shortcut: 'B', color: '#ec4899', emoji: '👰' },
  { key: 'GROOM', label: 'Groom', shortcut: 'G', color: '#3b82f6', emoji: '🤵' },
  { key: 'COMMON', label: 'Common', shortcut: 'C', color: '#8b5cf6', emoji: '💑' },
];

/**
 * CategorySelector — two independent toggle rows.
 *
 * Decision (Yes / No / Maybe) is disabled until a side (Bride / Groom /
 * Common) is selected. Clicking a side that is already set clears it;
 * clearing the side also clears the decision because the data model
 * requires a side whenever a decision exists.
 */
const CategorySelector = ({
  currentDecision,
  currentSide,
  onChange,
  disabled = false,
}) => {
  const handleDecision = (key) => {
    if (currentDecision === key) {
      // Always allow clearing — even if pre-migration data left a
      // decision sitting on a side-less row.
      onChange({ category: null });
      return;
    }
    if (!currentSide) return; // can't set a new decision without a side
    onChange({ category: key });
  };

  const handleSide = (key) => {
    if (currentSide === key) {
      // Clearing the side also clears the decision so we never leave a
      // dangling Yes / No / Maybe with no side.
      onChange({ side: null, category: null });
    } else {
      onChange({ side: key });
    }
  };

  const renderButton = (cat, isActive, isDisabled, onClick) => (
    <button
      key={cat.key}
      type="button"
      className={`category-btn ${isActive ? 'selected' : ''}`}
      style={{
        '--category-color': cat.color,
        backgroundColor: isActive ? cat.color : 'transparent',
        borderColor: cat.color,
        color: isActive ? '#fff' : cat.color,
        opacity: isDisabled ? 0.4 : 1,
        cursor: isDisabled ? 'not-allowed' : 'pointer',
      }}
      onClick={onClick}
      disabled={isDisabled}
      title={
        isDisabled
          ? 'Pick a side (Bride / Groom / Common) first'
          : `${cat.label} (${cat.shortcut}) — click again to deselect`
      }
    >
      <span className="category-emoji">{cat.emoji}</span>
      <span className="category-label">{cat.label}</span>
      <span className="category-shortcut">{cat.shortcut}</span>
    </button>
  );

  const decisionDisabled = disabled || !currentSide;

  const decisionButton = (cat) => {
    const isActive = currentDecision === cat.key;
    // A pre-migration orphan (decision set, side null) should still be
    // clickable so the user can clear it; only setting new decisions
    // requires a side.
    const isClickable = !disabled && (currentSide || isActive);
    return (
      <button
        key={cat.key}
        type="button"
        className={`category-btn ${isActive ? 'selected' : ''}`}
        style={{
          '--category-color': cat.color,
          backgroundColor: isActive ? cat.color : 'transparent',
          borderColor: cat.color,
          color: isActive ? '#fff' : cat.color,
          opacity: isClickable ? 1 : 0.4,
          cursor: isClickable ? 'pointer' : 'not-allowed',
        }}
        onClick={() => handleDecision(cat.key)}
        disabled={!isClickable}
        title={
          !isClickable
            ? 'Pick a side (Bride / Groom / Common) first'
            : `${cat.label} (${cat.shortcut}) — click again to deselect`
        }
      >
        <span className="category-emoji">{cat.emoji}</span>
        <span className="category-label">{cat.label}</span>
        <span className="category-shortcut">{cat.shortcut}</span>
      </button>
    );
  };

  return (
    <div className="category-selector">
      <div className="category-group">
        <div className="category-group-label">Side:</div>
        <div className="category-buttons">
          {SIDES.map((s) =>
            renderButton(s, currentSide === s.key, disabled, () => handleSide(s.key))
          )}
        </div>
      </div>
      <div className="category-divider" />
      <div className="category-group">
        <div className="category-group-label">
          Decision:
          {!currentSide && (
            <span className="category-hint"> (pick a side first)</span>
          )}
        </div>
        <div className="category-buttons">{DECISIONS.map(decisionButton)}</div>
      </div>
    </div>
  );
};

export default CategorySelector;
