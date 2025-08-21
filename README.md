# UK Restaurants Data Platform

A comprehensive data platform for sourcing, normalizing, and exposing UK restaurant data via API.

## Architecture

- **Backend**: FastAPI with Supabase (PostgreSQL)
- **Hosting**: Railway
- **Storage**: Supabase Postgres + S3 for assets
- **Queue**: Redis (via Railway)
- **Pipeline**: Crawl → Extract → Normalize → Enrich → Dedupe

## Features

- Restaurant data crawling and extraction
- Deduplication with human review workflow
- Public REST API with search and filtering
- Admin API for data management
- Background workers for pipeline processing
- Compliance and takedown management

## Quick Start

1. **Setup Environment**
   ```bash
   cp .env.example .env
   # Fill in your Supabase and Railway credentials
   ```

2. **Install Dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. **Run Development Server**
   ```bash
   uvicorn app.main:app --reload
   ```

4. **Deploy to Railway**
   ```bash
   railway login
   railway up
   ```

## API Documentation

- **Public API**: `/docs` (Swagger UI)
- **Admin API**: `/admin/docs`
- **Health Check**: `/health`

## Project Structure

```
DATA_RESTAURANT/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── models/         # Pydantic models
│   │   ├── services/       # Business logic
│   │   ├── workers/        # Background tasks
│   │   └── utils/          # Utilities
│   ├── scripts/            # Database scripts
│   └── tests/              # Test suite
├── scripts/                # Data import scripts
└── docs/                   # Documentation
```

## Development

- **Database**: Supabase PostgreSQL with the provided schema
- **Testing**: pytest with async support
- **Linting**: black, isort, flake8
- **Type Checking**: mypy

## License

MIT License
