import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import FilterPanel from '../FilterPanel';

describe('FilterPanel', () => {
  const mockFilters = {
    hideBlurry: false,
    onlyWithFaces: false,
    minQuality: 0,
    hideDuplicates: false,
    categories: [],
  };

  const mockStats = {
    blurryCount: 45,
    withFacesCount: 320,
    duplicateCount: 78,
    totalCount: 500,
    filteredCount: 500,
    categoryCounts: {
      KEEP: 120,
      MAYBE: 80,
      SKIP: 150,
      FLAG: 10,
      UNCATEGORIZED: 140,
    },
  };

  const mockOnFiltersChange = vi.fn();

  beforeEach(() => {
    mockOnFiltersChange.mockClear();
  });

  it('should render filter toggle button', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    expect(screen.getByText('Filters')).toBeInTheDocument();
  });

  it('should expand when toggle button is clicked', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    expect(screen.getByText('Quality Filters')).toBeInTheDocument();
  });

  it('should show active filter count badge', () => {
    const activeFilters = {
      hideBlurry: true,
      onlyWithFaces: true,
      minQuality: 50,
      hideDuplicates: false,
      categories: [],
    };

    const { container } = render(
      <FilterPanel
        filters={activeFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    const badge = container.querySelector('.filter-count-badge');
    expect(badge).toBeInTheDocument();
    expect(badge.textContent).toBe('3');
  });

  it('should call onFiltersChange when hideBlurry is toggled', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    // Toggle hideBlurry
    const checkbox = screen.getByLabelText(/hide blurry photos/i);
    fireEvent.click(checkbox);

    expect(mockOnFiltersChange).toHaveBeenCalledWith({
      ...mockFilters,
      hideBlurry: true,
    });
  });

  it('should call onFiltersChange when onlyWithFaces is toggled', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    // Toggle onlyWithFaces
    const checkbox = screen.getByLabelText(/only photos with faces/i);
    fireEvent.click(checkbox);

    expect(mockOnFiltersChange).toHaveBeenCalledWith({
      ...mockFilters,
      onlyWithFaces: true,
    });
  });

  it('should call onFiltersChange when quality slider is moved', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    // Move quality slider
    const slider = screen.getByRole('slider');
    fireEvent.change(slider, { target: { value: '75' } });

    expect(mockOnFiltersChange).toHaveBeenCalledWith({
      ...mockFilters,
      minQuality: 75,
    });
  });

  it('should call onFiltersChange when hideDuplicates is toggled', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    // Toggle hideDuplicates
    const checkbox = screen.getByLabelText(/hide duplicates/i);
    fireEvent.click(checkbox);

    expect(mockOnFiltersChange).toHaveBeenCalledWith({
      ...mockFilters,
      hideDuplicates: true,
    });
  });

  it('should call onFiltersChange when category filter is toggled', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    // Toggle KEEP category
    const categoryCheckboxes = screen.getAllByRole('checkbox');
    const keepCheckbox = categoryCheckboxes.find(cb => 
      cb.nextElementSibling?.textContent?.includes('Keep')
    );
    
    if (keepCheckbox) {
      fireEvent.click(keepCheckbox);

      expect(mockOnFiltersChange).toHaveBeenCalledWith({
        ...mockFilters,
        categories: ['KEEP'],
      });
    }
  });

  it('should reset all filters when reset button is clicked', () => {
    const activeFilters = {
      hideBlurry: true,
      onlyWithFaces: true,
      minQuality: 50,
      hideDuplicates: true,
      categories: ['KEEP'],
    };

    render(
      <FilterPanel
        filters={activeFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    // Click reset button
    const resetBtn = screen.getByText(/reset all filters/i);
    fireEvent.click(resetBtn);

    expect(mockOnFiltersChange).toHaveBeenCalledWith({
      hideBlurry: false,
      onlyWithFaces: false,
      minQuality: 0,
      hideDuplicates: false,
      categories: [],
    });
  });

  it('should display filter stats', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    expect(screen.getByText(/showing 500 of 500 photos/i)).toBeInTheDocument();
  });

  it('should show category counts in filter options', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    expect(screen.getByText('120')).toBeInTheDocument(); // KEEP count
    expect(screen.getByText('80')).toBeInTheDocument(); // MAYBE count
  });

  it('should disable reset button when no filters are active', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    const resetBtn = screen.getByText(/reset all filters/i);
    expect(resetBtn).toBeDisabled();
  });

  it('should display quality threshold slider markers', () => {
    render(
      <FilterPanel
        filters={mockFilters}
        onFiltersChange={mockOnFiltersChange}
        stats={mockStats}
      />
    );

    // Expand panel
    const toggleBtn = screen.getByText('Filters').closest('button');
    fireEvent.click(toggleBtn);

    expect(screen.getByText(/poor \(0\)/i)).toBeInTheDocument();
    expect(screen.getByText(/medium \(50\)/i)).toBeInTheDocument();
    expect(screen.getByText(/excellent \(100\)/i)).toBeInTheDocument();
  });
});
