# Wedding Photo Selector - Frontend

React frontend for the Wedding Photo Selector application, built with Vite.

## Features

- Fast photo browsing with thumbnail support
- Keyboard-driven navigation for efficient review
- Category assignment (Keep, Maybe, Discard, Unseen)
- Session management and auto-save
- Photo export functionality

## Technology Stack

- **React 18** - UI framework
- **Vite** - Build tool and dev server
- **Axios** - HTTP client for API communication
- **Vitest** - Testing framework
- **React Testing Library** - Component testing

## Prerequisites

- Node.js 16+ and npm
- Backend server running on http://localhost:5000

## Setup Instructions

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Start development server:**
   ```bash
   npm run dev
   ```
   
   The app will be available at http://localhost:5173

3. **Run tests:**
   ```bash
   npm test
   ```

4. **Build for production:**
   ```bash
   npm run build
   ```

## Project Structure

```
frontend/
├── src/
│   ├── components/      # React components
│   ├── context/         # React context providers
│   ├── services/        # API service layer
│   ├── tests/           # Test files and setup
│   ├── App.jsx          # Root component
│   ├── App.css          # App styles
│   ├── main.jsx         # Entry point
│   └── index.css        # Global styles
├── public/              # Static assets
├── index.html           # HTML template
├── vite.config.js       # Vite configuration
└── package.json         # Dependencies
```

## Development

The Vite dev server includes:
- Hot Module Replacement (HMR) for instant updates
- Proxy configuration for API requests to backend
- Source maps for debugging

## Testing

Run tests with:
```bash
npm test              # Run tests in watch mode
npm test -- --run     # Run tests once
npm test -- --coverage # Run with coverage report
```

## API Integration

The frontend communicates with the Flask backend API at `http://localhost:5000/api`.

API requests are proxied through the Vite dev server to avoid CORS issues during development.

## Next Steps

See `docs/08-IMPLEMENTATION-PHASES.md` for detailed implementation roadmap.

Current milestone: **1.1 - Project Setup** ✅
