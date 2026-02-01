# Quick Start Guide

## 🚀 Starting the Application

### Recommended: One-Command Startup
```bash
python start.py
```

**What it does:**
- ✅ Checks if dependencies are installed
- ✅ Starts Flask backend (port 5000)
- ✅ Starts React frontend (port 5173)
- ✅ Opens your browser automatically
- ✅ Monitors both servers
- ✅ Press **Ctrl+C** to stop everything cleanly

### Alternative Methods

**Windows Batch File:**
```bash
start.bat
```
Opens two separate terminal windows (one for backend, one for frontend).

**Quick Dev Mode:**
```bash
python dev.py
```
Lightweight launcher for rapid development cycles.

**Manual (if you prefer full control):**
```bash
# Terminal 1
cd backend
venv\Scripts\activate
python app.py

# Terminal 2
cd frontend
npm run dev
```

---

## 📸 Using the Application

### First Time Setup (One-time only)
1. **Backend:**
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Frontend:**
   ```bash
   cd frontend
   npm install
   ```

### Workflow

1. **Start the app:** `python start.py`
2. **Create a session:**
   - Click "New Session"
   - Enter a name
   - Select your photo directory
   - Click "Create"

3. **Wait for analysis** (~2-3 minutes for 3,452 photos)
   - Progress bar shows current phase
   - Scans → Clusters → Analyzes → Samples
   - Final result: ~500 photos to review

4. **Review photos** using keyboard shortcuts:
   - `←` `→` : Previous/Next photo
   - `1` : Keep (must have)
   - `2` : Maybe (good)
   - `3` : Skip
   - `4` : Flag for review
   - `↑` `↓` : Navigate between clusters
   - `C` : Toggle cluster panel
   - `G` : Toggle grid view
   - `Space` : Fullscreen
   - `?` : Show all shortcuts

5. **Export your selections:**
   - Click "Export" button
   - Select which categories to export
   - Choose destination folder
   - Click "Export Photos"
   - Done! Photos are copied with manifest.json

---

## 🎯 Features

### Automatic Analysis
- **Clustering**: Groups photos by time (~10 clusters)
- **Blur Detection**: Identifies out-of-focus photos
- **Face Detection**: Counts faces in each photo
- **Duplicate Detection**: Groups similar/burst shots
- **Quality Scoring**: 0-100 composite quality score
- **Smart Sampling**: Selects best ~500 photos to review

### Smart UI
- **Cluster Navigation**: Jump between event phases
- **Quality Indicators**: Visual badges for blur, faces, quality
- **Similar Photo Groups**: Compare and choose best from bursts
- **Filter Panel**: Hide blurry, show only faces, quality thresholds
- **Sampled Filter**: Review only the AI-selected photos

---

## ⌨️ Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `←` `→` | Navigate photos |
| `1` | Category: Keep |
| `2` | Category: Maybe |
| `3` | Category: Skip |
| `4` | Category: Flag |
| `↑` `↓` | Navigate clusters |
| `PgUp` `PgDn` | Navigate clusters (alt) |
| `C` | Toggle cluster panel |
| `G` | Toggle grid view |
| `Space` | Fullscreen mode |
| `Esc` | Exit fullscreen |
| `?` | Show help panel |

---

## 🐛 Troubleshooting

### Backend won't start
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend won't start
```bash
cd frontend
npm install
```

### Port already in use
- Backend (5000): Stop any other Flask apps
- Frontend (5173): Stop any other Vite servers
- Or edit port in `backend/app.py` and `frontend/vite.config.js`

### Browser doesn't open
Manually navigate to: http://localhost:5173

---

## 📁 File Locations

- **Database**: `backend/wedding_photos.db`
- **Thumbnails**: `.thumbnails/` (in project root)
- **Exports**: `exports/` (or custom location you choose)
- **Logs**: Console output from servers

---

## 💡 Tips

1. **First session takes time**: Analysis runs automatically on first session
2. **Sampled filter is your friend**: Start by reviewing only the ~500 sampled photos
3. **Use cluster navigation**: Jump between ceremony, reception, etc.
4. **Grid view for overview**: Press `G` to see multiple photos at once
5. **Keyboard is fastest**: Learn the shortcuts for rapid review
6. **Export multiple times**: You can export different category combinations

---

## 🎉 Example Workflow

1. `python start.py` ← Start everything
2. Create "John & Jane Wedding" session
3. Wait 2-3 minutes for analysis ☕
4. Click "Sampled Only" filter (review 500 instead of 3,452)
5. Navigate with `←` `→`, categorize with `1-4`
6. Use `↑` `↓` to jump between ceremony/reception/etc
7. Export "Keep" and "Maybe" categories
8. Share ~200-300 best photos with couple! 📸

---

**Need help?** Check the full documentation in the `docs/` folder!
