import React from 'react';

const CATEGORIES = [
  { key: 'KEEP', label: 'Keep', shortcut: '1', color: '#22c55e', emoji: '✓' },
  { key: 'MAYBE', label: 'Maybe', shortcut: '2', color: '#f59e0b', emoji: '?' },
  { key: 'SKIP', label: 'Skip', shortcut: '3', color: '#6b7280', emoji: '−' },
  { key: 'FLAG', label: 'Flag', shortcut: '4', color: '#ef4444', emoji: '⚑' },
];

const CategorySelector = ({ currentCategory, onChange, disabled = false }) => {
  return (
    <div className="category-selector">
      <div className="category-label">Categorize:</div>
      <div className="category-buttons">
        {CATEGORIES.map((cat) => (
          <button
            key={cat.key}
            className={`category-btn ${currentCategory === cat.key ? 'selected' : ''}`}
            style={{
              '--category-color': cat.color,
              backgroundColor: currentCategory === cat.key ? cat.color : 'transparent',
              borderColor: cat.color,
              color: currentCategory === cat.key ? '#fff' : cat.color,
            }}
            onClick={() => onChange(cat.key)}
            disabled={disabled}
            title={`${cat.label} (Press ${cat.shortcut})`}
          >
            <span className="category-emoji">{cat.emoji}</span>
            <span className="category-label">{cat.label}</span>
            <span className="category-shortcut">{cat.shortcut}</span>
          </button>
        ))}
      </div>
    </div>
  );
};

export default CategorySelector;
