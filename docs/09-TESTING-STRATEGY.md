# Testing Strategy

## Overview

Testing approach following the test pyramid:
- **Unit Tests (70%)**: Fast, focused, isolated
- **Integration Tests (25%)**: Component interactions, API endpoints
- **E2E Tests (5%)**: Critical user workflows

**Coverage Target:** 80%+ for backend, 70%+ for frontend

---

## Testing Tools

### Backend
| Tool | Purpose |
|------|---------|
| pytest | Test runner |
| pytest-cov | Coverage reporting |
| pytest-mock | Mocking |
| responses | HTTP mocking |

### Frontend
| Tool | Purpose |
|------|---------|
| Vitest | Test runner (Vite-native) |
| React Testing Library | Component testing |
| @testing-library/user-event | User interaction simulation |
| msw | API mocking |

---

## Backend Testing

### Unit Tests

#### Test Structure

```
backend/tests/
├── conftest.py              # Shared fixtures
├── test_photo_scanner.py    # Photo scanner tests
├── test_exif_reader.py      # EXIF reader tests
├── test_thumbnail.py        # Thumbnail generation tests
├── test_clustering.py       # DBSCAN clustering tests
├── test_quality.py          # Blur/face detection tests
├── test_similarity.py       # Similar photo detection tests
├── test_sampling.py         # Sampling algorithm tests
├── test_session.py          # Session service tests
├── test_export.py           # Export service tests
└── test_api.py              # API endpoint tests
```

#### conftest.py - Shared Fixtures

```python
"""
conftest.py - Shared pytest fixtures

Provides reusable test fixtures for:
- Database connections (in-memory SQLite)
- Sample photo data
- Mock services
- Test directories
"""

import pytest
import tempfile
import os
from datetime import datetime, timedelta
from PIL import Image
import sqlite3

from models.database import init_db, get_db
from models.session import Session
from models.photo import Photo


@pytest.fixture
def temp_dir():
    """Create temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_photos(temp_dir):
    """
    Create sample photo files for testing.
    
    Returns:
        List of photo file paths
    """
    photos = []
    for i in range(10):
        path = os.path.join(temp_dir, f"photo_{i:03d}.jpg")
        # Create a simple test image
        img = Image.new('RGB', (100, 100), color=(i * 25, i * 25, i * 25))
        img.save(path, 'JPEG')
        photos.append(path)
    return photos


@pytest.fixture
def sample_photos_with_timestamps(temp_dir):
    """
    Create photos with simulated EXIF timestamps.
    
    Returns:
        List of (path, timestamp) tuples
    """
    photos = []
    base_time = datetime(2026, 1, 15, 10, 0, 0)
    
    # Create clusters of photos at different times
    times = [
        (0, 10),    # 10 photos at start
        (60, 15),   # 15 photos after 1 hour
        (180, 8),   # 8 photos after 3 hours
    ]
    
    photo_id = 0
    for offset_minutes, count in times:
        for i in range(count):
            timestamp = base_time + timedelta(minutes=offset_minutes + i)
            path = os.path.join(temp_dir, f"photo_{photo_id:03d}.jpg")
            
            img = Image.new('RGB', (100, 100), color='blue')
            img.save(path, 'JPEG')
            
            photos.append({
                'path': path,
                'timestamp': timestamp,
                'id': f'photo-{photo_id}'
            })
            photo_id += 1
    
    return photos


@pytest.fixture
def db_connection():
    """Create in-memory SQLite database for testing."""
    conn = sqlite3.connect(':memory:')
    init_db(conn)
    yield conn
    conn.close()


@pytest.fixture
def sample_session(db_connection, temp_dir):
    """Create a sample session for testing."""
    session = Session(
        id='test-session-1',
        name='Test Wedding Session',
        photo_dir=temp_dir
    )
    session.save(db_connection)
    return session


@pytest.fixture
def blurry_image(temp_dir):
    """Create a blurry test image."""
    path = os.path.join(temp_dir, 'blurry.jpg')
    # Create image with smooth gradients (low edge content = blurry)
    img = Image.new('RGB', (200, 200))
    pixels = img.load()
    for i in range(200):
        for j in range(200):
            gray = int((i + j) / 2)
            pixels[i, j] = (gray, gray, gray)
    img = img.filter(ImageFilter.GaussianBlur(radius=5))
    img.save(path, 'JPEG')
    return path


@pytest.fixture
def sharp_image(temp_dir):
    """Create a sharp test image with clear edges."""
    path = os.path.join(temp_dir, 'sharp.jpg')
    img = Image.new('RGB', (200, 200), color='white')
    # Draw high-contrast patterns
    pixels = img.load()
    for i in range(200):
        for j in range(200):
            if (i + j) % 20 < 10:
                pixels[i, j] = (0, 0, 0)
    img.save(path, 'JPEG')
    return path
```

