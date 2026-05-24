import React, { useCallback, useEffect, useMemo, useRef } from 'react';
import { photoAPI } from '../services/api';

const BADGES = {
  YES:    { label: 'Yes',    color: '#22c55e', emoji: '✓' },
  NO:     { label: 'No',     color: '#ef4444', emoji: '✗' },
  MAYBE:  { label: 'Maybe',  color: '#f59e0b', emoji: '?' },
  BRIDE:  { label: 'Bride',  color: '#ec4899', emoji: '👰' },
  GROOM:  { label: 'Groom',  color: '#3b82f6', emoji: '🤵' },
  COMMON: { label: 'Common', color: '#8b5cf6', emoji: '💑' },
};

/**
 * PhotoGridItem — a single thumbnail card.
 *
 * Memoised on its primitive props so that re-rendering the list (e.g.
 * when one photo's category changes, or when navigation moves the active
 * index) does NOT re-render every other thumbnail. With 700–3,500 photo
 * lists this is the difference between an instant tag and a 100ms stutter.
 */
const PhotoGridItemImpl = React.forwardRef(function PhotoGridItem(
  { photoId, filename, category, side, isActive, onClick },
  ref,
) {
  const decisionBadge = BADGES[category];
  const sideBadge = BADGES[side];
  return (
    <div
      ref={ref}
      className={`photo-grid-item ${isActive ? 'active' : ''}`}
      onClick={onClick}
      title={filename}
    >
      <div className="photo-thumbnail-wrapper">
        <img
          src={photoAPI.getThumbnailUrl(photoId)}
          alt={filename}
          className="photo-thumbnail"
          loading="lazy"
        />
        {sideBadge && (
          <div
            className="category-badge category-badge-side"
            style={{ backgroundColor: sideBadge.color }}
            title={sideBadge.label}
          >
            {sideBadge.emoji}
          </div>
        )}
        {decisionBadge && (
          <div
            className="category-badge category-badge-decision"
            style={{ backgroundColor: decisionBadge.color }}
            title={decisionBadge.label}
          >
            {decisionBadge.emoji}
          </div>
        )}
        {isActive && (
          <div className="active-indicator">
            <span>▶</span>
          </div>
        )}
      </div>
      <div className="photo-filename">{filename}</div>
    </div>
  );
});

const PhotoGridItem = React.memo(PhotoGridItemImpl);

const PhotoGrid = ({ photos, currentIndex, onPhotoClick }) => {
  const activeRef = useRef(null);

  // Stable click handler factory so each child gets a referentially-stable
  // callback (otherwise React.memo would invalidate every render).
  const clickHandlersRef = useRef(new Map());
  const getClickHandler = useCallback((index) => {
    const cache = clickHandlersRef.current;
    let handler = cache.get(index);
    if (!handler) {
      handler = () => onPhotoClickRef.current(index);
      cache.set(index, handler);
    }
    return handler;
  }, []);
  const onPhotoClickRef = useRef(onPhotoClick);
  useEffect(() => { onPhotoClickRef.current = onPhotoClick; }, [onPhotoClick]);

  // Drop the cache when the list length changes so old indexes don't leak.
  useEffect(() => {
    clickHandlersRef.current = new Map();
  }, [photos?.length]);

  // Keep the active thumbnail in view as the user navigates. Run after
  // paint so the DOM reflects the new ``active`` class before scrolling.
  // (JSDOM doesn't implement scrollIntoView, hence the type check.)
  useEffect(() => {
    const node = activeRef.current;
    if (!node || typeof node.scrollIntoView !== 'function') return;
    node.scrollIntoView({
      block: 'nearest',
      inline: 'nearest',
      behavior: 'smooth',
    });
  }, [currentIndex]);

  const empty = !photos || photos.length === 0;
  const items = useMemo(() => photos || [], [photos]);

  if (empty) {
    return (
      <div className="photo-grid-empty">
        <p>No photos to display</p>
      </div>
    );
  }

  return (
    <div className="photo-grid">
      <div className="photo-grid-header">
        <h3>Photos ({items.length})</h3>
      </div>
      <div className="photo-grid-container">
        {items.map((photo, index) => {
          const isActive = index === currentIndex;
          return (
            <PhotoGridItem
              key={photo.id}
              ref={isActive ? activeRef : null}
              photoId={photo.id}
              filename={photo.filename}
              category={photo.selection?.category ?? null}
              side={photo.selection?.side ?? null}
              isActive={isActive}
              onClick={getClickHandler(index)}
            />
          );
        })}
      </div>
    </div>
  );
};

export default PhotoGrid;
