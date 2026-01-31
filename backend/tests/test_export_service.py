"""
Tests for export service.
"""

import os
import json
import shutil
import tempfile
import pytest
from pathlib import Path
from datetime import datetime

from models.database import init_db, get_db
from models.session import create_session, SessionStatus
from models.photo import create_photo
from services.export_service import ExportService, ExportStatistics


@pytest.fixture
def temp_dirs():
    """Create temporary directories for testing."""
    photo_dir = tempfile.mkdtemp(prefix='test_photos_')
    export_dir = tempfile.mkdtemp(prefix='test_export_')
    
    yield photo_dir, export_dir
    
    # Cleanup
    shutil.rmtree(photo_dir, ignore_errors=True)
    shutil.rmtree(export_dir, ignore_errors=True)


@pytest.fixture
def export_service():
    """Create export service instance."""
    return ExportService()


@pytest.fixture
def test_session_with_photos(temp_dirs):
    """Create test session with photos."""
    photo_dir, _ = temp_dirs
    
    # Initialize database
    init_db()
    
    # Create session
    session = create_session(
        name="Test Wedding",
        photo_dir=photo_dir,
        settings={}
    )
    
    # Create folder structure
    folder1 = os.path.join(photo_dir, 'ceremony')
    folder2 = os.path.join(photo_dir, 'reception')
    os.makedirs(folder1, exist_ok=True)
    os.makedirs(folder2, exist_ok=True)
    
    # Create test photo files
    test_photos = []
    
    # Create photos in ceremony folder
    for i in range(3):
        photo_path = os.path.join(folder1, f'photo_{i+1}.jpg')
        with open(photo_path, 'wb') as f:
            f.write(b'fake photo data ' * 100)  # Some data
        
        photo = create_photo(
            session_id=session.id,
            file_path=photo_path,
            filename=f'photo_{i+1}.jpg',
            folder='ceremony',
            timestamp=datetime(2024, 1, 15, 14, i, 0),
            file_size=os.path.getsize(photo_path)
        )
        test_photos.append(photo)
    
    # Create photos in reception folder
    for i in range(2):
        photo_path = os.path.join(folder2, f'photo_{i+4}.jpg')
        with open(photo_path, 'wb') as f:
            f.write(b'fake photo data ' * 100)
        
        photo = create_photo(
            session_id=session.id,
            file_path=photo_path,
            filename=f'photo_{i+4}.jpg',
            folder='reception',
            timestamp=datetime(2024, 1, 15, 18, i, 0),
            file_size=os.path.getsize(photo_path)
        )
        test_photos.append(photo)
    
    # Add photo selections
    conn = get_db()
    cursor = conn.cursor()
    
    # Photo 1: MUST_HAVE
    cursor.execute("""
        INSERT INTO photo_selections (id, session_id, photo_id, category, reviewed_at)
        VALUES (?, ?, ?, ?, ?)
    """, (os.urandom(16).hex(), session.id, test_photos[0].id, 'MUST_HAVE', datetime.now().isoformat()))
    
    # Photo 2: GOOD
    cursor.execute("""
        INSERT INTO photo_selections (id, session_id, photo_id, category, reviewed_at)
        VALUES (?, ?, ?, ?, ?)
    """, (os.urandom(16).hex(), session.id, test_photos[1].id, 'GOOD', datetime.now().isoformat()))
    
    # Photo 3: MAYBE
    cursor.execute("""
        INSERT INTO photo_selections (id, session_id, photo_id, category, reviewed_at)
        VALUES (?, ?, ?, ?, ?)
    """, (os.urandom(16).hex(), session.id, test_photos[2].id, 'MAYBE', datetime.now().isoformat()))
    
    # Photo 4: DISCARD
    cursor.execute("""
        INSERT INTO photo_selections (id, session_id, photo_id, category, reviewed_at)
        VALUES (?, ?, ?, ?, ?)
    """, (os.urandom(16).hex(), session.id, test_photos[3].id, 'DISCARD', datetime.now().isoformat()))
    
    # Photo 5: GOOD
    cursor.execute("""
        INSERT INTO photo_selections (id, session_id, photo_id, category, reviewed_at)
        VALUES (?, ?, ?, ?, ?)
    """, (os.urandom(16).hex(), session.id, test_photos[4].id, 'GOOD', datetime.now().isoformat()))
    
    conn.commit()
    
    return session, test_photos


