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
 * CategorySelector — two independent toggle rows that can be set in any order.
 *
 * Decision (Yes / No / Maybe) and Side (Bride / Groom / Common) are fully
 * independent: a photo can have either, both, or neither.
 */
const CategorySelector = ({
  currentDecision,
  currentSide,
  onChange,
  disabled = false,
}) => {
  const handleDecision = (key) => {
    onChange(currentDecision === key ? { category: null } : { category: key });
  };

  const handleSide = (key) => {
    onChange(currentSide === key ? { side: null } : { side: key });
  };

  const renderButton = (cat, isActive, onClick) => (
    <button
      key={cat.key}
      type="button"
      className={`category-btn ${isActive ? 'selected' : ''}`}
      style={{
        '--category-color': cat.color,
        backgroundColor: isActive ? cat.color : 'transparent',
        borderColor: cat.color,
        color: isActive ? '#fff' : cat.color,
        opacity: disabled ? 0.4 : 1,
        cursor: disabled ? 'not-allowed' : 'pointer',
      }}
      onClick={onClick}
      disabled={disabled}
      title={`${cat.label} (${cat.shortcut}) — click again to deselect`}
    >
      <span className="category-emoji">{cat.emoji}</span>
      <span className="category-label">{cat.label}</span>
      <span className="category-shortcut">{cat.shortcut}</span>
    </button>
  );

  return (
    <div className="category-selector">
      <div className="category-group">
        <div className="category-group-label">Decision:</div>
        <div className="category-buttons">
          {DECISIONS.map((d) =>
            renderButton(d, currentDecision === d.key, () => handleDecision(d.key))
          )}
        </div>
      </div>
      <div className="category-divider" />
      <div className="category-group">
        <div className="category-group-label">Side:</div>
        <div className="category-buttons">
          {SIDES.map((s) =>
            renderButton(s, currentSide === s.key, () => handleSide(s.key))
          )}
        </div>
      </div>
    </div>
  );
};

export default CategorySelector;
