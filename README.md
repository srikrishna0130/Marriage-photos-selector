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

1. **Start Backend** (Terminal 1)
   ```bash
   cd backend
   venv\Scripts\activate
   python app.py
   ```
   Backend runs on http://localhost:5000

2. **Start Frontend** (Terminal 2)
   ```bash
   cd frontend
   npm run dev
   ```
   Frontend runs on http://localhost:5173

3. **Open Browser**
   Navigate to http://localhost:5173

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
