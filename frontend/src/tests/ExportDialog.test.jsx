import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import ExportDialog from '../components/ExportDialog';
import { exportAPI } from '../services/api';

// Mock the API
vi.mock('../services/api', () => ({
  exportAPI: {
    previewExport: vi.fn(),
    exportSession: vi.fn(),
  },
}));

describe('ExportDialog', () => {
  const mockOnClose = vi.fn();
  const mockOnSuccess = vi.fn();
  const mockSessionId = 'test-session-123';
  const mockSessionName = 'Test Wedding';

  const mockPreviewData = {
    total_photos: 10,
    total_size_bytes: 10485760,
    total_size_mb: 10.0,
    by_category: {
      YES: 3,
      MAYBE: 5,
      BRIDE: 2,
    },
    categories: ['YES', 'MAYBE', 'BRIDE', 'GROOM', 'COMMON'],
  };

  const mockExportResponse = {
    message: 'Export completed successfully',
    statistics: {
      total_photos: 10,
      total_size_bytes: 10485760,
      total_size_mb: 10.0,
      exported_by_category: {
        YES: 3,
        MAYBE: 5,
        BRIDE: 2,
      },
      export_path: '/path/to/export',
      duration_seconds: 2.5,
    },
  };

  beforeEach(() => {
    vi.clearAllMocks();
    exportAPI.previewExport.mockResolvedValue(mockPreviewData);
    exportAPI.exportSession.mockResolvedValue(mockExportResponse);
  });

  it('renders export dialog with title', () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    expect(screen.getByRole('heading', { name: 'Export Photos' })).toBeInTheDocument();
  });

  it('loads preview on mount', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(exportAPI.previewExport).toHaveBeenCalledWith(mockSessionId, [
        'YES',
        'MAYBE',
        'BRIDE',
        'GROOM',
        'COMMON',
      ]);
    });
  });

  it('displays preview statistics', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(screen.getByText('10')).toBeInTheDocument(); // total photos
      expect(screen.getByText('10.00 MB')).toBeInTheDocument(); // total size
    });
  });

  it('displays all category options', () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    expect(screen.getByText('Yes')).toBeInTheDocument();
    expect(screen.getByText('No')).toBeInTheDocument();
    expect(screen.getByText('Maybe')).toBeInTheDocument();
    expect(screen.getByText('Bride')).toBeInTheDocument();
    expect(screen.getByText('Groom')).toBeInTheDocument();
    expect(screen.getByText('Common')).toBeInTheDocument();
  });

  it('allows toggling categories', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    // Find the checkbox within the Yes label
    const yesLabel = screen.getByText('Yes').closest('label');
    const yesCheckbox = yesLabel.querySelector('input[type="checkbox"]');
    expect(yesCheckbox).toBeChecked();

    // Uncheck YES
    fireEvent.click(yesCheckbox);
    expect(yesCheckbox).not.toBeChecked();

    // Preview should reload with new categories
    await waitFor(() => {
      expect(exportAPI.previewExport).toHaveBeenCalledWith(mockSessionId, ['MAYBE', 'BRIDE', 'GROOM', 'COMMON']);
    });
  });

  it('displays default location option', () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    expect(screen.getByText(/Use default location/i)).toBeInTheDocument();
  });

  it('allows custom location input', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    // Click custom location radio
    const customLocationRadio = screen.getByLabelText(/Custom location/i);
    fireEvent.click(customLocationRadio);

    // Input should appear
    await waitFor(() => {
      const input = screen.getByPlaceholderText(/Enter export directory path/i);
      expect(input).toBeInTheDocument();
    });
  });

  it('handles export successfully', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Export Photos' })).toBeInTheDocument();
    });

    // Click export button
    const exportButton = screen.getByRole('button', { name: /Export Photos/i });
    fireEvent.click(exportButton);

    // Should call export API
    await waitFor(() => {
      expect(exportAPI.exportSession).toHaveBeenCalledWith(
        mockSessionId,
        ['YES', 'MAYBE', 'BRIDE', 'GROOM', 'COMMON'],
        undefined
      );
    });

    // Should show success message
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Export completed successfully/i })).toBeInTheDocument();
    });

    // Should call onSuccess callback after delay
    await waitFor(
      () => {
        expect(mockOnSuccess).toHaveBeenCalledWith(mockExportResponse.statistics);
      },
      { timeout: 3000 }
    );
  });

  it('handles export with custom location', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Export Photos' })).toBeInTheDocument();
    });

    // Select custom location
    const customLocationRadio = screen.getByLabelText(/Custom location/i);
    fireEvent.click(customLocationRadio);

    // Enter custom path
    const input = await screen.findByPlaceholderText(/Enter export directory path/i);
    fireEvent.change(input, { target: { value: '/custom/path' } });

    // Click export button
    const exportButton = screen.getByRole('button', { name: /Export Photos/i });
    fireEvent.click(exportButton);

    // Should call export API with custom path
    await waitFor(() => {
      expect(exportAPI.exportSession).toHaveBeenCalledWith(
        mockSessionId,
        ['YES', 'MAYBE', 'BRIDE', 'GROOM', 'COMMON'],
        '/custom/path'
      );
    });
  });

  it('handles export error', async () => {
    const errorMessage = 'Export failed';
    exportAPI.exportSession.mockRejectedValueOnce(new Error(errorMessage));

    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Export Photos' })).toBeInTheDocument();
    });

    // Click export button
    const exportButton = screen.getByRole('button', { name: /Export Photos/i });
    fireEvent.click(exportButton);

    // Should show error message
    await waitFor(() => {
      expect(screen.getByText(/Export failed/i)).toBeInTheDocument();
    });

    // Should not call onSuccess
    expect(mockOnSuccess).not.toHaveBeenCalled();
  });

  it('disables export button when no categories selected', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Export Photos' })).toBeInTheDocument();
    });

    // Uncheck all categories
    const checkboxes = screen.getAllByRole('checkbox');
    checkboxes.forEach((checkbox) => {
      if (checkbox.checked) {
        fireEvent.click(checkbox);
      }
    });

    // Export button should be disabled
    const exportButton = screen.getByRole('button', { name: /Export Photos/i });
    expect(exportButton).toBeDisabled();
  });

  it('calls onClose when close button clicked', () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    const closeButton = screen.getByTitle('Close');
    fireEvent.click(closeButton);

    expect(mockOnClose).toHaveBeenCalled();
  });

  it('calls onClose when cancel button clicked', () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    const cancelButton = screen.getByRole('button', { name: /Cancel/i });
    fireEvent.click(cancelButton);

    expect(mockOnClose).toHaveBeenCalled();
  });

  it('displays photo count for each category in preview', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(screen.getByText('(3 photos)')).toBeInTheDocument(); // YES
      expect(screen.getByText('(5 photos)')).toBeInTheDocument(); // MAYBE
      expect(screen.getByText('(2 photos)')).toBeInTheDocument(); // BRIDE
    });
  });

  it('shows export statistics after successful export', async () => {
    render(
      <ExportDialog
        sessionId={mockSessionId}
        sessionName={mockSessionName}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Export Photos' })).toBeInTheDocument();
    });

    // Click export button
    const exportButton = screen.getByRole('button', { name: /Export Photos/i });
    fireEvent.click(exportButton);

    // Should show success statistics
    await waitFor(() => {
      expect(screen.getByText('10')).toBeInTheDocument(); // photos count
      expect(screen.getByText('10 MB')).toBeInTheDocument(); // size
      expect(screen.getByText('2.5s')).toBeInTheDocument(); // duration
      expect(screen.getByText('/path/to/export')).toBeInTheDocument(); // path
    });
  });
});
