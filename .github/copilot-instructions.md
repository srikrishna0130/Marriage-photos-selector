# Copilot Instructions — Wedding Photo Selector

## Project Overview
A full-stack application that helps narrow down a large set of wedding photos (~3,500) to a curated selection (~200–300) using clustering, image quality analysis, and smart sampling.

- **Backend**: Python 3.9+, Flask, SQLite, scikit-learn, OpenCV, Pillow (in `backend/`)
- **Frontend**: React + Vite (JavaScript) (in `frontend/`)
- **Docs**: See `docs/` for architecture, requirements, and implementation phases.

## Repository Layout
```
backend/    Flask API — models/, services/, utils/, tests/, app.py
frontend/   React app — src/components, src/context, src/services, src/tests
docs/       Design docs (00-INDEX.md is the entry point)
start.py    One-command launcher (backend + frontend with interleaved logs)
start.bat   Windows launcher — opens separate windows per service
dev.py      Lightweight dev launcher
```

## Environment
- Target OS: **Windows** (paths use backslashes; `venv\Scripts\activate`).
- Backend runs on port **5000**, frontend on **5173**.
- Python virtualenv lives at `backend/venv/` — never commit it.
- SQLite DB at `backend/wedding_photos.db`, thumbnails in `.thumbnails/` — never commit.

## Setup Commands
```powershell
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

## Running
- Prefer `python start.py` for development.
- Manual: `python backend/app.py` and `npm run dev` (in `frontend/`).

## Testing & Linting
- Backend: `cd backend; pytest`
- Frontend: `cd frontend; npm test`
- Always run the relevant test suite after changes in that area. Do not introduce new test frameworks or linters unless asked.

## Coding Conventions

### Python (backend)
- Follow PEP 8; keep functions small and pure where possible.
- Organize new code by layer: `models/` (DB schema/ORM), `services/` (business logic: clustering, quality, sampling, export), `utils/` (pure helpers), `app.py` (Flask routes only — thin).
- Use type hints for new public functions.
- Keep image processing (OpenCV/Pillow/sklearn) inside `services/`. Do not import heavy ML libs at module load time in `app.py`.
- Long-running analysis (cluster/quality/sample) must run asynchronously with progress updates — follow existing session/progress patterns.
- Use the existing SQLite connection/session helpers; do not open ad-hoc connections.

### JavaScript / React (frontend)
- Functional components with hooks. State management via the existing `src/context/` providers — don't add Redux or other stores.
- API calls go through `src/services/` — components must not call `fetch` directly.
- Preserve existing keyboard shortcuts (`←/→`, `1-4`, `↑/↓`, `C`, `G`, `Space`, `Esc`, `?`). When adding shortcuts, update the help panel and `QUICK_START.md`.
- Keep components in `src/components/` focused; co-locate small subcomponents when only used in one place.

## Domain Concepts (use this vocabulary)
- **Session** — a review project tied to a photo directory.
- **Cluster** — group of photos by timestamp (DBSCAN).
- **Sampled** — the AI-selected ~500-photo subset for review.
- **Category** — user labels: `Keep`, `Maybe`, `Skip`, `Flag` (keys `1`–`4`).
- **Quality score** — 0–100 composite (blur, faces, exposure, etc.).

## Things to Avoid
- Don't commit: `venv/`, `node_modules/`, `dist/`, `__pycache__/`, `.thumbnails/`, `*.db`, `exports/`, user photos.
- Don't hardcode absolute Windows paths (e.g., `C:\Users\srikr\...`) in source — read from session/config.
- Don't block the Flask request thread with image processing; use the existing background job pattern.
- Don't change the database schema without an accompanying migration/notes in `docs/`.
- Don't rewrite the startup scripts (`start.py`, `start.bat`, `dev.py`) unless the task is explicitly about launchers.

## When Adding Features
1. Check `docs/01-REQUIREMENTS.md` and `docs/02-ARCHITECTURE.md` to align with intent.
2. Add/extend service logic in `backend/services/` with unit tests in `backend/tests/`.
3. Expose via a Flask route in `app.py`; add a client method in `frontend/src/services/`.
4. Wire UI in a component under `frontend/src/components/`.
5. Update `README.md` / `QUICK_START.md` only if user-facing behavior changes.

## Commit Style
- Small, focused commits with imperative subject lines (e.g., `Add burst-group deduplication to sampling service`).
