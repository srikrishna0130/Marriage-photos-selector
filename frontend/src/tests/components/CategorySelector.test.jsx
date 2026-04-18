import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import CategorySelector from '../../components/CategorySelector';

describe('CategorySelector', () => {
  it('renders all category buttons', () => {
    render(<CategorySelector currentCategory={null} onChange={vi.fn()} />);
    
    expect(screen.getByText('Yes')).toBeInTheDocument();
    expect(screen.getByText('No')).toBeInTheDocument();
    expect(screen.getByText('Maybe')).toBeInTheDocument();
    expect(screen.getByText('Bride')).toBeInTheDocument();
    expect(screen.getByText('Groom')).toBeInTheDocument();
    expect(screen.getByText('Common')).toBeInTheDocument();
  });

  it('highlights selected category', () => {
    render(<CategorySelector currentCategory="YES" onChange={vi.fn()} />);
    
    const yesButton = screen.getByText('Yes').closest('button');
    expect(yesButton).toHaveClass('selected');
  });

  it('calls onChange with category when clicked', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentCategory={null} onChange={onChange} />);
    
    const maybeButton = screen.getByText('Maybe').closest('button');
    fireEvent.click(maybeButton);
    
    expect(onChange).toHaveBeenCalledWith('MAYBE');
  });

  it('calls onChange with null to deselect when same category clicked', () => {
    const onChange = vi.fn();
    render(<CategorySelector currentCategory="YES" onChange={onChange} />);
    
    const yesButton = screen.getByText('Yes').closest('button');
    fireEvent.click(yesButton);
    
    expect(onChange).toHaveBeenCalledWith(null);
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
    
    expect(screen.getByText('Y')).toBeInTheDocument();
    expect(screen.getByText('N')).toBeInTheDocument();
    expect(screen.getByText('M')).toBeInTheDocument();
    expect(screen.getByText('B')).toBeInTheDocument();
    expect(screen.getByText('G')).toBeInTheDocument();
    expect(screen.getByText('C')).toBeInTheDocument();
  });
});