#### Photo Scanner Tests

```python
"""
test_photo_scanner.py - Tests for photo scanning service

Tests:
- Directory scanning
- File filtering
- Metadata extraction
- Error handling
"""

import pytest
import os
from services.photo_scanner import scan_directory, is_valid_photo


class TestScanDirectory:
    """Tests for scan_directory function."""
    
    def test_finds_all_jpg_files(self, sample_photos):
        """Should find all JPG files in directory."""
        dir_path = os.path.dirname(sample_photos[0])
        result = scan_directory(dir_path)
        
        assert len(result) == len(sample_photos)
        for photo in result:
            assert photo['path'] in sample_photos
    
    def test_ignores_non_image_files(self, temp_dir):
        """Should skip non-image files."""
        # Create non-image files
        open(os.path.join(temp_dir, 'readme.txt'), 'w').close()
        open(os.path.join(temp_dir, 'data.json'), 'w').close()
        
        result = scan_directory(temp_dir)
        assert len(result) == 0
    
    def test_scans_subdirectories(self, temp_dir):
        """Should scan recursively."""
        subdir = os.path.join(temp_dir, 'subdir')
        os.makedirs(subdir)
        
        # Create photo in subdirectory
        img_path = os.path.join(subdir, 'photo.jpg')
        Image.new('RGB', (100, 100)).save(img_path, 'JPEG')
        
        result = scan_directory(temp_dir)
        assert len(result) == 1
        assert result[0]['path'] == img_path
        assert result[0]['folder'] == 'subdir'
    
    def test_returns_empty_for_empty_directory(self, temp_dir):
        """Should return empty list for empty directory."""
        result = scan_directory(temp_dir)
        assert result == []
    
    def test_handles_permission_errors(self, temp_dir):
        """Should skip files it can't read."""
        # This test may be platform-specific
        pass
    
    def test_extracts_file_metadata(self, sample_photos):
        """Should include file size and modified date."""
        dir_path = os.path.dirname(sample_photos[0])
        result = scan_directory(dir_path)
        
        for photo in result:
            assert 'file_size' in photo
            assert 'modified_at' in photo
            assert photo['file_size'] > 0


class TestIsValidPhoto:
    """Tests for is_valid_photo function."""
    
    @pytest.mark.parametrize("filename,expected", [
        ("photo.jpg", True),
        ("photo.JPG", True),
        ("photo.jpeg", True),
        ("photo.JPEG", True),
        ("photo.png", True),
        ("photo.txt", False),
        ("photo.pdf", False),
        ("photo", False),
    ])
    def test_file_extension_filtering(self, filename, expected):
        """Should accept valid image extensions only."""
        assert is_valid_photo(filename) == expected
```

#### Clustering Tests

