"""
Tests for Quality Scorer Service
"""

import pytest
from services.quality_scorer import (
    calculate_quality_score,
    calculate_quality_score_simple,
    rank_photos_by_quality,
    get_quality_distribution,
    get_quality_category
)


class TestCalculateQualityScore:
    """Tests for calculate_quality_score function."""
    
    def test_perfect_photo(self):
        """Test quality score for perfect photo: sharp, faces, unique."""
        score = calculate_quality_score(
            blur_score=500.0,  # Very sharp (at max)
            face_count=5,      # Multiple faces (at max)
            is_similar=False   # Unique
        )
        # Expected: 100 * 0.4 + 100 * 0.3 + 100 * 0.3 = 100
        assert score == 100.0
    
    def test_sharp_no_faces_unique(self):
        """Test quality score for sharp photo without faces."""
        score = calculate_quality_score(
            blur_score=400.0,  # Sharp (80% of max)
            face_count=0,      # No faces
            is_similar=False   # Unique
        )
        # Expected: 80 * 0.4 + 0 * 0.3 + 100 * 0.3 = 32 + 0 + 30 = 62
        assert score == 62.0
    
    def test_blurry_with_faces_unique(self):
        """Test quality score for blurry photo with faces."""
        score = calculate_quality_score(
            blur_score=50.0,   # Blurry (10% of max)
            face_count=3,      # Has faces (60% of max)
            is_similar=False   # Unique
        )
        # Expected: 10 * 0.4 + 60 * 0.3 + 100 * 0.3 = 4 + 18 + 30 = 52
        assert score == 52.0
    
    def test_average_quality_similar_best(self):
        """Test quality score for average photo that's best in similar group."""
        score = calculate_quality_score(
            blur_score=250.0,  # Average (50% of max)
            face_count=2,      # Some faces (40% of max)
            is_similar=True,
            is_best_in_group=True
        )
        # Expected: 50 * 0.4 + 40 * 0.3 + 50 * 0.3 = 20 + 12 + 15 = 47
        assert score == 47.0
    
    def test_average_quality_similar_not_best(self):
        """Test quality score for average photo that's not best in similar group."""
        score = calculate_quality_score(
            blur_score=250.0,  # Average (50% of max)
            face_count=2,      # Some faces (40% of max)
            is_similar=True,
            is_best_in_group=False
        )
        # Expected: 50 * 0.4 + 40 * 0.3 + 20 * 0.3 = 20 + 12 + 6 = 38
        assert score == 38.0
    
    def test_weight_distribution(self):
        """Test that weights add up correctly (blur=40%, faces=30%, unique=30%)."""
        # Test with known values
        score = calculate_quality_score(
            blur_score=500.0,  # 100
            face_count=5,      # 100
            is_similar=False   # 100
        )
        assert score == 100.0
        
        score = calculate_quality_score(
            blur_score=0,      # 0
            face_count=0,      # 0
            is_similar=True,
            is_best_in_group=False  # 20
        )
        # Expected: 0 * 0.4 + 0 * 0.3 + 20 * 0.3 = 6
        assert score == 6.0
    
    def test_face_count_scaling(self):
        """Test face count normalization."""
        # 1 face = 20%
        score1 = calculate_quality_score(
            blur_score=0, face_count=1, is_similar=False
        )
        # Expected: 0 * 0.4 + 20 * 0.3 + 100 * 0.3 = 36
        assert score1 == 36.0
        
        # 5 faces = 100%
        score5 = calculate_quality_score(
            blur_score=0, face_count=5, is_similar=False
        )
        # Expected: 0 * 0.4 + 100 * 0.3 + 100 * 0.3 = 60
        assert score5 == 60.0
        
        # 10 faces = capped at 100%
        score10 = calculate_quality_score(
            blur_score=0, face_count=10, is_similar=False
        )
        assert score10 == 60.0  # Same as 5 faces
    
    def test_blur_score_capping(self):
        """Test blur score normalization and capping."""
        # 250 = 50% of default max (500)
        score_250 = calculate_quality_score(
            blur_score=250.0, face_count=0, is_similar=False, blur_max=500.0
        )
        # Expected: 50 * 0.4 + 0 * 0.3 + 100 * 0.3 = 20 + 30 = 50
        assert score_250 == 50.0
        
        # 1000 > max, should cap at 100%
        score_1000 = calculate_quality_score(
            blur_score=1000.0, face_count=0, is_similar=False, blur_max=500.0
        )
        # Expected: 100 * 0.4 + 0 * 0.3 + 100 * 0.3 = 40 + 30 = 70
        assert score_1000 == 70.0
    
    def test_negative_inputs(self):
        """Test handling of negative inputs."""
        # Should handle gracefully by using 0
        score = calculate_quality_score(
            blur_score=-100.0,
            face_count=-5,
            is_similar=False
        )
        # Expected: 0 * 0.4 + 0 * 0.3 + 100 * 0.3 = 30
        assert score == 30.0
    
    def test_custom_blur_max(self):
        """Test custom blur_max parameter."""
        score = calculate_quality_score(
            blur_score=500.0,
            face_count=0,
            is_similar=False,
            blur_max=1000.0  # Different max
        )
        # Expected: 50 * 0.4 + 0 * 0.3 + 100 * 0.3 = 20 + 30 = 50
        assert score == 50.0
    
    def test_custom_faces_max(self):
        """Test custom faces_max parameter."""
        score = calculate_quality_score(
            blur_score=0,
            face_count=5,
            is_similar=False,
            faces_max=10  # Different max
        )
        # Expected: 0 * 0.4 + 50 * 0.3 + 100 * 0.3 = 15 + 30 = 45
        assert score == 45.0


