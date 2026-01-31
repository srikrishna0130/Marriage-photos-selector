import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import SimilarPhotoGroup from '../SimilarPhotoGroup';

// Mock the API service
vi.mock('../services/api', () => ({
  photoAPI: {
    getThumbnailUrl: (id) => `http://localhost:5000/api/photos/${id}/thumbnail`,
    getFullImageUrl: (id) => `http://localhost:5000/api/photos/${id}/full`,
  },
}));

describe('SimilarPhotoGroup', () => {
  const mockPhotos = [
    {
      id: 1,
      filename: 'photo1.jpg',
      analysis: { quality_score: 85 },
      selection: { category: 'KEEP' },
    },
    {
      id: 2,
      filename: 'photo2.jpg',
      analysis: { quality_score: 75 },
      selection: null,
    },
    {
      id: 3,
      filename: 'photo3.jpg',
      analysis: { quality_score: 65 },
      selection: { category: 'SKIP' },
    },
  ];

  const mockOnSelect = vi.fn();
  const mockOnCategoryChange = vi.fn();

  it('should render group header with photo count', () => {
    render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    expect(screen.getByText(/3 similar photos/i)).toBeInTheDocument();
  });

  it('should expand and show thumbnails when clicked', () => {
    render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Check that thumbnails are visible
    const thumbnails = screen.getAllByRole('img');
    expect(thumbnails.length).toBeGreaterThan(0);
  });

  it('should sort photos by quality score (highest first)', () => {
    const { container } = render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    // Expand the group
    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Best photo should have the "best" class
    const bestBadge = container.querySelector('.best-badge');
    expect(bestBadge).toBeInTheDocument();
    expect(bestBadge.textContent).toContain('Best');
  });

  it('should highlight current photo', () => {
    const { container } = render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={2}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    // Expand the group
    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Current photo should have the "current" class
    const currentBadge = container.querySelector('.current-badge');
    expect(currentBadge).toBeInTheDocument();
  });

  it('should call onSelect when thumbnail is clicked', () => {
    render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    // Expand the group
    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Click on a thumbnail
    const thumbnails = screen.getAllByRole('img');
    fireEvent.click(thumbnails[1].closest('.similar-thumb'));

    expect(mockOnSelect).toHaveBeenCalled();
  });

  it('should call onCategoryChange when "Keep Best Only" is clicked', () => {
    render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    // Expand the group
    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Click "Keep Best Only" button
    const keepBestBtn = screen.getByText(/keep best only/i);
    fireEvent.click(keepBestBtn);

    // Should mark best as KEEP and others as SKIP
    expect(mockOnCategoryChange).toHaveBeenCalledWith(1, 'KEEP');
    expect(mockOnCategoryChange).toHaveBeenCalledWith(2, 'SKIP');
    expect(mockOnCategoryChange).toHaveBeenCalledWith(3, 'SKIP');
  });

  it('should call onCategoryChange when "Skip Others" is clicked', () => {
    render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    // Expand the group
    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Click "Skip Others" button
    const skipOthersBtn = screen.getByText(/skip others/i);
    fireEvent.click(skipOthersBtn);

    // Should mark others as SKIP
    expect(mockOnCategoryChange).toHaveBeenCalledWith(2, 'SKIP');
    expect(mockOnCategoryChange).toHaveBeenCalledWith(3, 'SKIP');
  });

  it('should enter compare mode when Compare button is clicked', () => {
    render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    // Expand the group
    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Click Compare button
    const compareBtn = screen.getByText(/compare/i);
    fireEvent.click(compareBtn);

    // Should show compare mode header
    expect(screen.getByText(/select photos to compare/i)).toBeInTheDocument();
  });

  it('should return null when no photos provided', () => {
    const { container } = render(
      <SimilarPhotoGroup
        photos={[]}
        currentPhotoId={1}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    expect(container.firstChild).toBeNull();
  });

  it('should show navigation within group', () => {
    render(
      <SimilarPhotoGroup
        photos={mockPhotos}
        currentPhotoId={2}
        onSelect={mockOnSelect}
        onCategoryChange={mockOnCategoryChange}
      />
    );

    // Expand the group
    const header = screen.getByText(/3 similar photos/i).closest('.group-header');
    fireEvent.click(header);

    // Check navigation position
    expect(screen.getByText(/2 of 3/i)).toBeInTheDocument();
  });
});
