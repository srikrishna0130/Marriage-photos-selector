"""Tests for the multi-select (OR) decision/side filters on the
``/photos`` and ``/folders`` endpoints.

The home-page filter lets the user pick several values in a dimension
(e.g. "Yes" + "Maybe"); within a dimension those are combined with OR,
and the decision vs side dimensions are combined with AND. Values are
passed as a comma-separated query param (``?decision=YES,MAYBE``).
"""

import sys
from datetime import datetime
from pathlib import Path

import pytest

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
    """Three photos: a.jpg + b.jpg in 'bride', c.jpg in 'groom'."""
    photo_root = tmp_path / 'photos'
    photo_root.mkdir()
    session = create_session('Test', str(photo_root), {})
    p1 = create_photo(session.id, str(photo_root / 'bride' / 'a.jpg'), 'a.jpg',
                      folder='bride', timestamp=datetime(2026, 1, 1, 10, 0))
    p2 = create_photo(session.id, str(photo_root / 'bride' / 'b.jpg'), 'b.jpg',
                      folder='bride', timestamp=datetime(2026, 1, 1, 10, 5))
    p3 = create_photo(session.id, str(photo_root / 'groom' / 'c.jpg'), 'c.jpg',
                      folder='groom', timestamp=datetime(2026, 1, 1, 11, 0))
    return session, (p1, p2, p3)


def _tag(client, photo_id, *, side=None, category=None):
    body = {}
    if side is not None:
        body['side'] = side
    if category is not None:
        body['category'] = category
    resp = client.put(f'/api/photos/{photo_id}/category', json=body)
    assert resp.status_code == 200, resp.data


def _list_filenames(client, session_id, query=''):
    resp = client.get(f'/api/sessions/{session_id}/photos?per_page=100{query}')
    assert resp.status_code == 200, resp.data
    return [p['filename'] for p in resp.get_json()['data']['photos']]


def _folder_matching(client, session_id, query=''):
    resp = client.get(f'/api/sessions/{session_id}/folders{query}')
    assert resp.status_code == 200, resp.data
    return {f['key']: f['matching'] for f in resp.get_json()['data']['folders']}