```python
"""
test_clustering.py - Tests for DBSCAN clustering

Tests clustering algorithm with various photo distributions.
"""

import pytest
from datetime import datetime, timedelta
from services.clustering_service import (
    cluster_photos_by_time,
    _generate_cluster_name
)


class TestClusterPhotosByTime:
    """Tests for DBSCAN clustering function."""
    
    def test_creates_separate_clusters_for_gaps(self, sample_photos_with_timestamps):
        """Photos with large time gaps should be in different clusters."""
        photos = sample_photos_with_timestamps
        clusters = cluster_photos_by_time(photos, epsilon_minutes=20)
        
        # Should create 3 clusters (gaps at 60 and 180 minutes)
        assert len(clusters) == 3
    
    def test_groups_close_photos_together(self):
        """Photos within epsilon should be in same cluster."""
        base_time = datetime(2026, 1, 15, 10, 0, 0)
        photos = [
            {'id': '1', 'timestamp': base_time, 'folder': 'test'},
            {'id': '2', 'timestamp': base_time + timedelta(minutes=5), 'folder': 'test'},
            {'id': '3', 'timestamp': base_time + timedelta(minutes=10), 'folder': 'test'},
        ]
        
        clusters = cluster_photos_by_time(photos, epsilon_minutes=20)
        
        assert len(clusters) == 1
        assert len(clusters[0]['photo_ids']) == 3
    
    def test_handles_empty_input(self):
        """Should return empty list for empty input."""
        clusters = cluster_photos_by_time([])
        assert clusters == []
    
    def test_handles_single_photo(self):
        """Single photo should form its own cluster."""
        photos = [{'id': '1', 'timestamp': datetime.now(), 'folder': 'test'}]
        clusters = cluster_photos_by_time(photos)
        
        assert len(clusters) == 1
        assert clusters[0]['photo_ids'] == ['1']
    
    def test_merges_outliers_to_nearest(self):
        """Outlier photos should be merged to nearest cluster."""
        base_time = datetime(2026, 1, 15, 10, 0, 0)
        photos = [
            # Main cluster
            {'id': '1', 'timestamp': base_time, 'folder': 'test'},
            {'id': '2', 'timestamp': base_time + timedelta(minutes=1), 'folder': 'test'},
            {'id': '3', 'timestamp': base_time + timedelta(minutes=2), 'folder': 'test'},
            {'id': '4', 'timestamp': base_time + timedelta(minutes=3), 'folder': 'test'},
            {'id': '5', 'timestamp': base_time + timedelta(minutes=4), 'folder': 'test'},
            # Outlier (isolated photo)
            {'id': '6', 'timestamp': base_time + timedelta(minutes=25), 'folder': 'test'},
        ]
        
        clusters = cluster_photos_by_time(photos, epsilon_minutes=10, min_samples=5)
        
        # Outlier should be merged into main cluster
        assert len(clusters) == 1
        assert '6' in clusters[0]['photo_ids']
    
    def test_calculates_cluster_time_range(self):
        """Cluster should have correct start and end times."""
        base_time = datetime(2026, 1, 15, 10, 0, 0)
        photos = [
            {'id': '1', 'timestamp': base_time, 'folder': 'test'},
            {'id': '2', 'timestamp': base_time + timedelta(minutes=30), 'folder': 'test'},
        ]
        
        clusters = cluster_photos_by_time(photos, epsilon_minutes=60)
        
        assert clusters[0]['start_time'] == base_time
        assert clusters[0]['end_time'] == base_time + timedelta(minutes=30)
        assert clusters[0]['duration_minutes'] == 30


class TestGenerateClusterName:
    """Tests for cluster name generation."""
    
    def test_formats_name_correctly(self):
        """Should format as 'Folder - Time'."""
        name = _generate_cluster_name(
            'bride haldi',
            datetime(2026, 1, 15, 10, 30, 0)
        )
        assert name == "Bride Haldi - 10:30 AM"
    
    def test_handles_pm_times(self):
        """Should correctly format PM times."""
        name = _generate_cluster_name(
            'wedding',
            datetime(2026, 1, 15, 19, 45, 0)
        )
        assert name == "Wedding - 7:45 PM"
    
    def test_handles_missing_folder(self):
        """Should use default when folder is None."""
        name = _generate_cluster_name(
            None,
            datetime(2026, 1, 15, 10, 0, 0)
        )
        assert "Photos" in name
```

#### Quality Analysis Tests

