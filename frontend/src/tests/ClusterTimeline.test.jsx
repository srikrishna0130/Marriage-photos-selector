import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ClusterTimeline from '../ClusterTimeline';

describe('ClusterTimeline', () => {
  const mockClusters = [
    {
      id: 'cluster-1',
      display_name: 'Morning',
      photo_count: 100,
      start_time: '2024-01-15T08:00:00',
      end_time: '2024-01-15T10:00:00',
      importance_score: 0.8,
    },
    {
      id: 'cluster-2',
      display_name: 'Afternoon',
      photo_count: 150,
      start_time: '2024-01-15T14:00:00',
      end_time: '2024-01-15T16:00:00',
      importance_score: 0.5,
    },
    {
      id: 'cluster-3',
      display_name: 'Evening',
      photo_count: 50,
      start_time: '2024-01-15T18:00:00',
      end_time: '2024-01-15T20:00:00',
      importance_score: 0.3,
    },
  ];

  it('renders timeline segments', () => {
    const { container } = render(
      <ClusterTimeline
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
      />
    );

    const segments = container.querySelectorAll('.timeline-segment');
    expect(segments).toHaveLength(3);
  });

  it('highlights active cluster', () => {
    const { container } = render(
      <ClusterTimeline
        clusters={mockClusters}
        currentClusterId="cluster-2"
        onClusterSelect={vi.fn()}
      />
    );

    const activeSegment = container.querySelector('.timeline-segment.active');
    expect(activeSegment).toBeInTheDocument();
  });

  it('calls onClusterSelect when segment is clicked', () => {
    const handleSelect = vi.fn();
    const { container } = render(
      <ClusterTimeline
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={handleSelect}
      />
    );

    const firstSegment = container.querySelector('.timeline-segment');
    fireEvent.click(firstSegment);

    expect(handleSelect).toHaveBeenCalledWith('cluster-1');
  });

  it('sizes segments proportionally to photo count', () => {
    const { container } = render(
      <ClusterTimeline
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
      />
    );

    const segments = container.querySelectorAll('.timeline-segment');
    
    // Total photos: 100 + 150 + 50 = 300
    // cluster-1: 100/300 = 33.33%
    // cluster-2: 150/300 = 50%
    // cluster-3: 50/300 = 16.67%
    
    expect(segments[0].style.width).toBe('33.33333333333333%');
    expect(segments[1].style.width).toBe('50%');
    expect(segments[2].style.width).toBe('16.666666666666664%');
  });

  it('returns null when no clusters provided', () => {
    const { container } = render(
      <ClusterTimeline
        clusters={[]}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
      />
    );

    expect(container.firstChild).toBeNull();
  });

  it('displays legend', () => {
    render(
      <ClusterTimeline
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
      />
    );

    expect(screen.getByText('High importance')).toBeInTheDocument();
    expect(screen.getByText('Medium')).toBeInTheDocument();
    expect(screen.getByText('Low')).toBeInTheDocument();
  });
});
