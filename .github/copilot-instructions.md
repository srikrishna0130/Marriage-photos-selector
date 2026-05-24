# Copilot Instructions — Wedding Photo Selector

## What this app is
A small full-stack tool for tagging photos. Pick a session, browse
folders, walk each folder photo-by-photo, tag with `Yes / No / Maybe`
plus `Bride / Groom / Common`, then export tags to JSON or CSV.

There is **no** clustering, ML, sampling, quality scoring, or similar-
photo detection in the current codebase. All of that was removed; see
`ROADMAP.md` if any of it should come back, and the
`backup/before-cleanup-2026-05-24` branch for the old code.

## Stack
- Backend: Python 3.9+, Flask, SQLite, Pillow (only).
- Frontend: React 18 + Vite (JavaScript).
- Target OS: Windows. Launchers (`start.bat`, `start_backend.cmd`,
  `start_frontend.cmd`) are Windows-only and assume `fnm` for Node.

## Repo layout
```
backend/
  app.py                  – every Flask route (slim, no heavy services)
  models/                 – database.py, session.py, photo.py
  services/               – photo_scanner.py, exif_reader.py, thumbnail_generator.py
  tests/                  – pytest (test_models, test_api_tags, test_photo_scanner, …)
frontend/src/
  App.jsx                 – three-view state machine
  context/SessionContext.jsx
  components/             – SessionSelector, FolderBrowser, PhotoViewer,
                            PhotoGrid, CategorySelector, TagsDialog
  services/api.js         – axios client (sessionAPI / photoAPI / tagsAPI)
  hooks/useKeyboardNav.js
docs/ARCHITECTURE.md      – current architecture + API surface
ROADMAP.md                – future plans and what was deliberately removed
README.md, QUICK_START.md – user-facing docs
```

## Coding conventions
- Python: PEP 8, type hints on new public functions. Keep `app.py` thin
  — business logic goes in `services/` or `models/`. Never block the
  request thread with heavy work; use a daemon thread (see the scan-on-
  create handler).
- React: functional components + hooks. State goes through
  `SessionContext`; do not add Redux or other stores. API calls go
  through `src/services/api.js`; components must not call `fetch` /
  `axios` directly.
- Preserve the keyboard shortcuts: `← →` navigate, `Y N M B G C` tag,
  `X` clear, `R` rotate, `Space` fullscreen, `T` thumbnail strip, `Esc`
  back, `?` help. If you add a shortcut, update the help panel and
  `QUICK_START.md`.

## Domain vocabulary
- **Session** – a tagging project tied to a photo directory.
- **Folder** – a subdirectory under that root. The home page is a folder
  grid with per-folder progress.
- **Category** – the single per-photo tag (`YES / NO / MAYBE / BRIDE /
  GROOM / COMMON` or `NULL`).
- **Tags export / import** – JSON or CSV file with `{folder, filename,
  category}` rows. Matched by lowercased `(folder, filename)`.

## Testing / linting
- Backend: `cd backend; pytest`
- Frontend: `cd frontend; npm test`
- No linters are configured. Don't introduce new ones unless asked.
- After backend changes, run `pytest`. After frontend changes, run
  `npm test`.

## Things to avoid
- Don't commit `venv/`, `node_modules/`, `dist/`, `__pycache__/`,
  `.thumbnails/`, `*.db`, user photos. `.gitignore` already covers them.
- Don't hardcode absolute Windows paths (`C:\Users\srikr\…`) in source;
  read from session / config.
- Don't reintroduce removed dependencies (`scikit-learn`, `opencv-
  python`, `numpy`, `imagehash`) unless you're explicitly reinstating a
  feature from `ROADMAP.md`. The whole point of the cleanup was to keep
  this small.
- Don't change the database schema without an idempotent migration in
  `models/database.py._migrate_schema`.
- Don't rewrite `start.bat` / `start_backend.cmd` / `start_frontend.cmd`
  unless the task is explicitly about launchers.

## When adding features
1. Check `docs/ARCHITECTURE.md` and `ROADMAP.md` to see if it's planned
   work or new.
2. Backend: add logic in `services/` (or a tiny model helper), expose
   via a Flask route in `app.py`, add a test in `backend/tests/`.
3. Frontend: add an API method in `src/services/api.js`, then build the
   component under `src/components/` and wire it through
   `SessionContext` if it needs shared state.
4. Update `README.md` / `QUICK_START.md` only if user-facing behaviour
   changes.
5. If you remove something, add a "what got removed and how to bring it
   back" entry to `ROADMAP.md`.

## Commit style
Small, focused commits, imperative subject lines:
`Add folder filter to photos endpoint`.
