import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import CategorySelector from '../../components/CategorySelector';

describe('CategorySelector', () => {
  it('renders all six buttons (3 decisions + 3 sides)', () => {
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={vi.fn()} />);
    ['Yes', 'No', 'Maybe', 'Bride', 'Groom', 'Common'].forEach((label) => {
      expect(screen.getByText(label)).toBeInTheDocument();
    });
  });

  it('all six are enabled by default — decision and side are independent', () => {
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={vi.fn()} />);
    ['Yes', 'No', 'Maybe', 'Bride', 'Groom', 'Common'].forEach((label) => {
      expect(screen.getByText(label).closest('button')).not.toBeDisabled();
    });
  });

  it('highlights the active side and decision', () => {
    render(<CategorySelector currentDecision="YES" currentSide="BRIDE" onChange={vi.fn()} />);
    expect(screen.getByText('Yes').closest('button')).toHaveClass('selected');
    expect(screen.getByText('Bride').closest('button')).toHaveClass('selected');
    expect(screen.getByText('No').closest('button')).not.toHaveClass('selected');
  });

  it('clicking a side sends { side }', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={onChange} />);
    fireEvent.click(screen.getByText('Bride').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ side: 'BRIDE' });
  });

  it('clicking the active side clears only the side', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision="YES" currentSide="BRIDE" onChange={onChange} />);
    fireEvent.click(screen.getByText('Bride').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ side: null });
  });

  it('clicking a decision sends { category } — no side required', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={onChange} />);
    fireEvent.click(screen.getByText('Maybe').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ category: 'MAYBE' });
  });

  it('clicking a decision with a side already set still works', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision={null} currentSide="GROOM" onChange={onChange} />);
    fireEvent.click(screen.getByText('Yes').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ category: 'YES' });
  });

  it('clicking the active decision clears it', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision="YES" currentSide="BRIDE" onChange={onChange} />);
    fireEvent.click(screen.getByText('Yes').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ category: null });
  });

  it('disables every button when disabled prop is true', () => {
    render(
      <CategorySelector
        currentDecision={null}
        currentSide="BRIDE"
        onChange={vi.fn()}
        disabled
      />
    );
    screen.getAllByRole('button').forEach((b) => expect(b).toBeDisabled());
  });

  it('displays keyboard shortcuts', () => {
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={vi.fn()} />);
    ['Y', 'N', 'M', 'B', 'G', 'C'].forEach((k) => {
      expect(screen.getByText(k)).toBeInTheDocument();
    });
  });
});
