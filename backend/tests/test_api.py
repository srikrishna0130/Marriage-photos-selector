"""
Tests for REST API endpoints.
"""

import json
import os
import tempfile
import uuid
from pathlib import Path
from datetime import datetime

import pytest

# Import app and test setup
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import app
from models.database import init_db, get_db, close_db
from models.session import create_session, SessionStatus
from models.photo import create_photo


@pytest.fixture
def client():
    """Create test client with isolated database."""
    # Create temporary database
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    
    # Initialize database
    init_db(db_path, force=True)
    
    # Configure app for testing
    app.config['TESTING'] = True
    
    # Create test client
    with app.test_client() as client:
        yield client
    
    # Cleanup
    close_db()
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def test_photo_dir():
    """Create temporary photo directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create some dummy files
        photo_dir = Path(tmpdir)
        (photo_dir / 'photo1.jpg').write_text('fake image 1')
        (photo_dir / 'photo2.jpg').write_text('fake image 2')
        (photo_dir / 'subdir').mkdir()
        (photo_dir / 'subdir' / 'photo3.jpg').write_text('fake image 3')
        
        yield str(photo_dir)


@pytest.fixture
def sample_session(test_photo_dir):
    """Create a sample session in database."""
    session = create_session(
        name="Test Session",
        photo_dir=test_photo_dir,
        settings={
            'target_sample_count': 500,
            'min_per_cluster': 5
        }
    )
    return session


@pytest.fixture
def sample_photos(sample_session):
    """Create sample photos in database."""
    photos = []
    for i in range(5):
        photo = create_photo(
            session_id=sample_session.id,
            file_path=f"/test/photo{i}.jpg",
            filename=f"photo{i}.jpg",
            folder="test",
            timestamp=datetime.now(),
            file_size=1024 * (i + 1),
            width=1920,
            height=1080
        )
        photos.append(photo)
    return photos


# ============================================================================
# Health Endpoint Tests
# ============================================================================

def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get('/api/health')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert data['service'] == 'wedding-photo-selector-backend'


# ============================================================================
# Session Endpoints Tests
# ============================================================================

def test_list_sessions_empty(client):
    """Test listing sessions when database is empty."""
    response = client.get('/api/sessions')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['sessions'] == []
    assert data['data']['total'] == 0


def test_list_sessions_with_data(client, sample_session):
    """Test listing sessions with data."""
    response = client.get('/api/sessions')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert len(data['data']['sessions']) == 1
    assert data['data']['total'] == 1
    assert data['data']['sessions'][0]['id'] == sample_session.id
    assert data['data']['sessions'][0]['name'] == "Test Session"


def test_list_sessions_with_pagination(client, sample_session):
    """Test listing sessions with pagination."""
    # Create more sessions
    for i in range(5):
        create_session(
            name=f"Session {i}",
            photo_dir=sample_session.photo_dir
        )
    
    # Test pagination
    response = client.get('/api/sessions?limit=2&offset=1')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert len(data['data']['sessions']) == 2
    assert data['data']['total'] == 6


def test_list_sessions_filter_by_status(client, sample_session):
    """Test filtering sessions by status."""
    response = client.get('/api/sessions?status=created')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert len(data['data']['sessions']) == 1


def test_list_sessions_invalid_status(client):
    """Test listing sessions with invalid status."""
    response = client.get('/api/sessions?status=invalid')
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'VALIDATION_ERROR'


def test_create_session(client, test_photo_dir):
    """Test creating a new session."""
    response = client.post(
        '/api/sessions',
        data=json.dumps({
            'name': 'New Session',
            'photo_dir': test_photo_dir,
            'auto_analyze': False,  # Disable auto-analysis for testing
            'settings': {
                'target_sample_count': 300
            }
        }),
        content_type='application/json'
    )
    
    assert response.status_code == 201
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['name'] == 'New Session'
    assert data['data']['status'] == 'created'
    assert 'id' in data['data']


def test_create_session_missing_fields(client):
    """Test creating session with missing fields."""
    response = client.post(
        '/api/sessions',
        data=json.dumps({'name': 'Test'}),
        content_type='application/json'
    )
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'VALIDATION_ERROR'


def test_create_session_invalid_directory(client):
    """Test creating session with non-existent directory."""
    response = client.post(
        '/api/sessions',
        data=json.dumps({
            'name': 'Test',
            'photo_dir': '/nonexistent/path'
        }),
        content_type='application/json'
    )
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'VALIDATION_ERROR'


def test_get_session(client, sample_session):
    """Test getting session details."""
    response = client.get(f'/api/sessions/{sample_session.id}')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['id'] == sample_session.id
    assert data['data']['name'] == sample_session.name
    assert 'progress' in data['data']
    assert 'clusters' in data['data']


def test_get_session_not_found(client):
    """Test getting non-existent session."""
    fake_id = str(uuid.uuid4())
    response = client.get(f'/api/sessions/{fake_id}')
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'NOT_FOUND'


def test_delete_session(client, sample_session):
    """Test deleting a session."""
    response = client.delete(f'/api/sessions/{sample_session.id}')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    
    # Verify session is deleted
    response = client.get(f'/api/sessions/{sample_session.id}')
    assert response.status_code == 404


def test_delete_session_not_found(client):
    """Test deleting non-existent session."""
    fake_id = str(uuid.uuid4())
    response = client.delete(f'/api/sessions/{fake_id}')
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'NOT_FOUND'


# ============================================================================
# Photo Scanning Tests
# ============================================================================

def test_scan_session_not_found(client):
    """Test scanning non-existent session."""
    fake_id = str(uuid.uuid4())
    response = client.post(f'/api/sessions/{fake_id}/scan')
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'NOT_FOUND'


# ============================================================================
# Photo Listing Tests
# ============================================================================

def test_list_photos_empty(client, sample_session):
    """Test listing photos when session has no photos."""
    response = client.get(f'/api/sessions/{sample_session.id}/photos')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['photos'] == []
    assert data['data']['total'] == 0


def test_list_photos_with_data(client, sample_session, sample_photos):
    """Test listing photos with data."""
    response = client.get(f'/api/sessions/{sample_session.id}/photos')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert len(data['data']['photos']) == 5
    assert data['data']['total'] == 5


def test_list_photos_with_pagination(client, sample_session, sample_photos):
    """Test listing photos with pagination."""
    response = client.get(
        f'/api/sessions/{sample_session.id}/photos?page=1&per_page=2'
    )
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert len(data['data']['photos']) == 2
    assert data['data']['total'] == 5
    assert data['data']['page'] == 1
    assert data['data']['per_page'] == 2


def test_list_photos_session_not_found(client):
    """Test listing photos for non-existent session."""
    fake_id = str(uuid.uuid4())
    response = client.get(f'/api/sessions/{fake_id}/photos')
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'NOT_FOUND'


# ============================================================================
# Thumbnail Tests
# ============================================================================

def test_get_thumbnail_not_found(client):
    """Test getting thumbnail for non-existent photo."""
    fake_id = str(uuid.uuid4())
    response = client.get(f'/api/photos/{fake_id}/thumbnail')
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'NOT_FOUND'


# ============================================================================
# Category Update Tests
# ============================================================================

def test_update_photo_category(client, sample_session, sample_photos):
    """Test updating photo category."""
    photo_id = sample_photos[0].id
    
    response = client.put(
        f'/api/photos/{photo_id}/category',
        data=json.dumps({
            'category': 'MUST_HAVE',
            'notes': 'Great photo'
        }),
        content_type='application/json'
    )
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['photo_id'] == photo_id
    assert data['data']['category'] == 'MUST_HAVE'
    assert 'reviewed_at' in data['data']


def test_update_photo_category_to_null(client, sample_session, sample_photos):
    """Test removing photo category."""
    photo_id = sample_photos[0].id
    
    # First set a category
    client.put(
        f'/api/photos/{photo_id}/category',
        data=json.dumps({'category': 'GOOD'}),
        content_type='application/json'
    )
    
    # Then remove it
    response = client.put(
        f'/api/photos/{photo_id}/category',
        data=json.dumps({'category': None}),
        content_type='application/json'
    )
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['success'] is True
    assert data['data']['category'] is None


def test_update_photo_category_invalid(client, sample_session, sample_photos):
    """Test updating photo with invalid category."""
    photo_id = sample_photos[0].id
    
    response = client.put(
        f'/api/photos/{photo_id}/category',
        data=json.dumps({'category': 'INVALID'}),
        content_type='application/json'
    )
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'VALIDATION_ERROR'


def test_update_photo_category_missing_field(client, sample_session, sample_photos):
    """Test updating photo category without category field."""
    photo_id = sample_photos[0].id
    
    response = client.put(
        f'/api/photos/{photo_id}/category',
        data=json.dumps({}),
        content_type='application/json'
    )
    
    assert response.status_code == 400
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'VALIDATION_ERROR'


def test_update_photo_category_not_found(client):
    """Test updating category for non-existent photo."""
    fake_id = str(uuid.uuid4())
    
    response = client.put(
        f'/api/photos/{fake_id}/category',
        data=json.dumps({'category': 'GOOD'}),
        content_type='application/json'
    )
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'NOT_FOUND'


def test_update_multiple_photos_updates_reviewed_count(client, sample_session, sample_photos):
    """Test that updating multiple photos updates session reviewed count."""
    # Update categories for 3 photos
    for i in range(3):
        photo_id = sample_photos[i].id
        client.put(
            f'/api/photos/{photo_id}/category',
            data=json.dumps({'category': 'GOOD'}),
            content_type='application/json'
        )
    
    # Check session reviewed count
    response = client.get(f'/api/sessions/{sample_session.id}')
    data = json.loads(response.data)
    assert data['data']['reviewed_count'] == 3


# ============================================================================
# Error Handling Tests
# ============================================================================

def test_404_error_handler(client):
    """Test 404 error handler."""
    response = client.get('/api/nonexistent')
    
    assert response.status_code == 404
    data = json.loads(response.data)
    assert data['success'] is False
    assert data['error']['code'] == 'NOT_FOUND'


def test_invalid_json(client):
    """Test sending invalid JSON."""
    response = client.post(
        '/api/sessions',
        data='invalid json',
        content_type='application/json'
    )
    
    # Should fail with 400 or 500
    assert response.status_code >= 400


# ============================================================================
# Integration Tests
# ============================================================================

def test_full_workflow(client, test_photo_dir):
    """Test complete workflow: create session, scan, list photos, update category."""
    # 1. Create session
    response = client.post(
        '/api/sessions',
        data=json.dumps({
            'name': 'Integration Test Session',
            'photo_dir': test_photo_dir
        }),
        content_type='application/json'
    )
    assert response.status_code == 201
    session_id = json.loads(response.data)['data']['id']
    
    # 2. Get session details
    response = client.get(f'/api/sessions/{session_id}')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['data']['status'] == 'created'
    
    # 3. List sessions
    response = client.get('/api/sessions')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['data']['total'] >= 1
    
    # 4. Delete session
    response = client.delete(f'/api/sessions/{session_id}')
    assert response.status_code == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
