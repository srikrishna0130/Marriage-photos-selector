import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import SessionSelector from '../../components/SessionSelector';
import { sessionAPI } from '../../services/api';

// Mock the API
vi.mock('../../services/api', () => ({
  sessionAPI: {
    listSessions: vi.fn(),
    createSession: vi.fn(),
    deleteSession: vi.fn(),
    analyzeSession: vi.fn(),
  },
}));

describe('SessionSelector', () => {
  it('renders session selector heading', async () => {
    sessionAPI.listSessions.mockResolvedValue({ sessions: [] });
    
    render(<SessionSelector onSessionSelect={vi.fn()} />);
    
    await waitFor(() => {
      expect(screen.getByText('Wedding Photo Selector')).toBeInTheDocument();
    });
  });

  it('displays list of sessions', async () => {
    const mockSessions = [
      {
        id: '1',
        name: 'Test Session',
        total_photos: 100,
        reviewed_count: 50,
        status: 'ready',
        created_at: '2026-01-26T10:00:00Z',
      },
    ];
    
    sessionAPI.listSessions.mockResolvedValue({ sessions: mockSessions });
    
    render(<SessionSelector onSessionSelect={vi.fn()} />);
    
    await waitFor(() => {
      expect(screen.getByText('Test Session')).toBeInTheDocument();
      expect(screen.getByText('100')).toBeInTheDocument();
      expect(screen.getByText('50')).toBeInTheDocument();
    });
  });

  it('shows create session form when button clicked', async () => {
    sessionAPI.listSessions.mockResolvedValue({ sessions: [] });
    
    render(<SessionSelector onSessionSelect={vi.fn()} />);
    
    await waitFor(() => {
      const createButton = screen.getByText('+ New Session');
      fireEvent.click(createButton);
    });
    
    expect(screen.getByText('Create New Session')).toBeInTheDocument();
    expect(screen.getByLabelText('Session Name')).toBeInTheDocument();
    expect(screen.getByLabelText('Photo Directory Path')).toBeInTheDocument();
  });

  it('calls onSessionSelect when session is clicked', async () => {
    const mockSessions = [
      {
        id: '1',
        name: 'Test Session',
        total_photos: 100,
        reviewed_count: 50,
        status: 'ready',
        created_at: '2026-01-26T10:00:00Z',
      },
    ];
    
    sessionAPI.listSessions.mockResolvedValue({ sessions: mockSessions });
    const onSessionSelect = vi.fn();
    
    render(<SessionSelector onSessionSelect={onSessionSelect} />);
    
    await waitFor(() => {
      const sessionCard = screen.getByText('Test Session').closest('.session-card');
      fireEvent.click(sessionCard);
    });
    
    expect(onSessionSelect).toHaveBeenCalledWith(mockSessions[0]);
  });

  it('shows empty state when no sessions', async () => {
    sessionAPI.listSessions.mockResolvedValue({ sessions: [] });
    
    render(<SessionSelector onSessionSelect={vi.fn()} />);
    
    await waitFor(() => {
      expect(screen.getByText(/No sessions yet/)).toBeInTheDocument();
    });
  });
});
