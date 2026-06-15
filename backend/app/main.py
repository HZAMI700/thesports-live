from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.logging_config import configure_logging
from app.schemas import HealthResponse, MatchListResponse, RefreshRequest
from app.service import MatchService

configure_logging()
logger = logging.getLogger(__name__)
service = MatchService()
scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.add_job(service.refresh_categories, 'interval', seconds=settings.scraper_refresh_live_seconds, kwargs={'categories': ['live']}, id='refresh-live', replace_existing=True)
    scheduler.add_job(service.refresh_categories, 'interval', seconds=settings.scraper_refresh_upcoming_seconds, kwargs={'categories': ['upcoming']}, id='refresh-upcoming', replace_existing=True)
    scheduler.add_job(service.refresh_categories, 'interval', seconds=settings.scraper_refresh_results_seconds, kwargs={'categories': ['results']}, id='refresh-results', replace_existing=True)
    scheduler.start()
    try:
        await service.refresh_categories(['live', 'upcoming', 'results'])
    except Exception as exc:
        logger.warning('Initial warmup failed: %s', exc)
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*'],
)


def get_service() -> MatchService:
    return service


@app.get('/api/matches/live', response_model=MatchListResponse)
async def live_matches(svc: MatchService = Depends(get_service)):
    return await svc.get_matches('live')


@app.get('/api/matches/upcoming', response_model=MatchListResponse)
async def upcoming_matches(svc: MatchService = Depends(get_service)):
    return await svc.get_matches('upcoming')


@app.get('/api/matches/results', response_model=MatchListResponse)
async def result_matches(svc: MatchService = Depends(get_service)):
    return await svc.get_matches('results')


@app.get('/api/matches/search', response_model=MatchListResponse)
async def search(
    q: str = Query(default=''),
    sport: str | None = None,
    competition: str | None = None,
    team: str | None = None,
    date: str | None = None,
    svc: MatchService = Depends(get_service),
):
    matches = svc.search(q=q, sport=sport, competition=competition, team=team, date=date)
    last_updated = matches[0].last_updated if matches else service.cache.get('live').last_updated if service.cache.get('live') else None
    return MatchListResponse(matches=matches, last_updated=last_updated or datetime.now(UTC), source='search', count=len(matches))


@app.get('/api/health', response_model=HealthResponse)
async def health(svc: MatchService = Depends(get_service)):
    stats = svc.health()
    return HealthResponse(status='ok', database=settings.sports_db_path, live_cached_items=stats['live'], upcoming_cached_items=stats['upcoming'], results_cached_items=stats['results'])


@app.post('/api/admin/refresh')
async def refresh(payload: RefreshRequest, svc: MatchService = Depends(get_service), x_admin_token: str | None = Header(default=None)):
    token = x_admin_token or payload.token
    if token != settings.admin_refresh_token:
        raise HTTPException(status_code=401, detail='Invalid refresh token')
    categories = payload.categories or ['live', 'upcoming', 'results']
    return {'status': 'ok', 'refreshed': await svc.refresh_categories(categories)}
