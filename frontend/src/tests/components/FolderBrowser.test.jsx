import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import FolderBrowser from '../../components/FolderBrowser';

const folders = [
  {
    key: 'ceremony',
    name: 'Ceremony',
    total: 10,
    reviewed: 4,
    matching: 5,
    by_decision: { YES: 2, NO: 1, MAYBE: 1, UNTAGGED: 6 },
    by_side: { BRIDE: 3, GROOM: 2, COMMON: 1, UNSIDED: 4 },
  },
  {
    key: 'empty-match',
    name: 'Empty match',
    total: 7,
    reviewed: 1,
    matching: 0,
    by_decision: { YES: 0, NO: 1, MAYBE: 0, UNTAGGED: 6 },
    by_side: { BRIDE: 0, GROOM: 1, COMMON: 0, UNSIDED: 6 },
  },
];

const folderSummary = {
  total: 100,
  matching: 88,
  by_decision: { ALL: 100, UNTAGGED: 12, YES: 24, NO: 40, MAYBE: 24 },
  by_side: { ALL: 100, UNSIDED: 10, BRIDE: 45, GROOM: 35, COMMON: 10 },
};

const renderBrowser = (props = {}) => {
  const defaults = {
    session: { name: 'Wedding', photo_dir: 'D:\\photos' },
    folders,
    folderSummary,
    filter: { decision: null, side: null },
    setFilter: vi.fn(),
    onOpenFolder: vi.fn(),
    onOpenAllPhotos: vi.fn(),
    onExitSession: vi.fn(),
    onExport: vi.fn(),
  };

  const merged = { ...defaults, ...props };
  render(<FolderBrowser {...merged} />);
  return merged;
};

describe('FolderBrowser', () => {
  it('renders chip strip with the decision row', () => {
    renderBrowser();

    expect(screen.getByText('Show:')).toBeInTheDocument();
    expect(screen.getByLabelText('Decision filters')).toBeInTheDocument();
    // Side filter row was removed per UX request.
    expect(screen.queryByLabelText('Side filters')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Untagged \(12\)/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /✓ Yes \(24\)/ })).toBeInTheDocument();
  });

  it('renders All photos card with overall tagging progress when no filter', () => {
    renderBrowser();

    const card = screen.getByText('All photos').closest('button');
    expect(card).toHaveClass('all-photos-card');
    // No filter active → show tagging progress, not matching/total.
    expect(within(card).getByText(/5 of 100 tagged/)).toBeInTheDocument();
  });

  it('renders All photos card with matching count when a filter is active', () => {
    renderBrowser({ filter: { decision: 'YES', side: null } });

    const card = screen.getByText('All photos').closest('button');
    expect(within(card).getByText(/88 matching/)).toBeInTheDocument();
    // Tagging progress still visible as secondary info.
    expect(within(card).getByText(/5 of 100 tagged/)).toBeInTheDocument();
  });

  it('renders folder cards with tagging progress when no filter', () => {
    renderBrowser();

    const ceremony = screen.getByText('Ceremony').closest('button');
    // 4 / 10 reviewed = 40%
    expect(within(ceremony).getByText(/4 of 10 tagged/)).toBeInTheDocument();
    expect(within(ceremony).getByText(/· 40%/)).toBeInTheDocument();
  });

  it('renders folder cards with matching count when a filter is active', () => {
    renderBrowser({ filter: { decision: 'YES', side: null } });

    const ceremony = screen.getByText('Ceremony').closest('button');
    expect(within(ceremony).getByText(/5 matching/)).toBeInTheDocument();
    expect(within(ceremony).getByText(/4 of 10 tagged/)).toBeInTheDocument();
  });

  it('clicking a Decision chip calls setFilter', () => {
    const setFilter = vi.fn();
    renderBrowser({ setFilter });

    const decisionRow = screen.getByLabelText('Decision filters');
    fireEvent.click(within(decisionRow).getByRole('button', { name: /✓ Yes \(24\)/ }));

    expect(setFilter).toHaveBeenCalledWith({ decision: 'YES' });
  });

  it('clicking the active chip clears that dimension', () => {
    const setFilter = vi.fn();
    renderBrowser({ filter: { decision: 'YES', side: null }, setFilter });

    const decisionRow = screen.getByLabelText('Decision filters');
    fireEvent.click(within(decisionRow).getByRole('button', { name: /✓ Yes \(24\)/ }));

    expect(setFilter).toHaveBeenCalledWith({ decision: null });
  });

  it('clicking All clears that dimension', () => {
    const setFilter = vi.fn();
    renderBrowser({ filter: { decision: 'NO', side: null }, setFilter });

    const decisionRow = screen.getByLabelText('Decision filters');
    fireEvent.click(within(decisionRow).getByRole('button', { name: /All \(100\)/ }));

    expect(setFilter).toHaveBeenCalledWith({ decision: null });
  });

  it('clicking a folder calls onOpenFolder with that folder', () => {
    const onOpenFolder = vi.fn();
    renderBrowser({ onOpenFolder });

    fireEvent.click(screen.getByText('Ceremony').closest('button'));

    expect(onOpenFolder).toHaveBeenCalledWith(folders[0]);
  });

  it('clicking the All-photos card calls onOpenAllPhotos', () => {
    const onOpenAllPhotos = vi.fn();
    renderBrowser({ onOpenAllPhotos });

    fireEvent.click(screen.getByText('All photos').closest('button'));

    expect(onOpenAllPhotos).toHaveBeenCalledTimes(1);
  });

  it('folder card with matching=0 has dimmed class but is still clickable', () => {
    const onOpenFolder = vi.fn();
    renderBrowser({ onOpenFolder });

    const card = screen.getByText('Empty match').closest('button');
    expect(card).toHaveClass('dimmed');

    fireEvent.click(card);
    expect(onOpenFolder).toHaveBeenCalledWith(folders[1]);
  });
});