def test_preview_export(export_service, test_session_with_photos):
    """Test export preview."""
    session, photos = test_session_with_photos
    
    # Preview with default categories (MUST_HAVE, GOOD, MAYBE)
    preview = export_service.preview_export(session.id)
    
    assert preview['total_photos'] == 4  # 1 MUST_HAVE + 2 GOOD + 1 MAYBE
    assert preview['total_size_bytes'] > 0
    assert preview['by_category']['MUST_HAVE'] == 1
    assert preview['by_category']['GOOD'] == 2
    assert preview['by_category']['MAYBE'] == 1


def test_preview_export_custom_categories(export_service, test_session_with_photos):
    """Test export preview with custom categories."""
    session, photos = test_session_with_photos
    
    # Preview only MUST_HAVE
    preview = export_service.preview_export(session.id, ['MUST_HAVE'])
    
    assert preview['total_photos'] == 1
    assert preview['by_category']['MUST_HAVE'] == 1
    assert 'GOOD' not in preview['by_category']


def test_export_photos(export_service, test_session_with_photos, temp_dirs):
    """Test basic photo export."""
    session, photos = test_session_with_photos
    _, export_dir = temp_dirs
    
    # Export with default categories
    stats = export_service.export_photos(
        session_id=session.id,
        output_dir=export_dir,
        categories=['MUST_HAVE', 'GOOD', 'MAYBE']
    )
    
    # Check statistics
    assert stats.total_photos == 4
    assert stats.total_size_bytes > 0
    assert stats.exported_by_category['MUST_HAVE'] == 1
    assert stats.exported_by_category['GOOD'] == 2
    assert stats.exported_by_category['MAYBE'] == 1
    assert stats.duration_seconds > 0
    
    # Check export folder was created
    assert os.path.exists(stats.export_path)
    assert os.path.isdir(stats.export_path)
    
    # Check photos were copied with folder structure
    ceremony_dir = os.path.join(stats.export_path, 'ceremony')
    reception_dir = os.path.join(stats.export_path, 'reception')
    
    assert os.path.exists(ceremony_dir)
    assert os.path.exists(reception_dir)
    
    # Check specific files
    assert os.path.exists(os.path.join(ceremony_dir, 'photo_1.jpg'))
    assert os.path.exists(os.path.join(ceremony_dir, 'photo_2.jpg'))
    assert os.path.exists(os.path.join(ceremony_dir, 'photo_3.jpg'))
    assert os.path.exists(os.path.join(reception_dir, 'photo_5.jpg'))
    
    # DISCARD photo should not be exported
    assert not os.path.exists(os.path.join(reception_dir, 'photo_4.jpg'))


def test_export_creates_manifest(export_service, test_session_with_photos, temp_dirs):
    """Test that export creates manifest.json."""
    session, photos = test_session_with_photos
    _, export_dir = temp_dirs
    
    stats = export_service.export_photos(
        session_id=session.id,
        output_dir=export_dir,
        categories=['MUST_HAVE', 'GOOD', 'MAYBE']
    )
    
    # Check manifest exists
    manifest_path = os.path.join(stats.export_path, 'manifest.json')
    assert os.path.exists(manifest_path)
    
    # Load and verify manifest
    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    
    assert manifest['session_name'] == 'Test Wedding'
    assert manifest['session_id'] == session.id
    assert 'export_date' in manifest
    assert manifest['categories_exported'] == ['MUST_HAVE', 'GOOD', 'MAYBE']
    assert manifest['total_photos'] == 4
    assert manifest['total_size_bytes'] > 0
    assert len(manifest['photos']) == 4
    
    # Check photo entries
    photo_entry = manifest['photos'][0]
    assert 'filename' in photo_entry
    assert 'original_path' in photo_entry
    assert 'export_path' in photo_entry
    assert 'relative_path' in photo_entry
    assert 'category' in photo_entry
    assert 'folder' in photo_entry
    assert 'timestamp' in photo_entry
    assert 'file_size' in photo_entry


