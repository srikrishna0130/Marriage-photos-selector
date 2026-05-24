import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import CategorySelector from '../../components/CategorySelector';

describe('CategorySelector', () => {
  it('renders all six buttons (3 sides + 3 decisions)', () => {
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={vi.fn()} />);
    ['Yes', 'No', 'Maybe', 'Bride', 'Groom', 'Common'].forEach((label) => {
      expect(screen.getByText(label)).toBeInTheDocument();
    });
  });

  it('disables decision buttons when no side is set', () => {
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={vi.fn()} />);
    ['Yes', 'No', 'Maybe'].forEach((label) => {
      expect(screen.getByText(label).closest('button')).toBeDisabled();
    });
    ['Bride', 'Groom', 'Common'].forEach((label) => {
      expect(screen.getByText(label).closest('button')).not.toBeDisabled();
    });
  });

  it('enables decision buttons once a side is set', () => {
    render(<CategorySelector currentDecision={null} currentSide="BRIDE" onChange={vi.fn()} />);
    ['Yes', 'No', 'Maybe'].forEach((label) => {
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

  it('clicking the active side clears both side and decision', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision="YES" currentSide="BRIDE" onChange={onChange} />);
    fireEvent.click(screen.getByText('Bride').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ side: null, category: null });
  });

  it('clicking a decision (with a side set) sends { category }', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision={null} currentSide="GROOM" onChange={onChange} />);
    fireEvent.click(screen.getByText('Maybe').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ category: 'MAYBE' });
  });

  it('clicking the active decision clears it', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision="YES" currentSide="BRIDE" onChange={onChange} />);
    fireEvent.click(screen.getByText('Yes').closest('button'));
    expect(onChange).toHaveBeenCalledWith({ category: null });
  });

  it('clicking a disabled decision does not call onChange', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentDecision={null} currentSide={null} onChange={onChange} />);
    fireEvent.click(screen.getByText('Yes').closest('button'));
    expect(onChange).not.toHaveBeenCalled();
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