class TestCalculateQualityScoreSimple:
    """Tests for calculate_quality_score_simple function."""
    
    def test_all_data_provided(self):
        """Test with all data provided."""
        score = calculate_quality_score_simple(
            blur_score=400.0,
            face_count=3,
            similar_group_id=None
        )
        assert score > 0
        assert score <= 100
    
    def test_missing_blur_score(self):
        """Test with missing blur score (should use default)."""
        score = calculate_quality_score_simple(
            blur_score=None,
            face_count=2,
            similar_group_id=None
        )
        # Should use default blur_score of 250 (50% of max)
        # Expected: 50 * 0.4 + 40 * 0.3 + 100 * 0.3 = 20 + 12 + 30 = 62
        assert score == 62.0
    
    def test_missing_face_count(self):
        """Test with missing face count (should use 0)."""
        score = calculate_quality_score_simple(
            blur_score=300.0,
            face_count=None,
            similar_group_id=None
        )
        # Expected: 60 * 0.4 + 0 * 0.3 + 100 * 0.3 = 24 + 30 = 54
        assert score == 54.0
    
    def test_in_similar_group(self):
        """Test photo in similar group."""
        score_best = calculate_quality_score_simple(
            blur_score=400.0,
            face_count=2,
            similar_group_id="group123",
            is_best_in_group=True
        )
        
        score_not_best = calculate_quality_score_simple(
            blur_score=400.0,
            face_count=2,
            similar_group_id="group123",
            is_best_in_group=False
        )
        
        # Best photo should have higher score
        assert score_best > score_not_best
    
    def test_all_missing(self):
        """Test with all data missing (should use defaults)."""
        score = calculate_quality_score_simple()
        # Expected: 50 * 0.4 + 0 * 0.3 + 100 * 0.3 = 20 + 30 = 50
        assert score == 50.0


class TestRankPhotosByQuality:
    """Tests for rank_photos_by_quality function."""
    
    def test_ranking_basic(self):
        """Test basic ranking of photos."""
        photos = [
            {'id': 1, 'quality_score': 75.5},
            {'id': 2, 'quality_score': 92.3},
            {'id': 3, 'quality_score': 68.1},
            {'id': 4, 'quality_score': 85.0}
        ]
        
        ranked = rank_photos_by_quality(photos)
        
        assert len(ranked) == 4
        assert ranked[0]['id'] == 2  # Highest score
        assert ranked[1]['id'] == 4
        assert ranked[2]['id'] == 1
        assert ranked[3]['id'] == 3  # Lowest score
    
    def test_ranking_with_ties(self):
        """Test ranking with tied scores."""
        photos = [
            {'id': 1, 'quality_score': 75.0},
            {'id': 2, 'quality_score': 75.0},
            {'id': 3, 'quality_score': 80.0}
        ]
        
        ranked = rank_photos_by_quality(photos)
        
        assert ranked[0]['id'] == 3  # Highest
        # Tied photos maintain relative order
        assert ranked[0]['quality_score'] == 80.0
        assert ranked[1]['quality_score'] == 75.0
        assert ranked[2]['quality_score'] == 75.0
    
    def test_ranking_with_missing_scores(self):
        """Test ranking with missing quality scores."""
        photos = [
            {'id': 1, 'quality_score': 75.0},
            {'id': 2},  # Missing score
            {'id': 3, 'quality_score': 80.0},
            {'id': 4, 'quality_score': None}  # None score
        ]
        
        ranked = rank_photos_by_quality(photos)
        
        # Photos with missing scores should be at the end
        assert ranked[0]['id'] == 3
        assert ranked[1]['id'] == 1
        assert ranked[2]['id'] in [2, 4]
        assert ranked[3]['id'] in [2, 4]
    
    def test_empty_list(self):
        """Test ranking empty list."""
        ranked = rank_photos_by_quality([])
        assert ranked == []