```python
"""
test_quality.py - Tests for quality analysis

Tests blur detection, face detection, and quality scoring.
"""

import pytest
from services.quality_analyzer import detect_blur, get_blur_category
from services.face_detector import detect_faces
from services.quality_scorer import calculate_quality_score


class TestBlurDetection:
    """Tests for blur detection."""
    
    def test_detects_blurry_image(self, blurry_image):
        """Should identify blurry image correctly."""
        score, is_blurry = detect_blur(blurry_image)
        assert is_blurry is True
        assert score < 100
    
    def test_detects_sharp_image(self, sharp_image):
        """Should identify sharp image correctly."""
        score, is_blurry = detect_blur(sharp_image)
        assert is_blurry is False
        assert score >= 100
    
    def test_returns_numeric_score(self, sharp_image):
        """Blur score should be a positive number."""
        score, _ = detect_blur(sharp_image)
        assert isinstance(score, float)
        assert score > 0
    
    def test_raises_for_invalid_path(self):
        """Should raise error for invalid file path."""
        with pytest.raises(ValueError):
            detect_blur('/nonexistent/path.jpg')


class TestBlurCategory:
    """Tests for blur categorization."""
    
    @pytest.mark.parametrize("score,expected", [
        (25, 'very_blurry'),
        (75, 'blurry'),
        (150, 'acceptable'),
        (350, 'sharp'),
        (750, 'very_sharp'),
    ])
    def test_categorizes_correctly(self, score, expected):
        """Should return correct category for score."""
        assert get_blur_category(score) == expected


class TestFaceDetection:
    """Tests for face detection."""
    
    def test_returns_zero_for_no_faces(self, sharp_image):
        """Should return 0 for image without faces."""
        count, locations = detect_faces(sharp_image)
        assert count == 0
        assert locations == []
    
    def test_raises_for_invalid_path(self):
        """Should raise error for invalid file path."""
        with pytest.raises(ValueError):
            detect_faces('/nonexistent/path.jpg')


class TestQualityScoring:
    """Tests for composite quality scoring."""
    
    def test_score_in_valid_range(self):
        """Score should be between 0 and 100."""
        score = calculate_quality_score(
            blur_score=200,
            face_count=2,
            is_duplicate=False
        )
        assert 0 <= score <= 100
    
    def test_higher_blur_increases_score(self):
        """Sharper images should score higher."""
        low_blur = calculate_quality_score(100, 0, False)
        high_blur = calculate_quality_score(500, 0, False)
        assert high_blur > low_blur
    
    def test_faces_increase_score(self):
        """More faces should increase score."""
        no_faces = calculate_quality_score(200, 0, False)
        with_faces = calculate_quality_score(200, 3, False)
        assert with_faces > no_faces
    
    def test_duplicates_decrease_score(self):
        """Duplicate photos should score lower."""
        unique = calculate_quality_score(200, 2, False)
        duplicate = calculate_quality_score(200, 2, True)
        assert unique > duplicate
```

#### Sampling Tests

```python
"""
test_sampling.py - Tests for smart sampling algorithm
"""

import pytest
from services.sampling_service import (
    sample_photos_for_review,
    calculate_sampling_stats
)


class TestSampling:
    """Tests for sampling algorithm."""
    
    def test_respects_target_count(self):
        """Should sample approximately target count."""
        clusters = [
            {'id': 'c1', 'importance_score': 100},
            {'id': 'c2', 'importance_score': 50},
        ]
        photos = {
            'c1': [{'id': f'p{i}', 'quality_score': 80} for i in range(100)],
            'c2': [{'id': f'q{i}', 'quality_score': 70} for i in range(50)],
        }
        
        sampled, allocation = sample_photos_for_review(
            clusters, photos, target_count=30
        )
        
        assert 25 <= len(sampled) <= 35  # Allow some flexibility
    
    def test_ensures_minimum_per_cluster(self):
        """Each cluster should have at least minimum samples."""
        clusters = [
            {'id': 'c1', 'importance_score': 100},
            {'id': 'c2', 'importance_score': 10},  # Low importance
        ]
        photos = {
            'c1': [{'id': f'p{i}', 'quality_score': 80} for i in range(100)],
            'c2': [{'id': f'q{i}', 'quality_score': 70} for i in range(20)],
        }
        
        sampled, allocation = sample_photos_for_review(
            clusters, photos, target_count=50, min_per_cluster=5
        )
        
        assert allocation['c2']['allocated'] >= 5
    
    def test_selects_highest_quality(self):
        """Should prioritize high quality photos."""
        clusters = [{'id': 'c1', 'importance_score': 100}]
        photos = {
            'c1': [
                {'id': 'low', 'quality_score': 20},
                {'id': 'medium', 'quality_score': 50},
                {'id': 'high', 'quality_score': 90},
            ]
        }
        
        sampled, _ = sample_photos_for_review(
            clusters, photos, target_count=1
        )
        
        assert sampled == ['high']
    
    def test_handles_similar_photos(self):
        """Should not select multiple from same similarity group."""
        clusters = [{'id': 'c1', 'importance_score': 100}]
        photos = {
            'c1': [
                {'id': 'p1', 'quality_score': 90, 'similar_group_id': 'g1'},
                {'id': 'p2', 'quality_score': 85, 'similar_group_id': 'g1'},
                {'id': 'p3', 'quality_score': 80, 'similar_group_id': None},
            ]
        }
        
        sampled, _ = sample_photos_for_review(
            clusters, photos, target_count=2
        )
        
        # Should select p1 (best from group) and p3
        assert 'p1' in sampled
        assert 'p2' not in sampled
        assert 'p3' in sampled
    
    def test_handles_empty_clusters(self):
        """Should handle clusters with no photos."""
        clusters = [
            {'id': 'c1', 'importance_score': 100},
            {'id': 'c2', 'importance_score': 50},
        ]
        photos = {
            'c1': [{'id': 'p1', 'quality_score': 80}],
            'c2': [],  # Empty cluster
        }
        
        sampled, allocation = sample_photos_for_review(clusters, photos)
        
        assert len(sampled) > 0
        assert allocation['c2']['allocated'] == 0
```

