import React, { useState } from 'react';
import './FilterPanel.css';

/**
 * FilterPanel - Photo quality and content filters
 * 
 * Provides filtering controls for:
 * - Hiding blurry photos
 * - Showing only photos with faces
 * - Quality threshold slider
 * - Hiding duplicates
 * - Category filters
 * 
 * Props:
 * - filters: Current filter state object
 * - onFiltersChange(newFilters): Callback when filters change
 * - stats: Photo statistics for filter counts
 */
const FilterPanel = ({ filters = {}, onFiltersChange, stats = {} }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  const handleFilterChange = (filterKey, value) => {
    const newFilters = { ...filters, [filterKey]: value };
    onFiltersChange(newFilters);
  };

  const handleResetFilters = () => {
    onFiltersChange({
      hideBlurry: false,
      onlyWithFaces: false,
      minQuality: 0,
      hideDuplicates: false,
      categories: []
    });
  };

  const activeFilterCount = Object.values(filters).filter(v => 
    v !== false && v !== 0 && !(Array.isArray(v) && v.length === 0)
  ).length;

  return (
    <div className={`filter-panel ${isExpanded ? 'expanded' : ''}`}>
      {/* Toggle Button */}
      <button 
        className="filter-toggle"
        onClick={() => setIsExpanded(!isExpanded)}
        title="Toggle filters"
      >
        <span className="toggle-icon">🔍</span>
        <span className="toggle-label">Filters</span>
        {activeFilterCount > 0 && (
          <span className="filter-count-badge">{activeFilterCount}</span>
        )}
        <span className="toggle-arrow">{isExpanded ? '▼' : '▶'}</span>
      </button>

      {/* Filter Content */}
      {isExpanded && (
        <div className="filter-content">
          {/* Quality Filters Section */}
          <div className="filter-section">
            <h4 className="section-title">Quality Filters</h4>
            
            {/* Hide Blurry Photos */}
            <label className="filter-option">
              <input
                type="checkbox"
                checked={filters.hideBlurry || false}
                onChange={(e) => handleFilterChange('hideBlurry', e.target.checked)}
              />
              <span className="option-label">
                <span className="option-icon">⚠️</span>
                Hide blurry photos
              </span>
              {stats.blurryCount > 0 && (
                <span className="option-count">({stats.blurryCount})</span>
              )}
            </label>

            {/* Only Photos with Faces */}
            <label className="filter-option">
              <input
                type="checkbox"
                checked={filters.onlyWithFaces || false}
                onChange={(e) => handleFilterChange('onlyWithFaces', e.target.checked)}
              />
              <span className="option-label">
                <span className="option-icon">👥</span>
                Only photos with faces
              </span>
              {stats.withFacesCount > 0 && (
                <span className="option-count">({stats.withFacesCount})</span>
              )}
            </label>

            {/* Quality Threshold Slider */}
            <div className="filter-slider">
              <label className="slider-label">
                <span className="option-icon">⭐</span>
                Minimum quality: {filters.minQuality || 0}
              </label>
              <input
                type="range"
                min="0"
                max="100"
                step="5"
                value={filters.minQuality || 0}
                onChange={(e) => handleFilterChange('minQuality', parseInt(e.target.value))}
                className="quality-slider"
              />
              <div className="slider-markers">
                <span className="marker-low">Poor (0)</span>
                <span className="marker-medium">Medium (50)</span>
                <span className="marker-high">Excellent (100)</span>
              </div>
            </div>
          </div>

          {/* Uniqueness Filters Section */}
          <div className="filter-section">
            <h4 className="section-title">Uniqueness</h4>
            
            {/* Hide Duplicates */}
            <label className="filter-option">
              <input
                type="checkbox"
                checked={filters.hideDuplicates || false}
                onChange={(e) => handleFilterChange('hideDuplicates', e.target.checked)}
              />
              <span className="option-label">
                <span className="option-icon">📋</span>
                Hide duplicates (show best only)
              </span>
              {stats.duplicateCount > 0 && (
                <span className="option-count">({stats.duplicateCount})</span>
              )}
            </label>
          </div>

          {/* Category Filters Section */}
          <div className="filter-section">
            <h4 className="section-title">Categories</h4>
            
            <div className="category-filters">
              {[
                { key: 'YES', label: 'Yes', color: '#22c55e', emoji: '✓' },
                { key: 'NO', label: 'No', color: '#ef4444', emoji: '✗' },
                { key: 'MAYBE', label: 'Maybe', color: '#f59e0b', emoji: '?' },
                { key: 'BRIDE', label: 'Bride', color: '#ec4899', emoji: '👰' },
                { key: 'GROOM', label: 'Groom', color: '#3b82f6', emoji: '🤵' },
                { key: 'COMMON', label: 'Common', color: '#8b5cf6', emoji: '💑' },
                { key: 'UNCATEGORIZED', label: 'Uncategorized', color: '#9ca3af', emoji: '○' }
              ].map(cat => (
                <label key={cat.key} className="category-filter-option">
                  <input
                    type="checkbox"
                    checked={(filters.categories || []).includes(cat.key)}
                    onChange={(e) => {
                      const categories = filters.categories || [];
                      const newCategories = e.target.checked
                        ? [...categories, cat.key]
                        : categories.filter(c => c !== cat.key);
                      handleFilterChange('categories', newCategories);
                    }}
                  />
                  <span 
                    className="category-chip"
                    style={{ borderColor: cat.color }}
                  >
                    <span className="category-emoji">{cat.emoji}</span>
                    {cat.label}
                  </span>
                  {stats.categoryCounts?.[cat.key] > 0 && (
                    <span className="category-count">
                      {stats.categoryCounts[cat.key]}
                    </span>
                  )}
                </label>
              ))}
            </div>
          </div>

          {/* Filter Actions */}
          <div className="filter-actions">
            <button 
              className="btn-reset-filters"
              onClick={handleResetFilters}
              disabled={activeFilterCount === 0}
            >
              Reset All Filters
            </button>
            {stats.totalCount > 0 && stats.filteredCount !== undefined && (
              <div className="filter-stats">
                Showing {stats.filteredCount} of {stats.totalCount} photos
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default FilterPanel;
