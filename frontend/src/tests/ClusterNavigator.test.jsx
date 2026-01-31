import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ClusterNavigator from '../ClusterNavigator';

describe('ClusterNavigator', () => {
  const mockClusters = [
    {
      id: 'cluster-1',
      display_name: 'Morning',
      auto_name: 'Cluster 08:00-10:00',
      photo_count: 100,
      start_time: '2024-01-15T08:00:00',
      end_time: '2024-01-15T10:00:00',
      importance_score: 0.8,
    },
    {
      id: 'cluster-2',
      display_name: 'Afternoon',
      auto_name: 'Cluster 14:00-16:00',
      photo_count: 150,
      start_time: '2024-01-15T14:00:00',
      end_time: '2024-01-15T16:00:00',
      importance_score: 0.5,
    },
  ];

  it('renders cluster navigator', () => {
    render(
      <ClusterNavigator
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={true}
      />
    );

    expect(screen.getByText('Clusters')).toBeInTheDocument();
    expect(screen.getByText('(2)')).toBeInTheDocument();
  });

  it('displays all clusters', () => {
    render(
      <ClusterNavigator
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={true}
      />
    );

    expect(screen.getByText('Morning')).toBeInTheDocument();
    expect(screen.getByText('Afternoon')).toBeInTheDocument();
  });

  it('shows current cluster indicator', () => {
    render(
      <ClusterNavigator
        clusters={mockClusters}
        currentClusterId="cluster-2"
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={true}
      />
    );

    expect(screen.getByText('2 of 2')).toBeInTheDocument();
  });

  it('can be collapsed', () => {
    const { container } = render(
      <ClusterNavigator
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={true}
      />
    );

    const toggleButton = screen.getByTitle('Collapse');
    fireEvent.click(toggleButton);

    const navigator = container.querySelector('.cluster-navigator');
    expect(navigator).toHaveClass('collapsed');
  });

  it('shows empty state when no clusters', () => {
    render(
      <ClusterNavigator
        clusters={[]}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={true}
      />
    );

    expect(screen.getByText('No clusters found')).toBeInTheDocument();
  });

  it('is hidden when isVisible is false', () => {
    const { container } = render(
      <ClusterNavigator
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={false}
      />
    );

    expect(container.firstChild).toBeNull();
  });

  it('shows keyboard shortcuts hint', () => {
    render(
      <ClusterNavigator
        clusters={mockClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={true}
      />
    );

    expect(screen.getByText(/Use ↑↓ or PgUp\/PgDn/)).toBeInTheDocument();
  });

  it('sorts clusters by start time', () => {
    const unsortedClusters = [
      {
        id: 'cluster-2',
        display_name: 'Afternoon',
        start_time: '2024-01-15T14:00:00',
        photo_count: 150,
        importance_score: 0.5,
      },
      {
        id: 'cluster-1',
        display_name: 'Morning',
        start_time: '2024-01-15T08:00:00',
        photo_count: 100,
        importance_score: 0.8,
      },
    ];

    const { container } = render(
      <ClusterNavigator
        clusters={unsortedClusters}
        currentClusterId={null}
        onClusterSelect={vi.fn()}
        onClusterRename={vi.fn()}
        isVisible={true}
      />
    );

    const clusterCards = container.querySelectorAll('.cluster-card');
    expect(clusterCards[0]).toHaveTextContent('Morning');
    expect(clusterCards[1]).toHaveTextContent('Afternoon');
  });
});
