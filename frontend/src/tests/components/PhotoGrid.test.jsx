import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import PhotoGrid from '../../components/PhotoGrid';
import { photoAPI } from '../../services/api';

vi.mock('../../services/api', () => ({
  photoAPI: {
    getThumbnailUrl: vi.fn((id) => `http://test.com/thumbnail/${id}`),
  },
}));

describe('PhotoGrid', () => {
  const mockPhotos = [
    {
      id: '1',
      filename: 'IMG_001.JPG',
      selection: { category: 'KEEP' },
    },
    {
      id: '2',
      filename: 'IMG_002.JPG',
      selection: { category: 'MAYBE' },
    },
    {
      id: '3',
      filename: 'IMG_003.JPG',
      selection: null,
    },
  ];

  it('renders photo grid with photos', () => {
    render(<PhotoGrid photos={mockPhotos} currentIndex={0} onPhotoClick={vi.fn()} />);
    
    expect(screen.getByText('IMG_001.JPG')).toBeInTheDocument();
    expect(screen.getByText('IMG_002.JPG')).toBeInTheDocument();
    expect(screen.getByText('IMG_003.JPG')).toBeInTheDocument();
  });

  it('displays photo count', () => {
    render(<PhotoGrid photos={mockPhotos} currentIndex={0} onPhotoClick={vi.fn()} />);
    
    expect(screen.getByText('Photos (3)')).toBeInTheDocument();
  });

  it('highlights active photo', () => {
    render(<PhotoGrid photos={mockPhotos} currentIndex={1} onPhotoClick={vi.fn()} />);
    
    const photoItems = screen.getAllByRole('img');
    const activeItem = photoItems[1].closest('.photo-grid-item');
    
    expect(activeItem).toHaveClass('active');
  });

  it('calls onPhotoClick when photo is clicked', () => {
    const onPhotoClick = vi.fn();
    render(<PhotoGrid photos={mockPhotos} currentIndex={0} onPhotoClick={onPhotoClick} />);
    
    const firstPhoto = screen.getByText('IMG_001.JPG').closest('.photo-grid-item');
    fireEvent.click(firstPhoto);
    
    expect(onPhotoClick).toHaveBeenCalledWith(0);
  });

  it('shows category badges', () => {
    render(<PhotoGrid photos={mockPhotos} currentIndex={0} onPhotoClick={vi.fn()} />);
    
    const badges = screen.getAllByTitle(/Keep|Maybe/);
    expect(badges.length).toBeGreaterThan(0);
  });

  it('shows empty state when no photos', () => {
    render(<PhotoGrid photos={[]} currentIndex={0} onPhotoClick={vi.fn()} />);
    
    expect(screen.getByText('No photos to display')).toBeInTheDocument();
  });

  it('uses correct thumbnail URLs', () => {
    render(<PhotoGrid photos={mockPhotos} currentIndex={0} onPhotoClick={vi.fn()} />);
    
    const images = screen.getAllByRole('img');
    expect(images[0]).toHaveAttribute('src', 'http://test.com/thumbnail/1');
    expect(images[1]).toHaveAttribute('src', 'http://test.com/thumbnail/2');
    expect(images[2]).toHaveAttribute('src', 'http://test.com/thumbnail/3');
  });
});
