"""End-to-end tests for the slim API: folders, tags export, tags import."""

import csv
import io
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))

from app import app
from models.database import init_db, get_db, close_db
from models.session import create_session
from models.photo import create_photo


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / 'test.db')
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


def _tag(client, photo_id, *, side=None, category=None):
    """Set side and/or category via the API. Asserts success."""
    body = {}
    if side is not None:
        body['side'] = side
    if category is not None:
        body['category'] = category
    resp = client.put(f'/api/photos/{photo_id}/category', json=body)
    assert resp.status_code == 200, resp.data
    return resp.get_json()['data']


class TestPhotoTagRules:
    def test_decision_alone_is_allowed(self, client, session_with_photos):
        """Side and decision are fully independent — a decision can stand on its own."""
        _, (p1, _, _) = session_with_photos
        body = _tag(client, p1.id, category='YES')
        assert body['category'] == 'YES'
        assert body['side'] is None

    def test_side_alone_is_allowed(self, client, session_with_photos):
        _, (p1, _, _) = session_with_photos
        body = _tag(client, p1.id, side='BRIDE')
        assert body['side'] == 'BRIDE'
        assert body['category'] is None

    def test_both_can_be_set_in_either_order(self, client, session_with_photos):
        _, (p1, _, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE')
        body = _tag(client, p1.id, category='YES')
        assert body['side'] == 'BRIDE'
        assert body['category'] == 'YES'

    def test_clearing_side_keeps_decision(self, client, session_with_photos):
        """Clearing one dimension must not touch the other."""
        _, (p1, _, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        resp = client.put(f'/api/photos/{p1.id}/category', json={'side': None})
        assert resp.status_code == 200
        body = resp.get_json()['data']
        assert body['side'] is None
        assert body['category'] == 'YES'

    def test_clearing_both_deletes_selection_row(self, client, session_with_photos):
        _, (p1, _, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        resp = client.put(
            f'/api/photos/{p1.id}/category',
            json={'side': None, 'category': None},
        )
        assert resp.status_code == 200
        photos = client.get(
            f'/api/sessions/{session_with_photos[0].id}/photos?folder=bride'
        ).get_json()['data']['photos']
        target = next(p for p in photos if p['filename'] == 'a.jpg')
        assert target['selection']['side'] is None
        assert target['selection']['category'] is None


class TestFoldersEndpoint:
    def test_lists_folders_with_progress(self, client, session_with_photos):
        session, (p1, _, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')

        resp = client.get(f'/api/sessions/{session.id}/folders')
        assert resp.status_code == 200
        body = resp.get_json()['data']
        assert body['total_photos'] == 3
        assert body['total_reviewed'] == 1

        by_key = {f['key']: f for f in body['folders']}
        assert by_key['bride']['total'] == 2
        assert by_key['bride']['reviewed'] == 1
        # YES is a decision; BRIDE is a side. Both should be counted.
        assert by_key['bride']['by_category']['YES'] == 1
        assert by_key['bride']['by_category']['BRIDE'] == 1
        assert by_key['groom']['total'] == 1
        assert by_key['groom']['reviewed'] == 0


class TestFoldersSync:
    def test_sync_refresh_adds_new_folder_without_losing_existing_progress(self, client, tmp_path):
        root = tmp_path / 'photos-sync'
        bride = root / 'bride'
        bride.mkdir(parents=True)

        Image.new('RGB', (100, 100), color='red').save(bride / 'a.jpg')

        session = create_session('Sync Test', str(root), {})
        scan_resp = client.post(f'/api/sessions/{session.id}/scan')
        assert scan_resp.status_code == 200, scan_resp.data

        photos_resp = client.get(f'/api/sessions/{session.id}/photos?folder=bride&per_page=10')
        photo_id = photos_resp.get_json()['data']['photos'][0]['id']
        _tag(client, photo_id, category='YES')

        candid = root / 'candid wedding photos'
        candid.mkdir()
        Image.new('RGB', (100, 100), color='blue').save(candid / 'b.jpg')

        folders_resp = client.get(f'/api/sessions/{session.id}/folders?sync=1')
        assert folders_resp.status_code == 200, folders_resp.data
        data = folders_resp.get_json()['data']

        by_key = {f['key']: f for f in data['folders']}
        assert 'bride' in by_key
        assert 'candid wedding photos' in by_key
        assert by_key['bride']['reviewed'] == 1
        assert by_key['bride']['by_category']['YES'] == 1
        assert by_key['candid wedding photos']['total'] == 1

    def test_sync_repairs_duplicate_rows_and_keeps_progress(self, client, tmp_path):
        root = tmp_path / 'photos-dup'
        bride = root / 'bride'
        bride.mkdir(parents=True)
        Image.new('RGB', (100, 100), color='red').save(bride / 'a.jpg')

        session = create_session('Duplicate Repair Test', str(root), {})
        p1 = create_photo(
            session.id,
            str(bride / 'a.jpg'),
            'a.jpg',
            folder='bride',
            timestamp=datetime(2026, 1, 1, 10, 0),
        )
        # Simulate a duplicate that can happen with path-format changes.
        create_photo(
            session.id,
            str(bride / 'A.jpg'),
            'a.jpg',
            folder='bride',
            timestamp=datetime(2026, 1, 1, 10, 1),
        )
        _tag(client, p1.id, category='YES')

        pre = client.get(f'/api/sessions/{session.id}/folders')
        pre_folder = pre.get_json()['data']['folders'][0]
        assert pre_folder['total'] == 2
        assert pre_folder['reviewed'] == 1

        synced = client.get(f'/api/sessions/{session.id}/folders?sync=1')
        assert synced.status_code == 200, synced.data
        folder = synced.get_json()['data']['folders'][0]
        assert folder['total'] == 1
        assert folder['reviewed'] == 1
        assert folder['by_category']['YES'] == 1


class TestPhotoFolderFilter:
    def test_filters_by_folder(self, client, session_with_photos):
        session, _ = session_with_photos
        resp = client.get(f'/api/sessions/{session.id}/photos?folder=bride')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert len(photos) == 2
        assert all(p['folder'] == 'bride' for p in photos)


class TestPhotoCategoryFilter:
    def test_filters_by_decision(self, client, session_with_photos):
        session, (p1, p2, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='BRIDE', category='MAYBE')

        resp = client.get(f'/api/sessions/{session.id}/photos?category=YES')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p1.id]

    def test_filters_by_side_via_category_param(self, client, session_with_photos):
        session, (p1, p2, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE')
        _tag(client, p2.id, side='GROOM')

        resp = client.get(f'/api/sessions/{session.id}/photos?category=BRIDE')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p1.id]


class TestFilterParams:
    def test_photos_filters_by_decision_param(self, client, session_with_photos):
        session, (p1, p2, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='GROOM', category='MAYBE')

        resp = client.get(f'/api/sessions/{session.id}/photos?decision=YES')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p1.id]

    def test_photos_filters_by_side_param(self, client, session_with_photos):
        session, (p1, p2, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='GROOM', category='YES')

        resp = client.get(f'/api/sessions/{session.id}/photos?side=BRIDE')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p1.id]

    def test_photos_filters_by_decision_and_side(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='GROOM', category='YES')
        _tag(client, p3.id, side='BRIDE', category='MAYBE')

        resp = client.get(
            f'/api/sessions/{session.id}/photos?decision=YES&side=BRIDE'
        )
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p1.id]

    def test_photos_filters_untagged_decision(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, side='BRIDE')
        _tag(client, p2.id, side='GROOM', category='YES')

        resp = client.get(f'/api/sessions/{session.id}/photos?decision=UNTAGGED')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p1.id, p3.id]

    def test_photos_filters_unsided(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')

        resp = client.get(f'/api/sessions/{session.id}/photos?side=UNSIDED')
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p2.id, p3.id]

    def test_photos_combines_folder_and_decision(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='BRIDE', category='MAYBE')
        _tag(client, p3.id, side='GROOM', category='YES')

        resp = client.get(
            f'/api/sessions/{session.id}/photos?folder=bride&decision=YES'
        )
        assert resp.status_code == 200
        photos = resp.get_json()['data']['photos']
        assert [p['id'] for p in photos] == [p1.id]
        assert all(p['folder'] == 'bride' for p in photos)

    def test_folders_without_filter_matching_equals_total(self, client, session_with_photos):
        session, _ = session_with_photos

        resp = client.get(f'/api/sessions/{session.id}/folders')
        assert resp.status_code == 200
        body = resp.get_json()['data']
        assert body['total_matching'] == body['total_photos']
        assert body['total_matching'] == sum(f['matching'] for f in body['folders'])
        assert all(f['matching'] == f['total'] for f in body['folders'])

    def test_folders_decision_matching_counts_yes(self, client, session_with_photos):
        session, (p1, p2, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='BRIDE', category='MAYBE')

        resp = client.get(f'/api/sessions/{session.id}/folders?decision=YES')
        assert resp.status_code == 200
        body = resp.get_json()['data']
        by_key = {f['key']: f for f in body['folders']}
        assert set(by_key) == {'bride', 'groom'}
        assert (
            by_key['bride']['matching']
            == by_key['bride']['by_category']['YES']
            == 1
        )
        assert (
            by_key['groom']['matching']
            == by_key['groom']['by_category']['YES']
            == 0
        )
        assert body['total_matching'] == 1

    def test_folders_matching_counts_intersection(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='GROOM', category='YES')
        _tag(client, p3.id, side='BRIDE', category='YES')

        resp = client.get(
            f'/api/sessions/{session.id}/folders?decision=YES&side=BRIDE'
        )
        assert resp.status_code == 200
        body = resp.get_json()['data']
        by_key = {f['key']: f for f in body['folders']}
        assert by_key['bride']['matching'] == 1
        assert by_key['groom']['matching'] == 1
        assert body['total_matching'] == 2

    def test_folders_rejects_invalid_decision(self, client, session_with_photos):
        session, _ = session_with_photos

        resp = client.get(f'/api/sessions/{session.id}/folders?decision=BOGUS')
        assert resp.status_code == 400
        body = resp.get_json()
        assert body['error']['code'] == 'VALIDATION_ERROR'