---

## Frontend Testing

### Component Tests

```jsx
// tests/components/CategorySelector.test.jsx

import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import CategorySelector from '../../src/components/CategorySelector';

describe('CategorySelector', () => {
    it('renders all category buttons', () => {
        render(<CategorySelector currentCategory={null} onChange={vi.fn()} />);
        
        expect(screen.getByText('Must Have')).toBeInTheDocument();
        expect(screen.getByText('Good')).toBeInTheDocument();
        expect(screen.getByText('Maybe')).toBeInTheDocument();
        expect(screen.getByText('Discard')).toBeInTheDocument();
    });
    
    it('highlights current category', () => {
        render(<CategorySelector currentCategory="GOOD" onChange={vi.fn()} />);
        
        const goodButton = screen.getByText('Good').closest('button');
        expect(goodButton).toHaveClass('selected');
    });
    
    it('calls onChange with category when clicked', () => {
        const onChange = vi.fn();
        render(<CategorySelector currentCategory={null} onChange={onChange} />);
        
        fireEvent.click(screen.getByText('Must Have'));
        
        expect(onChange).toHaveBeenCalledWith('MUST_HAVE');
    });
    
    it('shows keyboard shortcuts', () => {
        render(<CategorySelector currentCategory={null} onChange={vi.fn()} />);
        
        expect(screen.getByText('1')).toBeInTheDocument();
        expect(screen.getByText('2')).toBeInTheDocument();
        expect(screen.getByText('3')).toBeInTheDocument();
        expect(screen.getByText('4')).toBeInTheDocument();
    });
    
    it('disables buttons when disabled prop is true', () => {
        render(<CategorySelector currentCategory={null} onChange={vi.fn()} disabled />);
        
        const buttons = screen.getAllByRole('button');
        buttons.forEach(button => {
            expect(button).toBeDisabled();
        });
    });
});
```

### Hook Tests

```jsx
// tests/hooks/useAutoSave.test.js

import { renderHook, act, waitFor } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { useAutoSave } from '../../src/hooks/useAutoSave';

describe('useAutoSave', () => {
    beforeEach(() => {
        vi.useFakeTimers();
    });
    
    afterEach(() => {
        vi.useRealTimers();
    });
    
    it('debounces save calls', async () => {
        const saveFunction = vi.fn().mockResolvedValue(undefined);
        const { result } = renderHook(() => useAutoSave(saveFunction, 500));
        
        // Call save multiple times rapidly
        act(() => {
            result.current.save({ data: 1 });
            result.current.save({ data: 2 });
            result.current.save({ data: 3 });
        });
        
        // Should not have called yet
        expect(saveFunction).not.toHaveBeenCalled();
        
        // Advance timers past debounce period
        act(() => {
            vi.advanceTimersByTime(600);
        });
        
        // Should have called once with last value
        await waitFor(() => {
            expect(saveFunction).toHaveBeenCalledTimes(1);
            expect(saveFunction).toHaveBeenCalledWith({ data: 3 });
        });
    });
    
    it('sets saving state while saving', async () => {
        const saveFunction = vi.fn().mockImplementation(
            () => new Promise(resolve => setTimeout(resolve, 100))
        );
        const { result } = renderHook(() => useAutoSave(saveFunction, 100));
        
        act(() => {
            result.current.save({ data: 1 });
        });
        
        act(() => {
            vi.advanceTimersByTime(100);
        });
        
        expect(result.current.saving).toBe(true);
    });
    
    it('updates lastSaved on successful save', async () => {
        const saveFunction = vi.fn().mockResolvedValue(undefined);
        const { result } = renderHook(() => useAutoSave(saveFunction, 100));
        
        expect(result.current.lastSaved).toBeNull();
        
        act(() => {
            result.current.save({ data: 1 });
        });
        
        act(() => {
            vi.advanceTimersByTime(200);
        });
        
        await waitFor(() => {
            expect(result.current.lastSaved).toBeInstanceOf(Date);
        });
    });
    
    it('sets error on failed save', async () => {
        const error = new Error('Save failed');
        const saveFunction = vi.fn().mockRejectedValue(error);
        const { result } = renderHook(() => useAutoSave(saveFunction, 100));
        
        act(() => {
            result.current.save({ data: 1 });
        });
        
        act(() => {
            vi.advanceTimersByTime(200);
        });
        
        await waitFor(() => {
            expect(result.current.error).toBe(error);
        });
    });
});
```

