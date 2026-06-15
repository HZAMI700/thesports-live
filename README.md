# TheSports Live Scraper

Production-ready full-stack sports dashboard that scrapes only publicly visible match metadata from `https://thesports.today`.

## What it collects
- Matches and fixtures
- Teams and competitions
- Kickoff time
- Live score and status
- Match page links
- Team logos when publicly visible

## What it does **not** collect
- No video stream URLs
- No embedded stream sources
- No bypassing protections or authenticated endpoints

## Site inspection notes
The project inspects the following public surfaces on `thesports.today`:
- Home page: `https://thesports.today/` for hot matches/upcoming content
- Matches page: `https://thesports.today/live?sportType=football`
- Public JSON endpoints observed in the browser:
  - `/wefeed-h5api-bff/sport/aggregate-v1?leagueId=0`
  - `/wefeed-h5api-bff/live/match-list-v3?...`
  - `/wefeed-h5api-bff/live/match-list-v5?leagueId=0`
  - `/wefeed-h5api-bff/live/league-tab`

The backend uses the public JSON endpoints first because they are lighter and more stable. If they fail, it falls back to Playwright-rendered HTML plus Scrapling selectors.

## Architecture
- **Backend:** FastAPI + httpx + Playwright + Scrapling + SQLite + APScheduler
- **Frontend:** React + Vite, dark responsive sports UI
- **Storage:** SQLite stores the latest valid records for resilience
- **Caching:**
  - Live: 30s
  - Upcoming: 5m
  - Results: 10m

## Project structure
```text
backend/
  app/
    main.py
    scraper.py
    service.py
    repository.py
    database.py
    schemas.py
    config.py
    cache.py
  tests/
frontend/
Dockerfile.backend
Dockerfile.frontend
docker-compose.yml
.env.example
```

## Backend setup
```bash
cd backend
pip install -r requirements.txt
playwright install chromium
uvicorn app.main:app --reload
```

If `pip` is unavailable in your environment, use:
```bash
python -m ensurepip --upgrade
python -m pip install -r requirements.txt
```

## Frontend setup
```bash
cd frontend
npm install
npm run dev
```

To point the frontend to a custom backend:
```bash
VITE_API_BASE_URL=http://localhost:8000 npm run dev
```

## API routes
- `GET /api/matches/live`
- `GET /api/matches/upcoming`
- `GET /api/matches/results`
- `GET /api/matches/search?q=`
- `GET /api/health`
- `POST /api/admin/refresh`

Admin refresh example:
```bash
curl -X POST http://localhost:8000/api/admin/refresh \
  -H 'Content-Type: application/json' \
  -d '{"token":"change-me","categories":["live"]}'
```

## How the scraper works
1. Detect public browser JSON endpoints and call them directly with conservative headers.
2. Normalize only allowed public fields into one schema.
3. Ignore all stream-related fields even if they appear in upstream JSON.
4. Validate missing team names and skip malformed entries.
5. Retry failed requests with exponential backoff.
6. If JSON fails, render the public page headlessly with Playwright.
7. Parse fallback HTML using Scrapling with selector fallbacks.
8. Persist latest valid data to SQLite.
9. Serve cached/SQLite data if live scraping temporarily fails.

## Refresh intervals
Configured from environment variables:
- `SCRAPER_REFRESH_LIVE_SECONDS=30`
- `SCRAPER_REFRESH_UPCOMING_SECONDS=300`
- `SCRAPER_REFRESH_RESULTS_SECONDS=600`

Change them in `.env` and restart the backend.

## Tests
```bash
cd backend
pytest -q
```

Covered tests:
- parser unit test with saved HTML fixture
- API test for `/api/matches/live`
- empty HTML safety test

## Docker deployment
1. Copy `.env.example` to `.env`
2. Update `ADMIN_REFRESH_TOKEN`
3. Run:
```bash
docker compose up --build
```

Frontend: `http://localhost:3000`
Backend: `http://localhost:8000`

## Legal note
This project is designed to use only publicly visible match metadata and public unauthenticated JSON calls already exposed by the source website. It intentionally excludes stream scraping, stream URL exposure, login bypassing, and anti-bot circumvention.