class TestTagsExport:
    def test_exports_json_with_side_and_category(self, client, session_with_photos):
        session, (p1, _, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')

        resp = client.get(f'/api/sessions/{session.id}/tags?format=json')
        assert resp.status_code == 200
        assert resp.headers['Content-Disposition'].startswith('attachment')
        payload = json.loads(resp.data.decode('utf-8'))
        assert payload['schema'] == 'wedding-photo-selector.tags.v2'
        assert payload['count'] == 1
        tag = payload['tags'][0]
        assert tag['folder'] == 'bride'
        assert tag['filename'] == 'a.jpg'
        assert tag['side'] == 'BRIDE'
        assert tag['category'] == 'YES'

    def test_exports_side_only_photo(self, client, session_with_photos):
        session, (p1, _, _) = session_with_photos
        _tag(client, p1.id, side='GROOM')  # no decision

        payload = client.get(f'/api/sessions/{session.id}/tags?format=json').get_json() \
            if False else json.loads(
                client.get(f'/api/sessions/{session.id}/tags?format=json').data
            )
        assert payload['count'] == 1
        assert payload['tags'][0]['side'] == 'GROOM'
        assert payload['tags'][0]['category'] is None

    def test_exports_csv_with_side_column(self, client, session_with_photos):
        session, (p1, p2, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')
        _tag(client, p2.id, side='GROOM')

        resp = client.get(f'/api/sessions/{session.id}/tags?format=csv')
        assert resp.status_code == 200
        rows = list(csv.reader(io.StringIO(resp.data.decode('utf-8'))))
        assert rows[0] == ['folder', 'filename', 'side', 'category']
        assert ['bride', 'a.jpg', 'BRIDE', 'YES'] in rows
        assert ['bride', 'b.jpg', 'GROOM', ''] in rows

    def test_rejects_unknown_format(self, client, session_with_photos):
        session, _ = session_with_photos
        resp = client.get(f'/api/sessions/{session.id}/tags?format=xml')
        assert resp.status_code == 400


class TestTagsImport:
    def test_imports_json_with_side_and_category(self, client, session_with_photos):
        session, _ = session_with_photos
        payload = {
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'side': 'BRIDE', 'category': 'YES'},
                {'folder': 'bride', 'filename': 'b.jpg', 'side': 'BRIDE', 'category': 'MAYBE'},
                {'folder': 'groom', 'filename': 'c.jpg', 'side': 'GROOM'},
            ]
        }
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(json.dumps(payload).encode('utf-8')), 'tags.json')},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 200, resp.data
        body = resp.get_json()['data']
        assert body['matched'] == 3
        assert body['unmatched'] == []

        # Round-trip
        exported = json.loads(
            client.get(f'/api/sessions/{session.id}/tags?format=json').data
        )
        assert exported['count'] == 3

    def test_imports_csv_with_side_column(self, client, session_with_photos):
        session, _ = session_with_photos
        csv_text = (
            '\ufefffolder,filename,side,category\n'
            'bride,a.jpg,BRIDE,YES\n'
            'groom,c.jpg,GROOM,\n'
        )
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(csv_text.encode('utf-8')), 'tags.csv')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['matched'] == 2

    def test_legacy_v1_import_routes_side_values(self, client, session_with_photos):
        """A v1 export only had a single ``category`` column that could carry a
        side. The importer should route side values into ``side``."""
        session, _ = session_with_photos
        payload = json.dumps({
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'category': 'BRIDE'},
            ]
        }).encode('utf-8')
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(payload), 'tags.json')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['matched'] == 1
        # Round-trip — the row should now have a side, not a category.
        exported = json.loads(
            client.get(f'/api/sessions/{session.id}/tags?format=json').data
        )
        assert exported['tags'][0]['side'] == 'BRIDE'
        assert exported['tags'][0]['category'] is None

    def test_decision_without_side_is_accepted(self, client, session_with_photos):
        """Side and decision are independent — a decision-only row is fine."""
        session, _ = session_with_photos
        payload = json.dumps({
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'category': 'YES'},
            ]
        }).encode('utf-8')
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(payload), 'tags.json')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['matched'] == 1
        assert body['invalid'] == []
        # Round-trip: the row should have category=YES, side=None.
        exported = json.loads(
            client.get(f'/api/sessions/{session.id}/tags?format=json').data
        )
        assert exported['tags'][0]['category'] == 'YES'
        assert exported['tags'][0]['side'] is None

    def test_unmatched_rows_reported(self, client, session_with_photos):
        session, _ = session_with_photos
        payload = json.dumps({
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'side': 'BRIDE'},
                {'folder': 'bride', 'filename': 'ghost.jpg', 'side': 'BRIDE'},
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

    def test_invalid_side_rejected(self, client, session_with_photos):
        session, _ = session_with_photos
        payload = json.dumps({
            'tags': [
                {'folder': 'bride', 'filename': 'a.jpg', 'side': 'WITNESS'},
                {'folder': 'bride', 'filename': 'b.jpg', 'side': 'BRIDE'},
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

    def test_empty_row_clears_tag(self, client, session_with_photos):
        session, (p1, _, _) = session_with_photos
        _tag(client, p1.id, side='BRIDE', category='YES')

        payload = json.dumps({
            'tags': [{'folder': 'bride', 'filename': 'a.jpg', 'side': '', 'category': ''}]
        }).encode('utf-8')
        resp = client.post(
            f'/api/sessions/{session.id}/tags/import',
            data={'file': (io.BytesIO(payload), 'tags.json')},
            content_type='multipart/form-data',
        )
        body = resp.get_json()['data']
        assert body['cleared'] == 1

        photos = client.get(
            f'/api/sessions/{session.id}/photos'
        ).get_json()['data']['photos']
        target = next(p for p in photos if p['filename'] == 'a.jpg')
        assert target['selection']['side'] is None
        assert target['selection']['category'] is None
