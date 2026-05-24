"""End-to-end tests for the slim API: folders, tags export, tags import."""

import csv
import io
import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app import app
from models.database import init_db, get_db, close_db
from models.session import create_session
from models.photo import create_photo
from datetime import datetime


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / 'test.db')
    # Drop any thread-local connection that may have been cached by app.py's
    # module-level init_db() call, then point everything at this fresh DB.
    import models.database as database_module
    close_db()
    monkeypatch.setattr(database_module, 'DEFAULT_DB_PATH', Path(db_path))
    init_db(db_path, force=True)
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c
    close_db()


@pytest.fixture
def session_with_photos(client, tmp_path):
    photo_root = tmp_path / 'photos'
    photo_root.mkdir()
    session = create_session('Test', str(photo_root), {})
    p1 = create_photo(
        session.id,
        str(photo_root / 'bride' / 'a.jpg'),
        'a.jpg',
        folder='bride',
        timestamp=datetime(2026, 1, 1, 10, 0),
    )
    p2 = create_photo(
        session.id,
        str(photo_root / 'bride' / 'b.jpg'),
        'b.jpg',
        folder='bride',
        timestamp=datetime(2026, 1, 1, 10, 5),
    )
    p3 = create_photo(
        session.id,
        str(photo_root / 'groom' / 'c.jpg'),
        'c.jpg',
        folder='groom',
        timestamp=datetime(2026, 1, 1, 11, 0),
    )
    return session, (p1, p2, p3)


def _set_category(client, photo_id, category):
    resp = client.put(
        f'/api/photos/{photo_id}/category',
        json={'category': category},
    )
    assert resp.status_code == 200, resp.data


class TestFoldersEndpoint:
    def test_lists_folders_with_progress(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _set_category(client, p1.id, 'YES')

        resp = client.get(f'/api/sessions/{session.id}/folders')
        assert resp.status_code == 200
        body = resp.get_json()['data']
        assert body['total_photos'] == 3
        assert body['total_reviewed'] == 1
        by_key = {f['key']: f for f in body['folders']}
        assert by_key['bride']['total'] == 2
        assert by_key['bride']['reviewed'] == 1
        assert by_key['bride']['by_category']['YES'] == 1
        assert by_key['groom']['total'] == 1
        assert by_key['groom']['reviewed'] == 0


class TestPhotoFolderFilter:
    def test_filters_by_folder(self, client, session_with_photos):
        session, _ = session_with_photos
        resp = client.get(f'/api/sessions/{session.id}/photos?folder=bride')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert len(photos) == 2
        assert all(p['folder'] == 'bride' for p in photos)


class TestTagsExport:
    def test_exports_json(self, client, session_with_photos):
        session, (p1, _, _) = session_with_photos
        _set_category(client, p1.id, 'YES')

        resp = client.get(f'/api/sessions/{session.id}/tags?format=json')
        assert resp.status_code == 200
        assert resp.headers['Content-Disposition'].startswith('attachment')
        payload = json.loads(resp.data.decode('utf-8'))
        assert payload['schema'] == 'wedding-photo-selector.tags.v1'
        assert payload['count'] == 1
        assert payload['tags'][0] == {
            'folder': 'bride',
            'filename': 'a.jpg',
            'category': 'YES',
            'reviewed_at': payload['tags'][0]['reviewed_at'],
        }

    def test_exports_csv(self, client, session_with_photos):
        session, (p1, p2, _) = session_with_photos
        _set_category(client, p1.id, 'YES')
        _set_category(client, p2.id, 'MAYBE')

        resp = client.get(f'/api/sessions/{session.id}/tags?format=csv')
        assert resp.status_code == 200
        assert 'text/csv' in resp.headers['Content-Type']
        rows = list(csv.reader(io.StringIO(resp.data.decode('utf-8'))))
        assert rows[0] == ['folder', 'filename', 'category']
        assert ['bride', 'a.jpg', 'YES'] in rows
        assert ['bride', 'b.jpg', 'MAYBE'] in rows

    def test_rejects_unknown_format(self, client, session_with_photos):
        session, _ = session_with_photos
        resp = client.get(f'/api/sessions/{session.id}/tags?format=xml')
        assert resp.status_code == 400


class TestTagsImport:
    def test_imports_json(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        payload = {
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'category': 'YES'},
                {'folder': 'bride', 'filename': 'b.jpg', 'category': 'MAYBE'},
                {'folder': 'groom', 'filename': 'c.jpg', 'category': 'NO'},
            ]
        }
        data = json.dumps(payload).encode('utf-8')
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(data), 'tags.json')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200, resp.data
        body = resp.get_json()['data']
        assert body['matched'] == 3
        assert body['unmatched'] == []

        # Round-trip: re-export should now match
        export = client.get(f'/api/sessions/{session.id}/tags?format=json')
        exported = json.loads(export.data.decode('utf-8'))
        assert exported['count'] == 3

    def test_imports_csv_with_bom(self, client, session_with_photos):
        session, _ = session_with_photos
        csv_text = '\ufefffolder,filename,category\nbride,a.jpg,YES\ngroom,c.jpg,NO\n'
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(csv_text.encode('utf-8')), 'tags.csv')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['matched'] == 2

    def test_unmatched_rows_reported(self, client, session_with_photos):
        session, _ = session_with_photos
        payload = json.dumps({
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'category': 'YES'},
                {'folder': 'bride', 'filename': 'ghost.jpg', 'category': 'YES'},
            ]
        }).encode('utf-8')
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(payload), 'tags.json')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['matched'] == 1
        assert len(body['unmatched']) == 1
        assert body['unmatched'][0]['filename'] == 'ghost.jpg'

    def test_invalid_category_rejected_per_row(self, client, session_with_photos):
        session, _ = session_with_photos
        payload = json.dumps({
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'category': 'BOGUS'},
                {'folder': 'bride', 'filename': 'b.jpg', 'category': 'YES'},
            ]
        }).encode('utf-8')
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(payload), 'tags.json')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['matched'] == 1
        assert len(body['invalid']) == 1
        assert 'BOGUS' in body['invalid'][0]['reason']

    def test_empty_category_clears_tag(self, client, session_with_photos):
        session, (p1, _, _) = session_with_photos
        _set_category(client, p1.id, 'YES')
        payload = json.dumps({
            'tags': [{'folder': 'bride', 'filename': 'a.jpg', 'category': ''}]
        }).encode('utf-8')
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(payload), 'tags.json')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['cleared'] == 1
        # Verify the photo's category is now null
        photos = client.get(f'/api/sessions/{session.id}/photos').get_json()['data']['photos']
        match = next(p for p in photos if p['filename'] == 'a.jpg')
        assert match['selection']['category'] is None
