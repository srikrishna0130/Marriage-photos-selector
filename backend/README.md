# Wedding Photo Selector - Backend

Flask-based backend API for the Wedding Photo Selector application.

## Features

- REST API for photo management and selection
- Session management for photo review workflows
- Photo scanning and metadata extraction
- Thumbnail generation and caching
- Quality analysis and smart sampling
- Export functionality for selected photos

## Project Structure

```
backend/
├── app.py                    # Flask app entry point with API routes
├── requirements.txt          # Python dependencies
├── models/                   # Data models and database layer
├── services/                 # Business logic services
├── utils/                    # Utility functions
└── tests/                    # Unit and integration tests
```

## Setup Instructions

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### Installation

1. **Navigate to the backend directory:**
   ```bash
   cd backend
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment:**
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

1. **Start the development server:**
   ```bash
   python app.py
   ```

2. **The server will start on:** `http://localhost:5000`

3. **Test the health endpoint:**
   ```bash
   curl http://localhost:5000/api/health
   ```
   
   Expected response:
   ```json
   {
     "status": "healthy",
     "service": "wedding-photo-selector-backend",
     "version": "1.0.0"
   }
   ```

## Running Tests

```bash
pytest
```

For verbose output:
```bash
pytest -v
```

For coverage report:
```bash
pytest --cov=. --cov-report=html
```

## API Endpoints

### Health Check
- **GET** `/api/health` - Check server status

More endpoints will be added as development progresses.

## Development

### Adding New Dependencies

1. Install the package:
   ```bash
   pip install package-name
   ```

2. Update requirements.txt:
   ```bash
   pip freeze > requirements.txt
   ```

### Code Style

- Follow PEP 8 style guidelines
- Use docstrings for all functions and classes
- Keep functions focused and modular

## Environment Variables

Currently, no environment variables are required. Configuration will be added in future milestones.

## Troubleshooting

### Port Already in Use

If port 5000 is already in use, you can change it in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

### Import Errors

Make sure the virtual environment is activated and all dependencies are installed:
```bash
pip install -r requirements.txt
```

## Next Steps

Refer to `docs/08-IMPLEMENTATION-PHASES.md` for the development roadmap.

Current milestone: **1.1 - Project Setup** ✅
Next milestone: **1.2 - Database & Models**
