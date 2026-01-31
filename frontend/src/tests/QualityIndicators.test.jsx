import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import QualityIndicators from '../QualityIndicators';

describe('QualityIndicators', () => {
  it('should render blur warning when photo is blurry', () => {
    render(
      <QualityIndicators
        isBlurry={true}
        blurScore={45.5}
        faceCount={0}
        qualityScore={null}
      />
    );

    expect(screen.getByText(/blurry/i)).toBeInTheDocument();
  });

  it('should render face count when faces detected', () => {
    render(
      <QualityIndicators
        isBlurry={false}
        faceCount={3}
        qualityScore={null}
      />
    );

    expect(screen.getByText(/3 faces/i)).toBeInTheDocument();
  });

  it('should render quality score with correct tier', () => {
    const { rerender } = render(
      <QualityIndicators
        isBlurry={false}
        faceCount={0}
        qualityScore={85}
      />
    );

    // High quality
    let qualityElement = screen.getByText(/85/);
    expect(qualityElement.closest('.indicator')).toHaveClass('quality-high');

    // Medium quality
    rerender(
      <QualityIndicators
        isBlurry={false}
        faceCount={0}
        qualityScore={65}
      />
    );
    qualityElement = screen.getByText(/65/);
    expect(qualityElement.closest('.indicator')).toHaveClass('quality-medium');

    // Low quality
    rerender(
      <QualityIndicators
        isBlurry={false}
        faceCount={0}
        qualityScore={30}
      />
    );
    qualityElement = screen.getByText(/30/);
    expect(qualityElement.closest('.indicator')).toHaveClass('quality-low');
  });

  it('should render uniqueness indicator for unique photo', () => {
    render(
      <QualityIndicators
        isBlurry={false}
        faceCount={0}
        qualityScore={null}
        uniquenessType="unique"
      />
    );

    expect(screen.getByText(/unique photo/i)).toBeInTheDocument();
    expect(screen.getByText('⭐')).toBeInTheDocument();
  });

  it('should render uniqueness indicator for best in group', () => {
    render(
      <QualityIndicators
        isBlurry={false}
        faceCount={0}
        qualityScore={null}
        uniquenessType="best_in_group"
        similarCount={5}
      />
    );

    expect(screen.getByText(/best in similar group/i)).toBeInTheDocument();
    expect(screen.getByText(/5 similar/i)).toBeInTheDocument();
  });

  it('should render uniqueness indicator for duplicate', () => {
    render(
      <QualityIndicators
        isBlurry={false}
        faceCount={0}
        qualityScore={null}
        uniquenessType="duplicate"
      />
    );

    expect(screen.getByText(/duplicate photo/i)).toBeInTheDocument();
    expect(screen.getByText('📋')).toBeInTheDocument();
  });

  it('should render compact mode correctly', () => {
    const { container } = render(
      <QualityIndicators
        isBlurry={true}
        faceCount={2}
        qualityScore={75}
        compact={true}
      />
    );

    expect(container.querySelector('.quality-indicators')).toHaveClass('compact');
    expect(container.querySelectorAll('.indicator-badge')).toHaveLength(3);
  });

  it('should not render indicators when data is missing', () => {
    const { container } = render(
      <QualityIndicators
        isBlurry={false}
        faceCount={0}
        qualityScore={null}
      />
    );

    const indicators = container.querySelectorAll('.indicator');
    expect(indicators).toHaveLength(0);
  });

  it('should render all indicators when all data is present', () => {
    const { container } = render(
      <QualityIndicators
        isBlurry={true}
        blurScore={42}
        faceCount={3}
        qualityScore={68}
        uniquenessType="best_in_group"
        similarCount={4}
      />
    );

    const indicators = container.querySelectorAll('.indicator');
    expect(indicators.length).toBeGreaterThanOrEqual(4);
  });
});