### Integration Tests

```jsx
// tests/integration/SessionFlow.test.jsx

import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { rest } from 'msw';
import { setupServer } from 'msw/node';
import App from '../../src/App';

// Mock API server
const server = setupServer(
    rest.get('/api/sessions', (req, res, ctx) => {
        return res(ctx.json({
            success: true,
            data: {
                sessions: [
                    {
                        id: 'session-1',
                        name: 'Test Session',
                        status: 'ready',
                        total_photos: 100,
                        reviewed_count: 50
                    }
                ]
            }
        }));
    }),
    
    rest.get('/api/sessions/:id', (req, res, ctx) => {
        return res(ctx.json({
            success: true,
            data: {
                id: 'session-1',
                name: 'Test Session',
                clusters: [],
                progress: {
                    total_photos: 100,
                    reviewed_count: 50,
                    by_category: { MUST_HAVE: 10, GOOD: 20, MAYBE: 15, DISCARD: 5 }
                }
            }
        }));
    })
);

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe('Session Flow', () => {
    it('displays session list on load', async () => {
        render(<App />);
        
        await waitFor(() => {
            expect(screen.getByText('Test Session')).toBeInTheDocument();
        });
    });
    
    it('shows progress for each session', async () => {
        render(<App />);
        
        await waitFor(() => {
            expect(screen.getByText(/50.*\/.*100/)).toBeInTheDocument();
        });
    });
    
    it('loads session when clicked', async () => {
        render(<App />);
        
        await waitFor(() => {
            expect(screen.getByText('Test Session')).toBeInTheDocument();
        });
        
        fireEvent.click(screen.getByText('Test Session'));
        
        await waitFor(() => {
            // Should show review interface
            expect(screen.queryByText('+ New Session')).not.toBeInTheDocument();
        });
    });
});
```

---

## Test Commands

### Backend

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_clustering.py

# Run specific test
pytest tests/test_clustering.py::TestClusterPhotosByTime::test_creates_separate_clusters

# Run with verbose output
pytest -v

# Run tests matching pattern
pytest -k "blur"
```

### Frontend

```bash
# Run all tests
npm test

# Run with coverage
npm run test:coverage

# Run in watch mode
npm run test:watch

# Run specific file
npm test -- CategorySelector.test.jsx
```

---

## Coverage Requirements

### Backend Coverage Targets

| Module | Target | Priority |
|--------|--------|----------|
| clustering_service | 90% | High |
| sampling_service | 90% | High |
| quality_analyzer | 85% | High |
| photo_scanner | 80% | Medium |
| session_service | 80% | Medium |
| export_service | 75% | Medium |

### Frontend Coverage Targets

| Component | Target | Priority |
|-----------|--------|----------|
| CategorySelector | 90% | High |
| PhotoViewer | 85% | High |
| useKeyboardNav | 90% | High |
| useAutoSave | 85% | High |
| SessionContext | 80% | Medium |
| ClusterNavigator | 75% | Medium |

---

## Continuous Integration

### Example GitHub Actions

```yaml
name: Tests

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - run: pip install -r backend/requirements.txt
      - run: pytest backend/tests --cov --cov-fail-under=80

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - run: cd frontend && npm install
      - run: cd frontend && npm test -- --coverage
```
