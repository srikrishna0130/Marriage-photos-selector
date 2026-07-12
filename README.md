# Wedding Photo Selector

A small full-stack app for tagging large photo libraries (think: 3,000+
photos from a wedding). It scans your photo directory, lets you walk
through the photos folder-by-folder, and tag each one as **Yes / No /
Maybe** plus **Bride / Groom / Common**. Tags export to a tiny JSON or
CSV file you can move between machines or share with a co-reviewer.

There is no clustering, ML, or analysis pipeline in this build — see
`ROADMAP.md` for what used to be here.

## Stack

- **Backend:** Python 3.9+, Flask, SQLite, Pillow.
- **Frontend:** React 18 + Vite.
- **Persistence:** SQLite at `backend/data/wedding_photos.db`,
  thumbnails cached under `.thumbnails/`.

## Setup (Windows)

```powershell
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Frontend
cd ..\frontend
npm install
```

## Run

Two options:

| Command | What it does |
|---|---|
| Double-click `start.bat` | Spawns backend + frontend windows, waits until both are ready, opens the browser. The desktop shortcut points at this. |
| Manual | `python backend\app.py` in one shell, `npm run dev` in `frontend\` in another. |

Backend listens on **:5000**, frontend on **:5173**.

The first time you create a session it scans the photo directory in the
background. Reopen the session as soon as scanning finishes and folders
will show up on the home page.

## Usage

1. **Pick or create a session** — point it at a photo directory.
2. **Folder browser ("home page")** — each source folder is one card with
   its tagging progress. The Decision and Tags filter rows are multi-select:
   choices within a row are combined with OR, and the two rows with AND.
3. **Tag photos** — keyboard-first:

   | Key       | Action                |
   |-----------|-----------------------|
   | `←` `→`   | Previous / next photo |
   | `Y` `N` `M` | Yes / No / Maybe    |
   | `B` `G` `C` | Bride / Groom / Common |
   | `X`       | Clear category        |
   | `R`       | Rotate 90°            |
   | `Space`   | Fullscreen            |
   | `T`       | Toggle thumbnail strip |
   | `Esc`     | Back to folder browser |
   | `?`       | Show shortcut help    |

4. **Export tags** from the header `📦` button. Downloads a JSON or CSV.
5. **Import tags** in the same dialog to merge tags from another machine
   (matched by `folder + filename`).

## Tests

```powershell
# Backend
cd backend
venv\Scripts\activate
pytest

# Frontend
cd ..\frontend
npm test
```

## Project layout

See `docs/ARCHITECTURE.md` for the slim architecture overview and the
full API surface.

## Future plans

See `ROADMAP.md`.
