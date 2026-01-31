"""
Export service for copying selected photos to output folder.
Maintains original folder structure and generates manifest.json.
"""

import os
import json
import shutil
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass

from models.database import get_db
from models.session import get_session
from models.photo import get_photo

logger = logging.getLogger(__name__)


@dataclass
class ExportStatistics:
    """Statistics from export operation."""
    total_photos: int
    total_size_bytes: int
    exported_by_category: Dict[str, int]
    export_path: str
    duration_seconds: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict."""
        return {
            'total_photos': self.total_photos,
            'total_size_bytes': self.total_size_bytes,
            'total_size_mb': round(self.total_size_bytes / (1024 * 1024), 2),
            'exported_by_category': self.exported_by_category,
            'export_path': self.export_path,
            'duration_seconds': round(self.duration_seconds, 2)
        }


class ExportService:
    """Service for exporting selected photos."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def export_photos(
        self,
        session_id: str,
        output_dir: str,
        categories: Optional[List[str]] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> ExportStatistics:
        """
        Export selected photos to output directory.
        
        Args:
            session_id: Session UUID
            output_dir: Base output directory path
            categories: List of categories to export (None = all non-null categories)
            progress_callback: Optional callback(current, total, filename)
            
        Returns:
            ExportStatistics: Export statistics
            
        Raises:
            ValueError: If session not found or no photos to export
            IOError: If export fails
        """
        start_time = datetime.now()
        
        # Validate session
        session = get_session(session_id)
        if session is None:
            raise ValueError(f"Session not found: {session_id}")
        
        # Default categories: all except DISCARD
        if categories is None:
            categories = ['MUST_HAVE', 'GOOD', 'MAYBE']
        
        # Get photos to export
        photos_to_export = self._get_photos_to_export(session_id, categories)
        
        if not photos_to_export:
            raise ValueError("No photos to export with selected categories")
        
        # Create timestamped export folder
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        session_name = session.name.replace(' ', '_').replace('/', '_').replace('\\', '_')
        export_folder_name = f"{session_name}_export_{timestamp}"
        export_path = os.path.join(output_dir, export_folder_name)
        
        os.makedirs(export_path, exist_ok=True)
        self.logger.info(f"Created export folder: {export_path}")
        
        # Export photos
        total_photos = len(photos_to_export)
        total_size = 0
        exported_by_category = {}
        manifest_data = []
        
        for idx, photo_info in enumerate(photos_to_export, 1):
            try:
                # Call progress callback
                if progress_callback:
                    progress_callback(idx, total_photos, photo_info['filename'])
                
                # Copy photo with folder structure
                dest_path = self._copy_photo_with_structure(
                    photo_info['file_path'],
                    photo_info['folder'],
                    session.photo_dir,
                    export_path
                )
                
                # Track statistics
                file_size = os.path.getsize(photo_info['file_path'])
                total_size += file_size
                
                category = photo_info['category']
                exported_by_category[category] = exported_by_category.get(category, 0) + 1
                
                # Add to manifest
                manifest_data.append({
                    'filename': photo_info['filename'],
                    'original_path': photo_info['file_path'],
                    'export_path': str(dest_path),
                    'relative_path': os.path.relpath(dest_path, export_path),
                    'category': category,
                    'folder': photo_info['folder'],
                    'timestamp': photo_info['timestamp'],
                    'file_size': file_size,
                    'notes': photo_info.get('notes')
                })
                
                self.logger.debug(f"Exported {idx}/{total_photos}: {photo_info['filename']}")
                
            except Exception as e:
                self.logger.error(f"Error exporting photo {photo_info['filename']}: {e}")
                # Continue with other photos
        
        # Generate manifest.json
        manifest_path = os.path.join(export_path, 'manifest.json')
        manifest = {
            'session_name': session.name,
            'session_id': session_id,
            'export_date': datetime.now().isoformat(),
            'categories_exported': categories,
            'total_photos': len(manifest_data),
            'total_size_bytes': total_size,
            'photos': manifest_data
        }
        
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Generated manifest: {manifest_path}")
        
        # Calculate duration
        duration = (datetime.now() - start_time).total_seconds()
        
        # Create statistics
        stats = ExportStatistics(
            total_photos=len(manifest_data),
            total_size_bytes=total_size,
            exported_by_category=exported_by_category,
            export_path=export_path,
            duration_seconds=duration
        )
        
        self.logger.info(
            f"Export complete: {stats.total_photos} photos, "
            f"{stats.total_size_bytes / (1024*1024):.2f} MB in {duration:.2f}s"
        )
        
        return stats
    
    def _get_photos_to_export(
        self,
        session_id: str,
        categories: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Get photos to export based on categories.
        
        Args:
            session_id: Session UUID
            categories: List of categories to include
            
        Returns:
            List of photo dictionaries with metadata
        """
        conn = get_db()
        cursor = conn.cursor()
        
        # Build query with category filter
        placeholders = ','.join('?' * len(categories))
        query = f"""
            SELECT 
                p.id, p.file_path, p.filename, p.folder, p.timestamp,
                ps.category, ps.notes
            FROM photos p
            INNER JOIN photo_selections ps ON p.id = ps.photo_id
            WHERE p.session_id = ?
              AND ps.category IN ({placeholders})
            ORDER BY p.folder, p.timestamp, p.filename
        """
        
        cursor.execute(query, [session_id] + categories)
        rows = cursor.fetchall()
        
        photos = []
        for row in rows:
            photos.append({
                'id': row['id'],
                'file_path': row['file_path'],
                'filename': row['filename'],
                'folder': row['folder'],
                'timestamp': row['timestamp'],
                'category': row['category'],
                'notes': row['notes']
            })
        
        return photos
    
    def _copy_photo_with_structure(
        self,
        source_path: str,
        folder: Optional[str],
        base_photo_dir: str,
        export_path: str
    ) -> Path:
        """
        Copy photo maintaining folder structure.
        
        Args:
            source_path: Source file path
            folder: Relative folder path
            base_photo_dir: Base photo directory
            export_path: Export destination path
            
        Returns:
            Path: Destination file path
        """
        # Calculate relative path from base directory
        source_path_obj = Path(source_path)
        base_photo_dir_obj = Path(base_photo_dir)
        
        try:
            relative_path = source_path_obj.relative_to(base_photo_dir_obj)
        except ValueError:
            # If not relative, use just the filename with folder
            if folder:
                relative_path = Path(folder) / source_path_obj.name
            else:
                relative_path = source_path_obj.name
        
        # Create destination path
        dest_path = Path(export_path) / relative_path
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy file
        shutil.copy2(source_path, dest_path)
        
        return dest_path
    
    def preview_export(
        self,
        session_id: str,
        categories: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Preview what would be exported without actually copying files.
        
        Args:
            session_id: Session UUID
            categories: List of categories to export
            
        Returns:
            Dictionary with preview information
        """
        # Default categories
        if categories is None:
            categories = ['MUST_HAVE', 'GOOD', 'MAYBE']
        
        # Get photos
        photos = self._get_photos_to_export(session_id, categories)
        
        # Calculate statistics
        total_size = 0
        by_category = {}
        
        for photo in photos:
            if os.path.exists(photo['file_path']):
                total_size += os.path.getsize(photo['file_path'])
            
            category = photo['category']
            by_category[category] = by_category.get(category, 0) + 1
        
        return {
            'total_photos': len(photos),
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'by_category': by_category,
            'categories': categories
        }


# Singleton instance
_export_service = None


def get_export_service() -> ExportService:
    """Get singleton export service instance."""
    global _export_service
    if _export_service is None:
        _export_service = ExportService()
    return _export_service
