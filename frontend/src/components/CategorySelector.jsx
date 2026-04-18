import React from 'react';

const DECISION_CATEGORIES = [
  { key: 'YES', label: 'Yes', shortcut: 'Y', color: '#22c55e', emoji: '✓' },
  { key: 'NO', label: 'No', shortcut: 'N', color: '#ef4444', emoji: '✗' },
  { key: 'MAYBE', label: 'Maybe', shortcut: 'M', color: '#f59e0b', emoji: '?' },
];

const SIDE_CATEGORIES = [
  { key: 'BRIDE', label: 'Bride', shortcut: 'B', color: '#ec4899', emoji: '👰' },
  { key: 'GROOM', label: 'Groom', shortcut: 'G', color: '#3b82f6', emoji: '🤵' },
  { key: 'COMMON', label: 'Common', shortcut: 'C', color: '#8b5cf6', emoji: '💑' },
];

const CategorySelector = ({ currentCategory, onChange, disabled = false }) => {
  const handleClick = (key) => {
    // Toggle: clicking same category clears it
    if (currentCategory === key) {
      onChange(null);
    } else {
      onChange(key);
    }
  };

  const renderButton = (cat) => (
    <button
      key={cat.key}
      className={`category-btn ${currentCategory === cat.key ? 'selected' : ''}`}
      style={{
        '--category-color': cat.color,
        backgroundColor: currentCategory === cat.key ? cat.color : 'transparent',
        borderColor: cat.color,
        color: currentCategory === cat.key ? '#fff' : cat.color,
      }}
      onClick={() => handleClick(cat.key)}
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
          {DECISION_CATEGORIES.map(renderButton)}
        </div>
      </div>
      <div className="category-divider" />
      <div className="category-group">
        <div className="category-group-label">Side:</div>
        <div className="category-buttons">
          {SIDE_CATEGORIES.map(renderButton)}
        </div>
      </div>
    </div>
  );
};

export default CategorySelector;
