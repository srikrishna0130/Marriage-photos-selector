"""
Database connection and initialization utilities for SQLite.
"""

import sqlite3
import os
from pathlib import Path
from typing import Optional
from contextlib import contextmanager
import threading


# Default database path
DEFAULT_DB_PATH = Path(__file__).parent.parent / "data" / "wedding_photos.db"

# Thread-local storage for database connections
_thread_local = threading.local()


def get_db(db_path: Optional[str] = None) -> sqlite3.Connection:
    """
    Get or create a database connection for the current thread.
    
    This ensures thread-safety by creating separate connections per thread.
    
    Args:
        db_path: Path to database file. If None, uses default path.
        
    Returns:
        sqlite3.Connection: Database connection with row factory set.
    """
    # Check if this thread already has a connection
    if not hasattr(_thread_local, 'connection') or _thread_local.connection is None:
        if db_path is None:
            db_path = str(DEFAULT_DB_PATH)
        
        # Ensure data directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        # Create thread-specific connection
        _thread_local.connection = sqlite3.connect(
            db_path,
            check_same_thread=False  # Allow connection to be used across threads
        )
        _thread_local.connection.row_factory = sqlite3.Row
        _thread_local.connection.execute("PRAGMA foreign_keys = ON")
    
    return _thread_local.connection


def close_db():
    """Close the current thread's database connection."""
    if hasattr(_thread_local, 'connection') and _thread_local.connection is not None:
        _thread_local.connection.close()
        _thread_local.connection = None
        _db_connection = None


@contextmanager
def db_transaction(db_path: Optional[str] = None):
    """
    Context manager for database transactions.
    
    Automatically commits on success or rolls back on error.
    
    Usage:
        with db_transaction() as conn:
            conn.execute("INSERT INTO ...")
    """
    conn = get_db(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def init_db(db_path: Optional[str] = None, force: bool = False):
    """
    Initialize the database with schema.
    
    Args:
        db_path: Path to database file. If None, uses default path.
        force: If True, drops existing tables first.
    """
    conn = get_db(db_path)
    cursor = conn.cursor()
    
    if force:
        # Drop tables in reverse dependency order
        cursor.execute("DROP TABLE IF EXISTS photo_selections")
        cursor.execute("DROP TABLE IF EXISTS photo_analysis")
        cursor.execute("DROP TABLE IF EXISTS photos")
        cursor.execute("DROP TABLE IF EXISTS clusters")
        cursor.execute("DROP TABLE IF EXISTS sessions")
    
    # Create sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id              TEXT PRIMARY KEY,
            name            TEXT NOT NULL,
            photo_dir       TEXT NOT NULL,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            status          TEXT DEFAULT 'created',
            total_photos    INTEGER DEFAULT 0,
            reviewed_count  INTEGER DEFAULT 0,
            last_position   INTEGER DEFAULT 0,
            settings_json   TEXT
        )
    """)
    
    # Create indexes for sessions
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_sessions_status 
        ON sessions(status)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_sessions_updated 
        ON sessions(updated_at DESC)
    """)
    
    # Create photos table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS photos (
            id              TEXT PRIMARY KEY,
            session_id      TEXT NOT NULL,
            file_path       TEXT NOT NULL,
            filename        TEXT NOT NULL,
            folder          TEXT,
            timestamp       DATETIME,
            file_size       INTEGER,
            width           INTEGER,
            height          INTEGER,
            camera_model    TEXT,
            cluster_id      TEXT,
            
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (cluster_id) REFERENCES clusters(id)
        )
    """)
    
    # Create indexes for photos
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_photos_session 
        ON photos(session_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_photos_cluster 
        ON photos(cluster_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_photos_timestamp 
        ON photos(timestamp)
    """)
    
    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_photos_path 
        ON photos(session_id, file_path)
    """)
    
    # Create photo_analysis table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS photo_analysis (
            id              TEXT PRIMARY KEY,
            photo_id        TEXT NOT NULL UNIQUE,
            blur_score      REAL,
            is_blurry       BOOLEAN DEFAULT FALSE,
            face_count      INTEGER DEFAULT 0,
            quality_score   REAL,
            perceptual_hash TEXT,
            similar_group_id TEXT,
            
            FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE
        )
    """)
    
    # Create indexes for photo_analysis
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_analysis_photo 
        ON photo_analysis(photo_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_analysis_quality 
        ON photo_analysis(quality_score DESC)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_analysis_similar 
        ON photo_analysis(similar_group_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_analysis_blurry 
        ON photo_analysis(is_blurry)
    """)
    
    # Create clusters table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clusters (
            id              TEXT PRIMARY KEY,
            session_id      TEXT NOT NULL,
            name            TEXT,
            auto_name       TEXT,
            start_time      DATETIME,
            end_time        DATETIME,
            photo_count     INTEGER DEFAULT 0,
            sampled_count   INTEGER DEFAULT 0,
            importance_score REAL DEFAULT 0,
            folder_source   TEXT,
            
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
        )
    """)
    
    # Create indexes for clusters
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_clusters_session 
        ON clusters(session_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_clusters_time 
        ON clusters(start_time)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_clusters_importance 
        ON clusters(importance_score DESC)
    """)
    
    # Create photo_selections table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS photo_selections (
            id              TEXT PRIMARY KEY,
            session_id      TEXT NOT NULL,
            photo_id        TEXT NOT NULL,
            category        TEXT,
            is_sampled      BOOLEAN DEFAULT FALSE,
            reviewed_at     DATETIME,
            notes           TEXT,
            
            FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
            FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE,
            UNIQUE(session_id, photo_id)
        )
    """)
    
    # Create indexes for photo_selections
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_selections_session 
        ON photo_selections(session_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_selections_category 
        ON photo_selections(category)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_selections_sampled 
        ON photo_selections(is_sampled)
    """)
    
    # Lightweight migrations for older databases
    _migrate_schema(conn)

    conn.commit()


def _migrate_schema(conn: sqlite3.Connection) -> None:
    """Apply lightweight, idempotent schema migrations for older databases."""
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(sessions)")
    session_cols = {row[1] for row in cursor.fetchall()}
    if "last_position" not in session_cols:
        cursor.execute(
            "ALTER TABLE sessions ADD COLUMN last_position INTEGER DEFAULT 0"
        )


def get_db_stats(db_path: Optional[str] = None) -> dict:
    """
    Get database statistics.
    
    Returns:
        dict: Statistics including table row counts and database size.
    """
    conn = get_db(db_path)
    cursor = conn.cursor()
    
    stats = {}
    
    # Get row counts for each table
    tables = ['sessions', 'photos', 'photo_analysis', 'clusters', 'photo_selections']
    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        stats[f"{table}_count"] = cursor.fetchone()[0]
    
    # Get database file size
    if db_path is None:
        db_path = str(DEFAULT_DB_PATH)
    
    if os.path.exists(db_path):
        stats['db_size_bytes'] = os.path.getsize(db_path)
    else:
        stats['db_size_bytes'] = 0
    
    return stats
