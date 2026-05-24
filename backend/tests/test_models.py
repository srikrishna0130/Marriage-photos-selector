"""
Tests for database models and CRUD operations.
"""

import os
import pytest
import tempfile
from datetime import datetime
from pathlib import Path

from models.database import init_db, get_db, close_db, get_db_stats
from models.session import (
    Session, SessionStatus, create_session, get_session,
    update_session, delete_session, list_sessions, get_session_stats
)
from models.photo import (
    Photo, create_photo, get_photo, update_photo, delete_photo,
    get_photos_by_session, list_photos, get_photo_by_path, bulk_create_photos
)


@pytest.fixture
def test_db():
    """Create a temporary test database."""
    # Create temporary database file
    fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    # Initialize database
    init_db(db_path, force=True)
    
    yield db_path
    
    # Cleanup
    close_db()
    if os.path.exists(db_path):
        os.unlink(db_path)


class TestDatabase:
    """Test database initialization and connection."""
    
    def test_init_db_creates_tables(self, test_db):
        """Test that init_db creates all required tables."""
        conn = get_db(test_db)
        cursor = conn.cursor()
        
        # Check that all tables exist
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
        """)
        tables = {row[0] for row in cursor.fetchall()}
        
        expected_tables = {'sessions', 'photos', 'photo_selections'}
        assert expected_tables.issubset(tables), f"Missing tables: {expected_tables - tables}"

    def test_sessions_table_has_expected_columns(self, test_db):
        """Schema guard: every column read/written by the Session model must exist.

        This prevents drift where the model expects a column (e.g. ``last_position``)
        but ``init_db`` forgets to create it, which only surfaces as a runtime
        ``IndexError: No item with that key`` from sqlite3.Row lookups.
        """
        conn = get_db(test_db)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(sessions)")
        columns = {row[1] for row in cursor.fetchall()}

        expected_columns = {
            'id', 'name', 'photo_dir',
            'created_at', 'updated_at',
            'status',
            'total_photos', 'reviewed_count', 'last_position',
            'settings_json',
        }
        missing = expected_columns - columns
        assert not missing, f"sessions table is missing columns: {missing}"

    def test_photos_table_has_expected_columns(self, test_db):
        """Schema guard for the photos table."""
        conn = get_db(test_db)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(photos)")
        columns = {row[1] for row in cursor.fetchall()}

        expected_columns = {
            'id', 'session_id', 'file_path', 'filename', 'folder',
            'timestamp', 'file_size', 'width', 'height',
            'camera_model',
        }
        missing = expected_columns - columns
        assert not missing, f"photos table is missing columns: {missing}"

    def test_migration_adds_last_position_to_legacy_sessions(self, tmp_path):
        """``init_db`` must transparently migrate older databases that pre-date
        the ``last_position`` column. Simulates an existing DB created by an
        earlier schema and verifies it is upgraded in place."""
        import sqlite3
        db_path = str(tmp_path / "legacy.db")

        # Build a legacy sessions table without `last_position`.
        legacy = sqlite3.connect(db_path)
        legacy.execute("""
            CREATE TABLE sessions (
                id              TEXT PRIMARY KEY,
                name            TEXT NOT NULL,
                photo_dir       TEXT NOT NULL,
                created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                status          TEXT DEFAULT 'created',
                total_photos    INTEGER DEFAULT 0,
                reviewed_count  INTEGER DEFAULT 0,
                settings_json   TEXT
            )
        """)
        legacy.commit()
        legacy.close()

        close_db()
        init_db(db_path)

        conn = get_db(db_path)
        cols = {row[1] for row in conn.execute("PRAGMA table_info(sessions)").fetchall()}
        assert 'last_position' in cols, "init_db should migrate legacy DBs to add last_position"

        close_db()
    
    def test_init_db_creates_indexes(self, test_db):
        """Test that init_db creates the indexes the slim schema needs."""
        conn = get_db(test_db)
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT name FROM sqlite_master
            WHERE type='index' AND name NOT LIKE 'sqlite_%'
            """
        )
        indexes = {row[0] for row in cursor.fetchall()}

        required = {
            'idx_sessions_status',
            'idx_sessions_updated',
            'idx_photos_session',
            'idx_photos_timestamp',
            'idx_photos_folder',
            'idx_photos_path',
            'idx_selections_session',
            'idx_selections_category',
        }
        missing = required - indexes
        assert not missing, f"Missing required indexes: {missing}"
    
    def test_foreign_keys_enabled(self, test_db):
        """Test that foreign keys are enabled."""
        conn = get_db(test_db)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA foreign_keys")
        result = cursor.fetchone()
        
        assert result[0] == 1, "Foreign keys not enabled"
    
    def test_get_db_stats(self, test_db):
        """Test database statistics retrieval."""
        stats = get_db_stats(test_db)
        
        assert 'sessions_count' in stats
        assert 'photos_count' in stats
        assert 'db_size_bytes' in stats
        assert stats['sessions_count'] == 0
        assert stats['photos_count'] == 0


