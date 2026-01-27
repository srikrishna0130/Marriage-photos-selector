import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import CategorySelector from '../../components/CategorySelector';

describe('CategorySelector', () => {
  it('renders all category buttons', () => {
    render(<CategorySelector currentCategory={null} onChange={vi.fn()} />);
    
    expect(screen.getByText('Keep')).toBeInTheDocument();
    expect(screen.getByText('Maybe')).toBeInTheDocument();
    expect(screen.getByText('Skip')).toBeInTheDocument();
    expect(screen.getByText('Flag')).toBeInTheDocument();
  });

  it('highlights selected category', () => {
    render(<CategorySelector currentCategory="KEEP" onChange={vi.fn()} />);
    
    const keepButton = screen.getByText('Keep').closest('button');
    expect(keepButton).toHaveClass('selected');
  });

  it('calls onChange when category is clicked', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentCategory={null} onChange={onChange} />);
    
    const maybeButton = screen.getByText('Maybe').closest('button');
    fireEvent.click(maybeButton);
    
    expect(onChange).toHaveBeenCalledWith('MAYBE');
  });

  it('disables buttons when disabled prop is true', () => {
    render(<CategorySelector currentCategory={null} onChange={vi.fn()} disabled={true} />);
    
    const buttons = screen.getAllByRole('button');
    buttons.forEach(button => {
      expect(button).toBeDisabled();
    });
  });

  it('displays keyboard shortcuts', () => {
    render(<CategorySelector currentCategory={null} onChange={vi.fn()} />);
    
    expect(screen.getByText('1')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText('4')).toBeInTheDocument();
  });
});
