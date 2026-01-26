# Wedding Photo Selector - Documentation Index

## Overview
Application to intelligently select 200-300 photos from 3,452 wedding photos using clustering and smart sampling.

## Document Structure

```
docs/
├── 00-INDEX.md                    # This file - documentation overview
├── 01-REQUIREMENTS.md             # User requirements and constraints
├── 02-ARCHITECTURE.md             # System architecture and components
├── 03-DESIGN-DECISIONS.md         # Key design choices with rationale
├── 04-DATA-MODELS.md              # Database schema and data structures
├── 05-API-SPECIFICATION.md        # REST API endpoints
├── 06-ALGORITHMS.md               # Clustering, sampling, quality detection
├── 07-FRONTEND-COMPONENTS.md      # React component hierarchy
├── 08-IMPLEMENTATION-PHASES.md    # Step-by-step build order
└── 09-TESTING-STRATEGY.md         # Test approach and coverage goals
```

## Quick Links

| Document | Purpose | Read When |
|----------|---------|-----------|
| [Requirements](01-REQUIREMENTS.md) | What to build | Starting project |
| [Architecture](02-ARCHITECTURE.md) | How it fits together | Understanding system |
| [Design Decisions](03-DESIGN-DECISIONS.md) | Why choices were made | Making changes |
| [Data Models](04-DATA-MODELS.md) | Database/data structures | Building models |
| [API Specification](05-API-SPECIFICATION.md) | REST endpoints | Building API |
| [Algorithms](06-ALGORITHMS.md) | Clustering/sampling logic | Implementing analysis |
| [Frontend Components](07-FRONTEND-COMPONENTS.md) | React components | Building UI |
| [Implementation Phases](08-IMPLEMENTATION-PHASES.md) | Build order | Starting development |
| [Testing Strategy](09-TESTING-STRATEGY.md) | How to test | Writing tests |

## Project Summary

- **Total Photos:** 3,452 JPG files
- **Target Selection:** 200-300 photos
- **Review Target:** ~500 photos (smart sampling)
- **Tech Stack:** Python Flask + React + SQLite
- **Key Features:** DBSCAN clustering, blur detection, duplicate grouping, session management

## For LLM Implementation

When implementing, read documents in order:
1. Start with `01-REQUIREMENTS.md` for context
2. Reference `02-ARCHITECTURE.md` for structure
3. Use `04-DATA-MODELS.md` and `05-API-SPECIFICATION.md` for backend
4. Use `06-ALGORITHMS.md` for analysis services
5. Use `07-FRONTEND-COMPONENTS.md` for UI
6. Follow `08-IMPLEMENTATION-PHASES.md` for build order
7. Apply `09-TESTING-STRATEGY.md` throughout