class TestPhotosDecisionFilter:
    def test_single_decision(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES')
        _tag(client, p2.id, category='MAYBE')
        _tag(client, p3.id, category='NO')

        assert _list_filenames(client, session.id, '&decision=YES') == ['a.jpg']

    def test_two_decisions_are_or_ed(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES')
        _tag(client, p2.id, category='MAYBE')
        _tag(client, p3.id, category='NO')

        # Yes OR Maybe → a.jpg + b.jpg (ordered by timestamp).
        assert _list_filenames(client, session.id, '&decision=YES,MAYBE') == ['a.jpg', 'b.jpg']
        # Yes OR No → a.jpg + c.jpg.
        assert _list_filenames(client, session.id, '&decision=YES,NO') == ['a.jpg', 'c.jpg']
        # All three selected → everything.
        assert _list_filenames(client, session.id, '&decision=YES,MAYBE,NO') == \
            ['a.jpg', 'b.jpg', 'c.jpg']

    def test_untagged_combined_with_a_decision(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES')  # p2, p3 left untagged

        assert _list_filenames(client, session.id, '&decision=UNTAGGED') == ['b.jpg', 'c.jpg']
        # Yes OR Untagged → all three.
        assert _list_filenames(client, session.id, '&decision=YES,UNTAGGED') == \
            ['a.jpg', 'b.jpg', 'c.jpg']

    def test_invalid_decision_value_is_rejected(self, client, session_with_photos):
        session, _ = session_with_photos
        resp = client.get(f'/api/sessions/{session.id}/photos?decision=YES,BOGUS')
        assert resp.status_code == 400


class TestPhotosCrossDimension:
    def test_decision_and_side_are_and_ed(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES', side='BRIDE')
        _tag(client, p2.id, category='YES', side='GROOM')
        _tag(client, p3.id, category='MAYBE', side='BRIDE')

        # (Yes OR Maybe) AND (Bride) → a.jpg (Yes+Bride) and c.jpg (Maybe+Bride).
        assert _list_filenames(client, session.id, '&decision=YES,MAYBE&side=BRIDE') == \
            ['a.jpg', 'c.jpg']

    def test_two_sides_are_or_ed(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, side='BRIDE')
        _tag(client, p2.id, side='GROOM')
        _tag(client, p3.id, side='COMMON')

        assert _list_filenames(client, session.id, '&side=BRIDE,GROOM') == ['a.jpg', 'b.jpg']


class TestFoldersMatchingCount:
    def test_matching_count_reflects_or_filter(self, client, session_with_photos):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES')    # bride
        _tag(client, p2.id, category='MAYBE')  # bride
        _tag(client, p3.id, category='NO')     # groom

        # Yes OR Maybe matches both bride photos, neither groom photo.
        matching = _folder_matching(client, session.id, '?decision=YES,MAYBE')
        assert matching['bride'] == 2
        assert matching['groom'] == 0


class TestContextualFacetCounts:
    @staticmethod
    def _summary(client, session_id, query):
        resp = client.get(f'/api/sessions/{session_id}/folders{query}')
        assert resp.status_code == 200, resp.data
        return resp.get_json()['data']['summary']

    def test_decision_filter_recalculates_tag_counts(
        self, client, session_with_photos
    ):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES', side='BRIDE')
        _tag(client, p2.id, category='YES', side='GROOM')
        _tag(client, p3.id, category='MAYBE', side='BRIDE')

        summary = self._summary(client, session.id, '?decision=YES')

        assert summary['matching'] == 2
        assert summary['by_side'] == {
            'ALL': 2,
            'UNSIDED': 0,
            'BRIDE': 1,
            'GROOM': 1,
            'COMMON': 0,
        }
        # The active row remains unconstrained by itself, so alternatives
        # still show useful counts.
        assert summary['by_decision']['ALL'] == 3
        assert summary['by_decision']['MAYBE'] == 1

    def test_tag_filter_recalculates_decision_counts(
        self, client, session_with_photos
    ):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES', side='BRIDE')
        _tag(client, p2.id, category='YES', side='GROOM')
        _tag(client, p3.id, category='MAYBE', side='BRIDE')

        summary = self._summary(client, session.id, '?side=BRIDE')

        assert summary['matching'] == 2
        assert summary['by_decision'] == {
            'ALL': 2,
            'UNTAGGED': 0,
            'YES': 1,
            'NO': 0,
            'MAYBE': 1,
        }
        assert summary['by_side']['ALL'] == 3
        assert summary['by_side']['GROOM'] == 1

    def test_each_row_uses_only_the_opposite_filter(
        self, client, session_with_photos
    ):
        session, (p1, p2, p3) = session_with_photos
        _tag(client, p1.id, category='YES', side='BRIDE')
        _tag(client, p2.id, category='YES', side='GROOM')
        _tag(client, p3.id, category='MAYBE', side='BRIDE')

        summary = self._summary(
            client, session.id, '?decision=YES&side=BRIDE'
        )

        assert summary['matching'] == 1
        assert summary['by_decision']['YES'] == 1
        assert summary['by_decision']['MAYBE'] == 1
        assert summary['by_side']['BRIDE'] == 1
        assert summary['by_side']['GROOM'] == 1

    def test_empty_values_are_counted_with_the_opposite_filter(
        self, client, session_with_photos
    ):
        session, (p1, p2, _) = session_with_photos
        _tag(client, p1.id, category='YES')
        _tag(client, p2.id, side='BRIDE')

        decision_summary = self._summary(
            client, session.id, '?decision=YES'
        )
        side_summary = self._summary(client, session.id, '?side=BRIDE')

        assert decision_summary['by_side']['UNSIDED'] == 1
        assert side_summary['by_decision']['UNTAGGED'] == 1
