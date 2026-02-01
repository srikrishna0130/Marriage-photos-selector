# Wedding Photo Selector

An intelligent photo selection application that helps review and select 200-300 photos from 3,452 wedding photos using clustering, quality analysis, and smart sampling.

## Features

- **Smart Clustering**: Automatically groups photos by timestamp using DBSCAN algorithm
- **Quality Analysis**: Detects blur, faces, and similar photos
- **Smart Sampling**: Reduces review from 3,452 to ~500 representative photos
- **Fast Navigation**: Keyboard shortcuts for rapid photo review
- **Session Management**: Save progress and resume anytime
- **Batch Export**: Export selected photos to a folder

## Tech Stack

- **Backend**: Python Flask + SQLite
- **Frontend**: React + Vite
- **Analysis**: scikit-learn, OpenCV, Pillow

## Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- Git

### Installation

1. **Clone the repository**
   ```bash
   cd "C:\Users\srikr\Documents\projects\Marriage photos selector"
   ```

2. **Setup Backend**
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Setup Frontend**
   ```bash
   cd frontend
   npm install
   ```

### Running the Application

**Option 1: One-Command Startup with Logs** ⭐
```bash
python start.py
```
This will:
- ✅ Check dependencies
- ✅ Start both backend and frontend
- ✅ Open browser automatically
- ✅ **Show all logs in the console (interleaved)**
- ✅ Handle graceful shutdown with Ctrl+C

**Option 2: Windows Batch File (Separate Log Windows)** 
```bash
start.bat
```
Best for viewing logs separately:
- Opens two terminal windows (one for backend, one for frontend)
- Each window shows its own logs clearly
- Close windows to stop servers

**Option 3: Quick Dev Start (Separate Windows)**
```bash
python dev.py
```
Lightweight script that opens servers in separate windows.

**Option 4: Manual Start (Full Control)**
```bash
# Terminal 1 - Backend
cd backend
venv\Scripts\activate
python app.py

# Terminal 2 - Frontend  
cd frontend
npm run dev
```

Then open http://localhost:5173

**💡 Tip:** Use `start.bat` if you want clean, separate logs for each server!

## Development

### Running Tests

**Backend:**
```bash
cd backend
pytest
```

**Frontend:**
```bash
cd frontend
npm test
```

### Project Structure

```
Marriage photos selector/
├── backend/              # Flask API
│   ├── models/          # Database models
│   ├── services/        # Business logic
│   ├── utils/           # Utilities
│   └── tests/           # Backend tests
├── frontend/            # React UI
│   ├── src/
│   │   ├── components/  # React components
│   │   ├── context/     # State management
│   │   ├── services/    # API client
│   │   └── tests/       # Frontend tests
│   └── public/          # Static assets
└── docs/                # Comprehensive documentation
```

## Documentation

See the `docs/` folder for detailed documentation:

- [00-INDEX.md](docs/00-INDEX.md) - Documentation overview
- [01-REQUIREMENTS.md](docs/01-REQUIREMENTS.md) - Requirements and constraints
- [02-ARCHITECTURE.md](docs/02-ARCHITECTURE.md) - System architecture
- [08-IMPLEMENTATION-PHASES.md](docs/08-IMPLEMENTATION-PHASES.md) - Build roadmap

## Keyboard Shortcuts

- `←` `→` - Navigate photos
- `1-4` - Set category (Keep, Maybe, Skip, Flag)
- `Space` - Toggle fullscreen
- `Escape` - Exit fullscreen

## License

MIT License

## Status

🚧 **In Development** - Phase 1: Foundation & MVP