class TestSession:
    """Test Session model CRUD operations."""
    
    def test_create_session(self, test_db):
        """Test creating a new session."""
        session = create_session(
            name="Wedding Photos",
            photo_dir="/path/to/photos",
            settings={"target_sample_count": 500}
        )
        
        assert session.id is not None
        assert session.name == "Wedding Photos"
        assert session.photo_dir == "/path/to/photos"
        assert session.status == SessionStatus.CREATED
        assert session.total_photos == 0
        assert session.reviewed_count == 0
        assert session.last_position == 0
        assert session.settings["target_sample_count"] == 500
        assert isinstance(session.created_at, datetime)
        assert isinstance(session.updated_at, datetime)

    def test_last_position_round_trip(self, test_db):
        """Regression test: ``last_position`` must persist through create →
        update → re-read. Catches schema/model drift end-to-end."""
        session = create_session("Test", "/path")
        assert session.last_position == 0

        updated = update_session(session.id, last_position=42)
        assert updated is not None
        assert updated.last_position == 42

        # Force a fresh read from the database
        reread = get_session(session.id)
        assert reread is not None
        assert reread.last_position == 42

        # Also surfaced via list_sessions / to_dict
        listed = list_sessions()
        assert any(s.id == session.id and s.last_position == 42 for s in listed)
        assert reread.to_dict()['last_position'] == 42
    
    def test_get_session(self, test_db):
        """Test retrieving a session by ID."""
        created = create_session("Test Session", "/path")
        retrieved = get_session(created.id)
        
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.name == created.name
        assert retrieved.photo_dir == created.photo_dir
        assert retrieved.status == created.status
    
    def test_get_session_not_found(self, test_db):
        """Test getting non-existent session returns None."""
        result = get_session("non-existent-id")
        assert result is None
    
    def test_update_session(self, test_db):
        """Test updating session fields."""
        session = create_session("Original Name", "/path")
        
        updated = update_session(
            session.id,
            name="Updated Name",
            status=SessionStatus.ANALYZING,
            total_photos=100,
            reviewed_count=50
        )
        
        assert updated is not None
        assert updated.name == "Updated Name"
        assert updated.status == SessionStatus.ANALYZING
        assert updated.total_photos == 100
        assert updated.reviewed_count == 50
        assert updated.updated_at > session.updated_at
    
    def test_update_session_partial(self, test_db):
        """Test updating only some fields."""
        session = create_session("Test", "/path")
        
        updated = update_session(session.id, name="New Name")
        
        assert updated.name == "New Name"
        assert updated.photo_dir == "/path"
        assert updated.status == SessionStatus.CREATED
    
    def test_update_session_not_found(self, test_db):
        """Test updating non-existent session returns None."""
        result = update_session("non-existent-id", name="Test")
        assert result is None
    
    def test_delete_session(self, test_db):
        """Test deleting a session."""
        session = create_session("Test", "/path")
        
        result = delete_session(session.id)
        assert result is True
        
        # Verify session is deleted
        retrieved = get_session(session.id)
        assert retrieved is None
    
    def test_delete_session_not_found(self, test_db):
        """Test deleting non-existent session returns False."""
        result = delete_session("non-existent-id")
        assert result is False
    
    def test_list_sessions(self, test_db):
        """Test listing all sessions."""
        create_session("Session 1", "/path1")
        create_session("Session 2", "/path2")
        create_session("Session 3", "/path3")
        
        sessions = list_sessions()
        
        assert len(sessions) == 3
        assert all(isinstance(s, Session) for s in sessions)
    
    def test_list_sessions_with_filter(self, test_db):
        """Test listing sessions with status filter."""
        s1 = create_session("Session 1", "/path1")
        s2 = create_session("Session 2", "/path2")
        update_session(s2.id, status=SessionStatus.ANALYZING)
        create_session("Session 3", "/path3")
        
        created_sessions = list_sessions(status=SessionStatus.CREATED)
        analyzing_sessions = list_sessions(status=SessionStatus.ANALYZING)
        
        assert len(created_sessions) == 2
        assert len(analyzing_sessions) == 1
    
    def test_list_sessions_with_pagination(self, test_db):
        """Test listing sessions with limit and offset."""
        for i in range(5):
            create_session(f"Session {i}", f"/path{i}")
        
        page1 = list_sessions(limit=2, offset=0)
        page2 = list_sessions(limit=2, offset=2)
        
        assert len(page1) == 2
        assert len(page2) == 2
        assert page1[0].id != page2[0].id
    
    def test_session_to_dict(self, test_db):
        """Test converting session to dictionary."""
        session = create_session(
            "Test",
            "/path",
            settings={"key": "value"}
        )
        
        data = session.to_dict()
        
        assert data['id'] == session.id
        assert data['name'] == "Test"
        assert data['photo_dir'] == "/path"
        assert data['status'] == "created"
        assert data['settings'] == {"key": "value"}
        assert 'created_at' in data
        assert 'updated_at' in data
    
    def test_get_session_stats(self, test_db):
        """Test getting session statistics."""
        session = create_session("Test", "/path")
        update_session(session.id, total_photos=100, reviewed_count=25)
        
        stats = get_session_stats(session.id)
        
        assert stats is not None
        assert stats['session_id'] == session.id
        assert stats['total_photos'] == 100
        assert stats['reviewed_count'] == 25
        assert 'by_category' in stats