class TestGetQualityDistribution:
    """Tests for get_quality_distribution function."""
    
    def test_basic_distribution(self):
        """Test basic distribution calculation."""
        scores = [10, 25, 30, 45, 50, 65, 70, 85, 90, 95]
        dist = get_quality_distribution(scores, num_bins=5)
        
        assert len(dist['counts']) == 5
        assert len(dist['bin_labels']) == 5
        assert sum(dist['counts']) == 10
        assert dist['statistics']['total'] == 10
    
    def test_distribution_statistics(self):
        """Test distribution statistics."""
        scores = [20, 40, 60, 80, 100]
        dist = get_quality_distribution(scores, num_bins=5)
        
        stats = dist['statistics']
        assert stats['min'] == 20
        assert stats['max'] == 100
        assert stats['mean'] == 60.0
        assert stats['median'] == 60.0
        assert stats['total'] == 5
    
    def test_single_bin(self):
        """Test distribution with single bin."""
        scores = [25, 50, 75]
        dist = get_quality_distribution(scores, num_bins=1)
        
        assert len(dist['counts']) == 1
        assert dist['counts'][0] == 3
    
    def test_many_bins(self):
        """Test distribution with many bins."""
        scores = list(range(0, 101, 10))  # 0, 10, 20, ..., 100
        dist = get_quality_distribution(scores, num_bins=10)
        
        assert len(dist['counts']) == 10
        # Each bin should have roughly 1 photo (some might have 2 due to boundaries)
        assert all(c >= 1 for c in dist['counts'])
    
    def test_empty_scores(self):
        """Test distribution with empty scores list."""
        dist = get_quality_distribution([], num_bins=10)
        
        assert dist['counts'] == []
        assert dist['bin_labels'] == []
        assert dist['statistics']['total'] == 0
    
    def test_invalid_scores_filtered(self):
        """Test that invalid scores are filtered out."""
        scores = [25, None, 50, -10, 150, 75]
        dist = get_quality_distribution(scores, num_bins=5)
        
        # Should only count valid scores (25, 50, 75)
        assert dist['statistics']['total'] == 3
    
    def test_all_same_score(self):
        """Test distribution when all scores are the same."""
        scores = [50.0] * 10
        dist = get_quality_distribution(scores, num_bins=10)
        
        # All should be in one bin
        assert sum(dist['counts']) == 10
        # One bin should have all 10
        assert 10 in dist['counts']
    
    def test_bin_boundaries(self):
        """Test that bin boundaries are correct."""
        scores = [0, 25, 50, 75, 100]
        dist = get_quality_distribution(scores, num_bins=4)
        
        # Bins should be 0-25, 25-50, 50-75, 75-100
        assert len(dist['bins']) == 5  # num_bins + 1 edges
        assert dist['bins'][0] == 0
        assert dist['bins'][-1] == 100


class TestGetQualityCategory:
    """Tests for get_quality_category function."""
    
    def test_poor_category(self):
        """Test poor quality category."""
        assert get_quality_category(0) == 'poor'
        assert get_quality_category(20) == 'poor'
        assert get_quality_category(39) == 'poor'
    
    def test_fair_category(self):
        """Test fair quality category."""
        assert get_quality_category(40) == 'fair'
        assert get_quality_category(50) == 'fair'
        assert get_quality_category(59) == 'fair'
    
    def test_good_category(self):
        """Test good quality category."""
        assert get_quality_category(60) == 'good'
        assert get_quality_category(70) == 'good'
        assert get_quality_category(79) == 'good'
    
    def test_excellent_category(self):
        """Test excellent quality category."""
        assert get_quality_category(80) == 'excellent'
        assert get_quality_category(90) == 'excellent'
        assert get_quality_category(100) == 'excellent'
    
    def test_boundary_values(self):
        """Test boundary values between categories."""
        assert get_quality_category(39.9) == 'poor'
        assert get_quality_category(40.0) == 'fair'
        assert get_quality_category(59.9) == 'fair'
        assert get_quality_category(60.0) == 'good'
        assert get_quality_category(79.9) == 'good'
        assert get_quality_category(80.0) == 'excellent'


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_zero_values(self):
        """Test with all zero values."""
        score = calculate_quality_score(
            blur_score=0,
            face_count=0,
            is_similar=True,
            is_best_in_group=False
        )
        # Expected: 0 * 0.4 + 0 * 0.3 + 20 * 0.3 = 6
        assert score == 6.0
    
    def test_very_large_values(self):
        """Test with very large values."""
        score = calculate_quality_score(
            blur_score=10000.0,  # Way above max
            face_count=100,       # Way above max
            is_similar=False
        )
        # Should be capped
        assert score == 100.0
    
    def test_float_face_count(self):
        """Test that integer face_count is expected."""
        # This should work even with float (will be converted)
        score = calculate_quality_score(
            blur_score=250.0,
            face_count=2.5,  # Float instead of int
            is_similar=False
        )
        assert score > 0
    
    def test_score_rounding(self):
        """Test that scores are properly rounded."""
        score = calculate_quality_score(
            blur_score=333.333,
            face_count=2,
            is_similar=False
        )
        # Should be rounded to 2 decimal places
        assert isinstance(score, float)
        assert len(str(score).split('.')[-1]) <= 2


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
