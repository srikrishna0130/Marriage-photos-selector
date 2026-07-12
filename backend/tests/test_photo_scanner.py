"""
Tests for photo scanner service.
"""

import pytest
import tempfile
import os
from pathlib import Path
from datetime import datetime
from PIL import Image

from services.photo_scanner import (
    scan_directory,
    ScanStatistics,
    _find_image_files,
    _process_photo_file,
    compute_file_hash
)
from models.database import init_db, close_db, get_db
from models.photo import get_photos_by_session
from models.session import create_session


@pytest.fixture
def test_db():
    """Create a temporary test database."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    
    # Initialize database
    init_db(db_path, force=True)
    
    yield db_path
    
    # Cleanup
    close_db()
    try:
        os.unlink(db_path)
    except:
        pass


@pytest.fixture
def temp_photo_directory():
    """Create temporary directory with test photos."""
    temp_dir = tempfile.mkdtemp()
    
    # Create subdirectories
    subdir1 = Path(temp_dir) / "wedding"
    subdir2 = Path(temp_dir) / "reception"
    subdir1.mkdir()
    subdir2.mkdir()
    
    # Create test images
    def create_test_image(path, width=100, height=100):
        img = Image.new('RGB', (width, height), color='red')
        exif = img.getexif()
        exif[36867] = "2024:01:15 14:30:45"  # DateTimeOriginal
        img.save(path, exif=exif)
    
    # Create images in root
    create_test_image(Path(temp_dir) / "photo1.jpg")
    create_test_image(Path(temp_dir) / "photo2.JPG")
    
    # Create images in subdirectories
    create_test_image(subdir1 / "photo3.jpg")
    create_test_image(subdir1 / "photo4.jpeg")
    create_test_image(subdir2 / "photo5.jpg")
    
    # Create a non-image file
    (Path(temp_dir) / "readme.txt").write_text("Not an image")
    
    yield temp_dir
    
    # Cleanup
    import shutil
    try:
        shutil.rmtree(temp_dir)
    except:
        pass


def test_scan_statistics():
    """Test ScanStatistics class."""
    stats = ScanStatistics()
    
    assert stats.total_found == 0
    assert stats.total_processed == 0
    assert stats.total_skipped == 0
    assert stats.total_errors == 0
    assert stats.start_time is not None
    assert stats.end_time is None
    
    stats.total_found = 10
    stats.total_processed = 8
    stats.total_errors = 2
    stats.finish()
    
    assert stats.end_time is not None
    assert stats.duration_seconds() > 0
    
    result_dict = stats.to_dict()
    assert result_dict['total_found'] == 10
    assert result_dict['total_processed'] == 8
    assert result_dict['total_errors'] == 2


def test_find_image_files_recursive(temp_photo_directory):
    """Test finding image files recursively."""
    files = _find_image_files(Path(temp_photo_directory), recursive=True)
    
    # Should find 5 image files (2 in root, 2 in wedding, 1 in reception)
    assert len(files) == 5
    
    # Check file names
    filenames = [f.name.lower() for f in files]
    assert 'photo1.jpg' in filenames
    assert 'photo2.jpg' in filenames
    assert 'photo3.jpg' in filenames
    assert 'photo4.jpeg' in filenames
    assert 'photo5.jpg' in filenames


def test_find_image_files_non_recursive(temp_photo_directory):
    """Test finding image files non-recursively."""
    files = _find_image_files(Path(temp_photo_directory), recursive=False)
    
    # Should only find 2 files in root directory
    assert len(files) == 2


def test_process_photo_file(temp_photo_directory):
    """Test processing a single photo file."""
    session_id = "test-session-123"
    photo_path = Path(temp_photo_directory) / "photo1.jpg"
    
    photo = _process_photo_file(session_id, photo_path)
    
    assert photo is not None
    assert photo.session_id == session_id
    assert photo.filename == "photo1.jpg"
    assert photo.file_path == str(photo_path.absolute())
    assert photo.timestamp is not None
    assert photo.file_size > 0
    assert photo.width == 100
    assert photo.height == 100


def test_process_photo_file_unsupported(temp_photo_directory):
    """Test processing unsupported file type."""
    session_id = "test-session-123"
    txt_path = Path(temp_photo_directory) / "readme.txt"
    
    photo = _process_photo_file(session_id, txt_path)
    
    assert photo is None


def test_scan_directory_recursive(test_db, temp_photo_directory):
    """Test scanning directory recursively."""
    # Use the test database
    get_db(test_db)
    
    # Create a session first
    session = create_session(
        name="Test Session",
        photo_dir=temp_photo_directory
    )
    session_id = session.id
    
    stats = scan_directory(
        session_id=session_id,
        directory_path=temp_photo_directory,
        recursive=True,
        progress_interval=2
    )
    
    assert stats.total_found == 5
    assert stats.total_processed == 5
    assert stats.total_skipped == 0
    assert stats.total_errors == 0
    assert stats.duration_seconds() >= 0
    
    # Verify photos were inserted into database
    photos = get_photos_by_session(session_id)
    assert len(photos) == 5
    
    # Verify photo attributes
    for photo in photos:
        assert photo.session_id == session_id
        assert photo.timestamp is not None
        assert photo.file_size > 0


def test_scan_directory_non_recursive(test_db, temp_photo_directory):
    """Test scanning directory non-recursively."""
    get_db(test_db)
    
    # Create a session first
    session = create_session(
        name="Test Session Non-Recursive",
        photo_dir=temp_photo_directory
    )
    session_id = session.id
    
    stats = scan_directory(
        session_id=session_id,
        directory_path=temp_photo_directory,
        recursive=False,
        progress_interval=10
    )
    
    assert stats.total_found == 2
    assert stats.total_processed == 2
    
    # Verify only root photos were scanned
    photos = get_photos_by_session(session_id)
    assert len(photos) == 2


def test_scan_directory_invalid_path(test_db):
    """Test scanning non-existent directory."""
    get_db(test_db)
    
    with pytest.raises(ValueError, match="Directory does not exist"):
        scan_directory(
            session_id="test-session",
            directory_path="/nonexistent/directory"
        )


def test_scan_directory_empty(test_db):
    """Test scanning empty directory."""
    get_db(test_db)
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        stats = scan_directory(
            session_id="test-session",
            directory_path=temp_dir,
            recursive=True
        )
        
        assert stats.total_found == 0
        assert stats.total_processed == 0
    finally:
        os.rmdir(temp_dir)


def test_compute_file_hash(temp_photo_directory):
    """Test computing file hash."""
    photo_path = str(Path(temp_photo_directory) / "photo1.jpg")
    
    # Test MD5
    hash_md5 = compute_file_hash(photo_path, algorithm='md5')
    assert len(hash_md5) == 32  # MD5 is 32 hex chars
    
    # Test SHA256
    hash_sha256 = compute_file_hash(photo_path, algorithm='sha256')
    assert len(hash_sha256) == 64  # SHA256 is 64 hex chars
    
    # Hash should be consistent
    hash_md5_2 = compute_file_hash(photo_path, algorithm='md5')
    assert hash_md5 == hash_md5_2


def test_compute_file_hash_invalid_algorithm():
    """Test computing hash with invalid algorithm."""
    with pytest.raises(ValueError, match="Unsupported hash algorithm"):
        compute_file_hash("dummy.jpg", algorithm='invalid')


def test_scan_with_folder_tracking(test_db, temp_photo_directory):
    """Test that folder names are correctly tracked."""
    get_db(test_db)
    
    # Create a session first
    session = create_session(
        name="Test Session Folder Tracking",
        photo_dir=temp_photo_directory
    )
    session_id = session.id
    
    scan_directory(
        session_id=session_id,
        directory_path=temp_photo_directory,
        recursive=True
    )
    
    photos = get_photos_by_session(session_id)
    
    # Check that folders are correctly assigned
    folders = {photo.folder for photo in photos}
    assert "wedding" in folders
    assert "reception" in folders
    
    # Root directory photos should have the temp dir name as folder
    root_folder = Path(temp_photo_directory).name
    assert root_folder in folders


def test_rescan_without_new_files_is_idempotent(test_db, temp_photo_directory):
    """Rescanning the same folder should not duplicate photo rows."""
    get_db(test_db)
    session = create_session(
        name="Test Session Idempotent Rescan",
        photo_dir=temp_photo_directory
    )

    first = scan_directory(session_id=session.id, directory_path=temp_photo_directory, recursive=True)
    second = scan_directory(session_id=session.id, directory_path=temp_photo_directory, recursive=True)

    assert first.total_processed == 5
    assert second.total_processed == 0
    assert len(get_photos_by_session(session.id)) == 5


def test_rescan_picks_up_new_folder_without_touching_existing_progress(test_db, temp_photo_directory):
    """Adding a new subfolder should be reflected by an additive rescan."""
    get_db(test_db)
    session = create_session(
        name="Test Session New Folder Rescan",
        photo_dir=temp_photo_directory
    )

    scan_directory(session_id=session.id, directory_path=temp_photo_directory, recursive=True)

    new_folder = Path(temp_photo_directory) / "candid wedding photos"
    new_folder.mkdir()
    img = Image.new('RGB', (120, 80), color='blue')
    img.save(new_folder / "photo6.jpg")

    rescan = scan_directory(session_id=session.id, directory_path=temp_photo_directory, recursive=True)
    photos = get_photos_by_session(session.id)

    assert rescan.total_processed == 1
    assert len(photos) == 6
    assert "candid wedding photos" in {photo.folder for photo in photos}
