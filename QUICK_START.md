# Quick start

## One-time setup

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

cd ..\frontend
npm install
```

(Optional) Create a desktop shortcut: double-click
`create_desktop_shortcut.bat` once.

## Launch

Double-click **`start.bat`** (or the desktop shortcut). Two terminal
windows open — leave them running — and a browser tab opens to
http://localhost:5173 once the frontend is ready.

To stop: close the two terminal windows.

## Daily workflow

1. **Pick a session** on the start screen (or click "New Session" and
   enter a name + photo directory). On a new session the backend scans
   the directory in the background; folders appear shortly.
2. **Home page** — folder browser. Each card shows the folder name,
   how many photos are tagged, and a category breakdown. Click one to
   start reviewing. Decision and Tags filters are multi-select, so you can
   show several decisions or several tags at once.
3. **Photo viewer** — tag with the keyboard:

   | Key       | Action                |
   |-----------|-----------------------|
   | `←` `→`   | Previous / next photo |
   | `Y`       | Yes                   |
   | `N`       | No                    |
   | `M`       | Maybe                 |
   | `B`       | Bride                 |
   | `G`       | Groom                 |
   | `C`       | Common (both sides)   |
   | `X`       | Clear category        |
   | `R`       | Rotate 90°            |
   | `Space`   | Fullscreen            |
   | `T`       | Toggle thumbnail strip |
   | `Esc`     | Back to folder browser |
   | `?`       | Help                  |

   Categories save instantly to the database and to localStorage as a
   fallback.

4. **Back** (`Esc` or the button) returns to the folder browser. Progress
   bars update on return.

5. **Export tags** — click the **📦 Tags** button. Download as JSON
   (canonical) or CSV (`folder,filename,category`). No photo files are
   copied; the file is your selections only.

6. **Import tags** — same dialog. Upload a previously-exported file to
   restore tags. Matches by `folder + filename`. Unmatched rows are
   reported but never abort the import.

## Troubleshooting

| Symptom | Try |
|---|---|
| Browser won't open | Manually go to http://localhost:5173 |
| Both windows close instantly | Re-run `start.bat` from a terminal to see the error |
| `'npm' is not recognized` | `start_frontend.cmd` activates `fnm` automatically; make sure `fnm` itself is on PATH, or add Node to your system PATH |
| `Photo file not found` for every image | The source directory moved. Edit `remap_photo_paths.py` (OLD/NEW prefixes), run it, then refresh the browser |
| Port already in use | `start.bat` aborts with a "ports in use" message — close any existing Wedding Photo Selector windows and retry |

## Locations

- Database: `backend/data/wedding_photos.db`
- Thumbnail cache: `.thumbnails/`
- Exported tag files: wherever your browser saves downloads