def test_export_only_selected_categories(export_service, test_session_with_photos, temp_dirs):
    """Test exporting only specific categories."""
    session, photos = test_session_with_photos
    _, export_dir = temp_dirs
    
    # Export only MUST_HAVE
    stats = export_service.export_photos(
        session_id=session.id,
        output_dir=export_dir,
        categories=['MUST_HAVE']
    )
    
    assert stats.total_photos == 1
    assert stats.exported_by_category['MUST_HAVE'] == 1
    assert 'GOOD' not in stats.exported_by_category


def test_export_with_progress_callback(export_service, test_session_with_photos, temp_dirs):
    """Test export with progress callback."""
    session, photos = test_session_with_photos
    _, export_dir = temp_dirs
    
    progress_updates = []
    
    def progress_callback(current, total, filename):
        progress_updates.append({
            'current': current,
            'total': total,
            'filename': filename
        })
    
    stats = export_service.export_photos(
        session_id=session.id,
        output_dir=export_dir,
        categories=['MUST_HAVE', 'GOOD', 'MAYBE'],
        progress_callback=progress_callback
    )
    
    # Check callback was called for each photo
    assert len(progress_updates) == 4
    assert progress_updates[0]['current'] == 1
    assert progress_updates[0]['total'] == 4
    assert progress_updates[-1]['current'] == 4


def test_export_invalid_session(export_service, temp_dirs):
    """Test export with invalid session ID."""
    _, export_dir = temp_dirs
    
    with pytest.raises(ValueError, match='Session not found'):
        export_service.export_photos(
            session_id='invalid-id',
            output_dir=export_dir
        )


def test_export_no_photos_to_export(export_service, temp_dirs):
    """Test export when no photos match categories."""
    photo_dir, export_dir = temp_dirs
    
    # Initialize database
    init_db()
    
    # Create session with no categorized photos
    session = create_session(
        name="Empty Session",
        photo_dir=photo_dir,
        settings={}
    )
    
    with pytest.raises(ValueError, match='No photos to export'):
        export_service.export_photos(
            session_id=session.id,
            output_dir=export_dir,
            categories=['MUST_HAVE']
        )


def test_export_preserves_file_metadata(export_service, test_session_with_photos, temp_dirs):
    """Test that export preserves file timestamps."""
    session, photos = test_session_with_photos
    _, export_dir = temp_dirs
    
    # Get original file timestamp
    original_path = photos[0].file_path
    original_mtime = os.path.getmtime(original_path)
    
    # Export photos
    stats = export_service.export_photos(
        session_id=session.id,
        output_dir=export_dir,
        categories=['MUST_HAVE', 'GOOD', 'MAYBE']
    )
    
    # Find exported file
    exported_path = os.path.join(stats.export_path, 'ceremony', 'photo_1.jpg')
    exported_mtime = os.path.getmtime(exported_path)
    
    # Timestamps should match (within a small tolerance)
    assert abs(exported_mtime - original_mtime) < 1.0


def test_export_statistics_to_dict(export_service, test_session_with_photos, temp_dirs):
    """Test ExportStatistics to_dict method."""
    session, photos = test_session_with_photos
    _, export_dir = temp_dirs
    
    stats = export_service.export_photos(
        session_id=session.id,
        output_dir=export_dir,
        categories=['MUST_HAVE', 'GOOD']
    )
    
    stats_dict = stats.to_dict()
    
    assert 'total_photos' in stats_dict
    assert 'total_size_bytes' in stats_dict
    assert 'total_size_mb' in stats_dict
    assert 'exported_by_category' in stats_dict
    assert 'export_path' in stats_dict
    assert 'duration_seconds' in stats_dict
    assert isinstance(stats_dict['total_size_mb'], float)


def test_export_folder_naming(export_service, test_session_with_photos, temp_dirs):
    """Test that export folder has proper naming."""
    session, photos = test_session_with_photos
    _, export_dir = temp_dirs
    
    stats = export_service.export_photos(
        session_id=session.id,
        output_dir=export_dir,
        categories=['MUST_HAVE']
    )
    
    # Check folder name includes session name and timestamp
    folder_name = os.path.basename(stats.export_path)
    assert 'Test_Wedding' in folder_name
    assert '_export_' in folder_name
    
    # Check it's in the correct parent directory
    assert os.path.dirname(stats.export_path) == export_dir


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