class TestPhoto:
    """Test Photo model CRUD operations."""
    
    @pytest.fixture
    def session(self, test_db):
        """Create a test session."""
        return create_session("Test Session", "/path/to/photos")
    
    def test_create_photo(self, test_db, session):
        """Test creating a new photo."""
        photo = create_photo(
            session_id=session.id,
            file_path="/path/to/photo.jpg",
            filename="photo.jpg",
            folder="wedding",
            timestamp=datetime(2024, 1, 15, 14, 30),
            file_size=2048000,
            width=4000,
            height=3000,
            camera_model="Canon EOS 5D"
        )
        
        assert photo.id is not None
        assert photo.session_id == session.id
        assert photo.file_path == "/path/to/photo.jpg"
        assert photo.filename == "photo.jpg"
        assert photo.folder == "wedding"
        assert photo.timestamp == datetime(2024, 1, 15, 14, 30)
        assert photo.file_size == 2048000
        assert photo.width == 4000
        assert photo.height == 3000
        assert photo.camera_model == "Canon EOS 5D"
    
    def test_create_photo_minimal(self, test_db, session):
        """Test creating photo with minimal required fields."""
        photo = create_photo(
            session_id=session.id,
            file_path="/path/to/photo.jpg",
            filename="photo.jpg"
        )
        
        assert photo.id is not None
        assert photo.folder is None
        assert photo.timestamp is None
        assert photo.file_size is None
    
    def test_get_photo(self, test_db, session):
        """Test retrieving a photo by ID."""
        created = create_photo(
            session_id=session.id,
            file_path="/path/to/photo.jpg",
            filename="photo.jpg"
        )
        
        retrieved = get_photo(created.id)
        
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.file_path == created.file_path
        assert retrieved.filename == created.filename
    
    def test_get_photo_not_found(self, test_db):
        """Test getting non-existent photo returns None."""
        result = get_photo("non-existent-id")
        assert result is None
    
    def test_update_photo(self, test_db, session):
        """Test updating photo fields."""
        photo = create_photo(
            session_id=session.id,
            file_path="/path/to/photo.jpg",
            filename="photo.jpg"
        )
        
        updated = update_photo(
            photo.id,
            folder="reception",
            timestamp=datetime(2024, 1, 15, 18, 0),
            file_size=3000000,
            width=5000,
            height=4000
        )
        
        assert updated is not None
        assert updated.folder == "reception"
        assert updated.timestamp == datetime(2024, 1, 15, 18, 0)
        assert updated.file_size == 3000000
        assert updated.width == 5000
        assert updated.height == 4000
    
    def test_update_photo_not_found(self, test_db):
        """Test updating non-existent photo returns None."""
        result = update_photo("non-existent-id", folder="test")
        assert result is None
    
    def test_delete_photo(self, test_db, session):
        """Test deleting a photo."""
        photo = create_photo(
            session_id=session.id,
            file_path="/path/to/photo.jpg",
            filename="photo.jpg"
        )
        
        result = delete_photo(photo.id)
        assert result is True
        
        # Verify photo is deleted
        retrieved = get_photo(photo.id)
        assert retrieved is None
    
    def test_delete_photo_not_found(self, test_db):
        """Test deleting non-existent photo returns False."""
        result = delete_photo("non-existent-id")
        assert result is False
    
    def test_get_photos_by_session(self, test_db, session):
        """Test getting photos for a session."""
        create_photo(session.id, "/path/1.jpg", "1.jpg")
        create_photo(session.id, "/path/2.jpg", "2.jpg")
        create_photo(session.id, "/path/3.jpg", "3.jpg")
        
        photos = get_photos_by_session(session.id)
        
        assert len(photos) == 3
        assert all(p.session_id == session.id for p in photos)
    
    def test_get_photos_by_session_with_pagination(self, test_db, session):
        """Test getting photos with pagination."""
        for i in range(10):
            create_photo(session.id, f"/path/{i}.jpg", f"{i}.jpg")
        
        page1 = get_photos_by_session(session.id, limit=5, offset=0)
        page2 = get_photos_by_session(session.id, limit=5, offset=5)
        
        assert len(page1) == 5
        assert len(page2) == 5
        assert page1[0].id != page2[0].id
    
    def test_list_photos(self, test_db, session):
        """Test listing all photos."""
        create_photo(session.id, "/path/1.jpg", "1.jpg")
        create_photo(session.id, "/path/2.jpg", "2.jpg")
        
        photos = list_photos()
        
        assert len(photos) == 2
        assert all(isinstance(p, Photo) for p in photos)
    
    def test_get_photo_by_path(self, test_db, session):
        """Test getting photo by session and file path."""
        create_photo(session.id, "/path/photo.jpg", "photo.jpg")
        
        photo = get_photo_by_path(session.id, "/path/photo.jpg")
        
        assert photo is not None
        assert photo.file_path == "/path/photo.jpg"
    
    def test_get_photo_by_path_not_found(self, test_db, session):
        """Test getting non-existent photo by path returns None."""
        result = get_photo_by_path(session.id, "/path/nonexistent.jpg")
        assert result is None
    
    def test_photo_unique_constraint(self, test_db, session):
        """Test that duplicate session_id + file_path is prevented."""
        create_photo(session.id, "/path/photo.jpg", "photo.jpg")
        
        with pytest.raises(Exception):
            create_photo(session.id, "/path/photo.jpg", "photo.jpg")
    
    def test_bulk_create_photos(self, test_db, session):
        """Test bulk creating photos."""
        photos = [
            Photo(
                id=f"photo-{i}",
                session_id=session.id,
                file_path=f"/path/{i}.jpg",
                filename=f"{i}.jpg"
            )
            for i in range(5)
        ]
        
        count = bulk_create_photos(photos)
        
        assert count == 5
        
        retrieved = get_photos_by_session(session.id)
        assert len(retrieved) == 5
    
    def test_photo_to_dict(self, test_db, session):
        """Test converting photo to dictionary."""
        photo = create_photo(
            session_id=session.id,
            file_path="/path/photo.jpg",
            filename="photo.jpg",
            folder="ceremony",
            timestamp=datetime(2024, 1, 15, 14, 30)
        )
        
        data = photo.to_dict()
        
        assert data['id'] == photo.id
        assert data['session_id'] == session.id
        assert data['file_path'] == "/path/photo.jpg"
        assert data['filename'] == "photo.jpg"
        assert data['folder'] == "ceremony"
        assert '2024-01-15' in data['timestamp']


