import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ClusterCard from '../ClusterCard';

describe('ClusterCard', () => {
  const mockCluster = {
    id: 'cluster-1',
    display_name: 'Morning Ceremony',
    auto_name: 'Cluster 08:00-10:00',
    photo_count: 150,
    sampled_count: 45,
    start_time: '2024-01-15T08:00:00',
    end_time: '2024-01-15T10:00:00',
    duration_minutes: 120,
    importance_score: 0.85,
  };

  it('renders cluster information', () => {
    render(
      <ClusterCard
        cluster={mockCluster}
        isActive={false}
        onClick={vi.fn()}
        onRename={vi.fn()}
      />
    );

    expect(screen.getByText('Morning Ceremony')).toBeInTheDocument();
    expect(screen.getByText('150')).toBeInTheDocument();
    expect(screen.getByText('photos')).toBeInTheDocument();
  });

  it('calls onClick when clicked', () => {
    const handleClick = vi.fn();
    render(
      <ClusterCard
        cluster={mockCluster}
        isActive={false}
        onClick={handleClick}
        onRename={vi.fn()}
      />
    );

    const card = screen.getByRole('button', { name: /morning ceremony/i });
    fireEvent.click(card);

    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('shows active state', () => {
    const { container } = render(
      <ClusterCard
        cluster={mockCluster}
        isActive={true}
        onClick={vi.fn()}
        onRename={vi.fn()}
      />
    );

    const card = container.querySelector('.cluster-card');
    expect(card).toHaveClass('active');
  });

  it('allows editing cluster name on double-click', () => {
    render(
      <ClusterCard
        cluster={mockCluster}
        isActive={false}
        onClick={vi.fn()}
        onRename={vi.fn()}
      />
    );

    const nameElement = screen.getByText('Morning Ceremony');
    fireEvent.doubleClick(nameElement);

    expect(screen.getByRole('textbox')).toBeInTheDocument();
  });

  it('displays importance indicator', () => {
    const { container } = render(
      <ClusterCard
        cluster={mockCluster}
        isActive={false}
        onClick={vi.fn()}
        onRename={vi.fn()}
      />
    );

    const card = container.querySelector('.cluster-card');
    expect(card).toHaveClass('importance-high');
  });

  it('shows sampled count when available', () => {
    render(
      <ClusterCard
        cluster={mockCluster}
        isActive={false}
        onClick={vi.fn()}
        onRename={vi.fn()}
      />
    );

    expect(screen.getByText('45')).toBeInTheDocument();
    expect(screen.getByText('sampled')).toBeInTheDocument();
  });
});
