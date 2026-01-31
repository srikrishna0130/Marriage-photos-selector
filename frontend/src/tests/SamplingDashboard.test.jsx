import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import SamplingDashboard from '../SamplingDashboard';
import { sessionAPI } from '../../services/api';

// Mock the API
vi.mock('../../services/api', () => ({
  sessionAPI: {
    sampleSession: vi.fn(),
  },
}));

describe('SamplingDashboard', () => {
  const mockSessionId = 'test-session-123';
  const mockTotalPhotos = 1000;
  const mockOnSamplingComplete = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders with default configuration', () => {
    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    expect(screen.getByText('Smart Sampling')).toBeInTheDocument();
    expect(screen.getByLabelText(/Target Count/i)).toHaveValue(500);
    expect(screen.getByLabelText(/Minimum per Cluster/i)).toHaveValue(5);
    expect(screen.getByText(/50\.0% reduction/)).toBeInTheDocument();
  });

  it('updates target count and shows correct reduction percentage', () => {
    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const targetInput = screen.getByLabelText(/Target Count/i);
    fireEvent.change(targetInput, { target: { value: '750' } });

    expect(targetInput).toHaveValue(750);
    expect(screen.getByText(/25\.0% reduction/)).toBeInTheDocument();
  });

  it('validates target count constraints', () => {
    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const targetInput = screen.getByLabelText(/Target Count/i);
    
    // Try to set below minimum
    fireEvent.change(targetInput, { target: { value: '5' } });
    expect(targetInput).toHaveValue(500); // Should not change
    
    // Try to set above maximum
    fireEvent.change(targetInput, { target: { value: '2000' } });
    expect(targetInput).toHaveValue(500); // Should not change
  });

  it('runs sampling successfully', async () => {
    const mockResponse = {
      status: 'ready',
      statistics: {
        total_photos: 1000,
        sampled_count: 500,
        reduction_percent: 50.0,
        cluster_count: 10,
        avg_per_cluster: 50,
        min_allocation: 20,
        max_allocation: 80,
      },
      allocation_details: {
        'cluster-1': {
          cluster_id: 'cluster-1',
          cluster_size: 100,
          allocated: 50,
          selected: 50,
          importance_score: 0.5,
        },
      },
    };

    sessionAPI.sampleSession.mockResolvedValue(mockResponse);

    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const runButton = screen.getByRole('button', { name: /Run Smart Sampling/i });
    fireEvent.click(runButton);

    // Button should show loading state
    await waitFor(() => {
      expect(screen.getByText(/Running Sampling.../i)).toBeInTheDocument();
    });

    // Wait for results to appear
    await waitFor(() => {
      expect(screen.getByText('Sampling Results')).toBeInTheDocument();
    });

    expect(sessionAPI.sampleSession).toHaveBeenCalledWith(
      mockSessionId,
      500,
      5
    );
    expect(mockOnSamplingComplete).toHaveBeenCalledWith(mockResponse.statistics);
    expect(screen.getByText('500')).toBeInTheDocument(); // Sampled count
    expect(screen.getByText('50.0%')).toBeInTheDocument(); // Reduction
  });

  it('displays error message on sampling failure', async () => {
    const errorMessage = 'No clusters found. Run clustering first.';
    sessionAPI.sampleSession.mockRejectedValue(new Error(errorMessage));

    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const runButton = screen.getByRole('button', { name: /Run Smart Sampling/i });
    fireEvent.click(runButton);

    await waitFor(() => {
      expect(screen.getByText(/Error:/i)).toBeInTheDocument();
      expect(screen.getByText(errorMessage)).toBeInTheDocument();
    });

    expect(mockOnSamplingComplete).not.toHaveBeenCalled();
  });

  it('disables run button when no photos available', () => {
    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={0}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const runButton = screen.getByRole('button', { name: /Run Smart Sampling/i });
    expect(runButton).toBeDisabled();
    expect(screen.getByText(/No photos available/i)).toBeInTheDocument();
  });

  it('disables controls during sampling', async () => {
    sessionAPI.sampleSession.mockImplementation(() => 
      new Promise(resolve => setTimeout(resolve, 100))
    );

    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const runButton = screen.getByRole('button', { name: /Run Smart Sampling/i });
    const targetInput = screen.getByLabelText(/Target Count/i);
    const minInput = screen.getByLabelText(/Minimum per Cluster/i);

    fireEvent.click(runButton);

    await waitFor(() => {
      expect(runButton).toBeDisabled();
      expect(targetInput).toBeDisabled();
      expect(minInput).toBeDisabled();
    });
  });

  it('updates min per cluster value', () => {
    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const minInput = screen.getByLabelText(/Minimum per Cluster/i);
    fireEvent.change(minInput, { target: { value: '10' } });

    expect(minInput).toHaveValue(10);
  });

  it('validates min per cluster constraints', () => {
    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const minInput = screen.getByLabelText(/Minimum per Cluster/i);
    
    // Try to set below minimum
    fireEvent.change(minInput, { target: { value: '0' } });
    expect(minInput).toHaveValue(5); // Should not change
    
    // Try to set above maximum
    fireEvent.change(minInput, { target: { value: '100' } });
    expect(minInput).toHaveValue(5); // Should not change
  });

  it('displays allocation details in results', async () => {
    const mockResponse = {
      status: 'ready',
      statistics: {
        total_photos: 1000,
        sampled_count: 500,
        reduction_percent: 50.0,
        cluster_count: 2,
        avg_per_cluster: 250,
        min_allocation: 200,
        max_allocation: 300,
      },
      allocation_details: {
        'cluster-1': {
          cluster_id: 'cluster-1',
          cluster_size: 400,
          allocated: 200,
          selected: 200,
          importance_score: 0.4,
        },
        'cluster-2': {
          cluster_id: 'cluster-2',
          cluster_size: 600,
          allocated: 300,
          selected: 300,
          importance_score: 0.6,
        },
      },
    };

    sessionAPI.sampleSession.mockResolvedValue(mockResponse);

    render(
      <SamplingDashboard
        sessionId={mockSessionId}
        totalPhotos={mockTotalPhotos}
        onSamplingComplete={mockOnSamplingComplete}
      />
    );

    const runButton = screen.getByRole('button', { name: /Run Smart Sampling/i });
    fireEvent.click(runButton);

    await waitFor(() => {
      expect(screen.getByText('Samples per Cluster')).toBeInTheDocument();
    });

    // Check that allocation details are displayed
    expect(screen.getByText(/200 \/ 400 photos/)).toBeInTheDocument();
    expect(screen.getByText(/300 \/ 600 photos/)).toBeInTheDocument();
  });
});
