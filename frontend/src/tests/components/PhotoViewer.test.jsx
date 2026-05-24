import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import PhotoViewer from '../../components/PhotoViewer';
import { photoAPI } from '../../services/api';

vi.mock('../../services/api', () => ({
  photoAPI: {
    getFullImageUrl: vi.fn((id) => `http://test.com/full/${id}`),
  },
}));

// Mock the SessionContext
vi.mock('../../context/SessionContext', () => ({
  useSession: vi.fn(() => ({
    currentSession: { id: 'test-session' },
    savePosition: vi.fn(),
  })),
}));

// Mock the hooks
vi.mock('../../hooks/useKeyboardNav', () => ({
  useKeyboardNav: vi.fn(),
}));

describe('PhotoViewer', () => {
  const mockPhoto = {
    id: '1',
    filename: 'IMG_001.JPG',
    timestamp: '2026-01-15T10:30:00Z',
    folder: 'ceremony',
    selection: { category: 'YES', side: 'BRIDE' },
  };

  it('renders photo with correct image URL', () => {
    render(
      <PhotoViewer
        photo={mockPhoto}
        photoIndex={0}
        totalPhotos={10}
        onCategoryChange={vi.fn()}
        onNavigate={vi.fn()}
      />
    );
    
    const image = screen.getByRole('img');
    expect(image).toHaveAttribute('src', 'http://test.com/full/1');
  });

  it('displays photo metadata', () => {
    render(
      <PhotoViewer
        photo={mockPhoto}
        photoIndex={5}
        totalPhotos={10}
        onCategoryChange={vi.fn()}
        onNavigate={vi.fn()}
      />
    );
    
    expect(screen.getByText('IMG_001.JPG')).toBeInTheDocument();
    expect(screen.getByText(/ceremony/)).toBeInTheDocument();
    expect(screen.getByText(/6 \/ 10/)).toBeInTheDocument();
  });

  it('calls onNavigate when navigation arrows clicked', () => {
    const onNavigate = vi.fn();
    
    render(
      <PhotoViewer
        photo={mockPhoto}
        photoIndex={5}
        totalPhotos={10}
        onCategoryChange={vi.fn()}
        onNavigate={onNavigate}
      />
    );
    
    const prevButton = screen.getByTitle(/Previous photo/);
    const nextButton = screen.getByTitle(/Next photo/);
    
    fireEvent.click(prevButton);
    expect(onNavigate).toHaveBeenCalledWith('prev');
    
    fireEvent.click(nextButton);
    expect(onNavigate).toHaveBeenCalledWith('next');
  });

  it('disables prev button on first photo', () => {
    render(
      <PhotoViewer
        photo={mockPhoto}
        photoIndex={0}
        totalPhotos={10}
        onCategoryChange={vi.fn()}
        onNavigate={vi.fn()}
      />
    );
    
    const prevButton = screen.getByTitle(/Previous photo/);
    expect(prevButton).toBeDisabled();
  });

  it('disables next button on last photo', () => {
    render(
      <PhotoViewer
        photo={mockPhoto}
        photoIndex={9}
        totalPhotos={10}
        onCategoryChange={vi.fn()}
        onNavigate={vi.fn()}
      />
    );
    
    const nextButton = screen.getByTitle(/Next photo/);
    expect(nextButton).toBeDisabled();
  });

  it('calls onCategoryChange when a side is selected', () => {
    const onCategoryChange = vi.fn();
    const photoWithoutTags = { ...mockPhoto, selection: {} };

    render(
      <PhotoViewer
        photo={photoWithoutTags}
        photoIndex={0}
        totalPhotos={10}
        onCategoryChange={onCategoryChange}
        onNavigate={vi.fn()}
      />
    );

    const brideButton = screen.getByText('Bride').closest('button');
    fireEvent.click(brideButton);

    expect(onCategoryChange).toHaveBeenCalledWith('1', { side: 'BRIDE' });
  });

  it('calls onCategoryChange when a decision is selected (with side already set)', () => {
    const onCategoryChange = vi.fn();

    render(
      <PhotoViewer
        photo={mockPhoto}
        photoIndex={0}
        totalPhotos={10}
        onCategoryChange={onCategoryChange}
        onNavigate={vi.fn()}
      />
    );

    // mockPhoto already has side=BRIDE, category=YES. Clicking Maybe sets MAYBE.
    const maybeButton = screen.getByText('Maybe').closest('button');
    fireEvent.click(maybeButton);

    expect(onCategoryChange).toHaveBeenCalledWith('1', { category: 'MAYBE' });
  });

  it('shows no photo message when photo is null', () => {
    render(
      <PhotoViewer
        photo={null}
        photoIndex={0}
        totalPhotos={0}
        onCategoryChange={vi.fn()}
        onNavigate={vi.fn()}
      />
    );
    
    expect(screen.getByText('No photo selected')).toBeInTheDocument();
  });

  it('displays keyboard hints', () => {
    render(
      <PhotoViewer
        photo={mockPhoto}
        photoIndex={0}
        totalPhotos={10}
        onCategoryChange={vi.fn()}
        onNavigate={vi.fn()}
      />
    );
    
    expect(screen.getByText(/← → Navigate/)).toBeInTheDocument();
    expect(screen.getByText(/B\/G\/C Side/)).toBeInTheDocument();
    expect(screen.getByText(/Y\/N\/M Decision/)).toBeInTheDocument();
    expect(screen.getByText(/X Clear/)).toBeInTheDocument();
    expect(screen.getByText(/R Rotate/)).toBeInTheDocument();
    expect(screen.getByText(/Esc Close/)).toBeInTheDocument();
  });
});