class TestRelationships:
    """Test relationships between models."""
    
    def test_cascade_delete_session(self, test_db):
        """Test that deleting session deletes related photos."""
        session = create_session("Test", "/path")
        create_photo(session.id, "/path/1.jpg", "1.jpg")
        create_photo(session.id, "/path/2.jpg", "2.jpg")
        
        # Delete session
        delete_session(session.id)
        
        # Photos should be deleted
        photos = get_photos_by_session(session.id)
        assert len(photos) == 0
    
    def test_multiple_sessions_photos_isolated(self, test_db):
        """Test that photos from different sessions are isolated."""
        session1 = create_session("Session 1", "/path1")
        session2 = create_session("Session 2", "/path2")
        
        create_photo(session1.id, "/path1/photo.jpg", "photo.jpg")
        create_photo(session2.id, "/path2/photo.jpg", "photo.jpg")
        
        photos1 = get_photos_by_session(session1.id)
        photos2 = get_photos_by_session(session2.id)
        
        assert len(photos1) == 1
        assert len(photos2) == 1
        assert photos1[0].id != photos2[0].id
    
    def test_session_photo_count(self, test_db):
        """Test updating session photo count."""
        session = create_session("Test", "/path")
        
        # Add photos
        for i in range(10):
            create_photo(session.id, f"/path/{i}.jpg", f"{i}.jpg")
        
        # Update session count
        update_session(session.id, total_photos=10)
        
        updated = get_session(session.id)
        assert updated.total_photos == 10
        
        # Verify actual count matches
        photos = get_photos_by_session(session.id)
        assert len(photos) == 10


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
