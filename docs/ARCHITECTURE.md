# Architecture

A small full-stack app for tagging large photo libraries.

## Stack
- **Backend:** Python 3.9+, Flask, SQLite, Pillow.
- **Frontend:** React 18 + Vite (JavaScript).
- **Storage:** SQLite database at `backend/data/wedding_photos.db`, thumbnails cached in `.thumbnails/`.

No ML / clustering / analysis pipeline. See `ROADMAP.md` if any of that should come back.

## Layout

```
backend/
├── app.py                    # All Flask routes (~800 lines)
├── models/
│   ├── database.py           # SQLite connection, schema, migrations
│   ├── session.py            # Session CRUD + stats
│   └── photo.py              # Photo CRUD
├── services/
│   ├── photo_scanner.py      # Walk a directory, extract EXIF, insert photos
│   ├── exif_reader.py        # Pillow-based EXIF helper
│   └── thumbnail_generator.py# Pillow thumbnail cache
└── tests/                    # pytest

frontend/
├── src/
│   ├── App.jsx               # Three-view state machine (sessions → folders → photos)
│   ├── context/SessionContext.jsx
│   ├── services/api.js       # axios wrapper around the backend
│   ├── hooks/useKeyboardNav.js
│   └── components/
│       ├── SessionSelector.jsx   # session list + "new session" form
│       ├── FolderBrowser.jsx     # home page: folder grid with per-folder progress
│       ├── PhotoViewer.jsx       # full-screen viewer + category buttons
│       ├── PhotoGrid.jsx         # thumbnail strip
│       ├── CategorySelector.jsx
│       └── TagsDialog.jsx        # JSON / CSV import + export of tags
└── tests/                    # vitest
```

## Data model

Three tables, plus a tiny migration helper.

```sql
sessions          (id, name, photo_dir, status, total_photos,
                   reviewed_count, last_position, created_at, updated_at)
photos            (id, session_id, file_path, filename, folder,
                   timestamp, file_size, width, height, camera_model)
photo_selections  (id, session_id, photo_id, category, reviewed_at, notes,
                   UNIQUE(session_id, photo_id))
```

`category` is one of `YES / NO / MAYBE / BRIDE / GROOM / COMMON` or `NULL`.

## API surface

| Method | Path | Notes |
|---|---|---|
| GET    | `/api/health` | liveness |
| GET    | `/api/sessions` | list sessions |
| POST   | `/api/sessions` | create session (auto-scans in background by default) |
| GET    | `/api/sessions/:id` | session details |
| DELETE | `/api/sessions/:id` | drop session + cascading photos |
| POST   | `/api/sessions/:id/scan` | re-scan the photo dir |
| PUT    | `/api/sessions/:id/position` | persist last viewed photo index |
| GET    | `/api/sessions/:id/folders` | folder list + per-folder progress; multi-select `decision=…` / `side=…` |
| GET    | `/api/sessions/:id/photos` | list photos, optional `folder=…`, multi-select `decision=…` / `side=…` |
| GET    | `/api/sessions/:id/tags?format=json\|csv` | download tags |
| POST   | `/api/sessions/:id/tags/import` | upload tags (multipart) or POST JSON `{tags: […]}` |
| GET    | `/api/photos/:id/thumbnail` | cached JPEG thumb |
| GET    | `/api/photos/:id/full` | full image |
| PUT    | `/api/photos/:id/category` | set / clear category |

## Frontend navigation

```
SessionSelector  ──(pick session)──►  FolderBrowser  ──(pick folder)──►  PhotoViewer
       ▲                                   ▲                                  │
       └──────  "← Sessions"  ─────────────┴──────  "← Back" / Esc  ──────────┘
```

`FolderBrowser` (the home page) shows each source folder with its tagging
progress and category breakdown. The Tags dialog lives in the header and
handles both export (JSON / CSV download) and import (file upload).

### Decision / side filters

The home-page Decision and Tags rows are **multi-select**. Each dimension
(`decision`, `side`) holds a list of values combined with **OR** — e.g.
selecting *Bride* and *Groom* shows photos tagged Bride **or** Groom. The
two dimensions are combined with **AND**. The frontend keeps the filter as
arrays and serialises them to comma-separated query params
(`?decision=YES,MAYBE`); the backend (`_selection_filter_clauses`) turns
each dimension into a parenthesised `IN (…) / IS NULL` group. `UNTAGGED` /
`UNSIDED` map to `IS NULL`.

Filter-chip counts are contextual facets. The Decision row is counted
under the active Tags filter, while the Tags row is counted under the
active Decision filter. A row does not constrain its own counts, so users
can still see and add alternatives; folder progress remains the unfiltered
reviewed/total value.

## Tag file format

JSON (canonical, written by export):

```json
{
  "schema": "wedding-photo-selector.tags.v1",
  "session": { "id": "...", "name": "...", "photo_dir": "..." },
  "exported_at": "2026-05-24T...",
  "count": 273,
  "tags": [
    { "folder": "groom haldi", "filename": "0B1A4191_resize.JPG",
      "category": "YES", "reviewed_at": "..." }
  ]
}
```

CSV (alternative): `folder,filename,category`.

Import matches by `(lower(folder), lower(filename))`. Unknown rows are
reported back; they never abort the import.

## Operational notes

- Photo file paths are stored absolute. If the source folder moves, use
  `remap_photo_paths.py` (or write a similar one-off).
- `init_db` is idempotent and applies tiny in-place migrations (`ALTER
  TABLE … ADD COLUMN`) when older databases are encountered.
- Long-running work (a session scan) is dispatched on a daemon thread
  from the POST `/api/sessions` handler.
- Thumbnails are cached in `.thumbnails/` keyed by file *identity*
  (resolved path + size + mtime), not by hashing the file's bytes. This
  keeps serving a grid/strip cheap — earlier we re-read every original on
  every thumbnail request, which made the viewer stall (~a minute) after
  an idle period once the OS file cache went cold. `/full` images and
  thumbnails are sent with long `max-age` so revisiting a photo after a
  pause is instant; `PhotoViewer` also prefetches the next/previous full
  image so forward navigation doesn't wait on a download.
