from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable
from datetime import UTC, datetime

from app.cache import MatchCache
from app.config import settings
from app.repository import list_category, replace_category, search_matches
from app.schemas import MatchListResponse, MatchRecord
from app.scraper import SportsTodayScraper

logger = logging.getLogger(__name__)

CATEGORY_TTLS = {
    'live': settings.scraper_refresh_live_seconds,
    'upcoming': settings.scraper_refresh_upcoming_seconds,
    'results': settings.scraper_refresh_results_seconds,
}


class MatchService:
    def __init__(self, scraper: SportsTodayScraper | None = None, cache: MatchCache | None = None) -> None:
        self.scraper = scraper or SportsTodayScraper()
        self.cache = cache or MatchCache()
        self._locks = {category: asyncio.Lock() for category in CATEGORY_TTLS}

    async def get_matches(self, category: str, force_refresh: bool = False) -> MatchListResponse:
        cache_entry = self.cache.get(category)
        if cache_entry and cache_entry.is_valid and not force_refresh:
            return MatchListResponse(matches=cache_entry.matches, last_updated=cache_entry.last_updated, source=cache_entry.source, count=len(cache_entry.matches))

        async with self._locks[category]:
            cache_entry = self.cache.get(category)
            if cache_entry and cache_entry.is_valid and not force_refresh:
                return MatchListResponse(matches=cache_entry.matches, last_updated=cache_entry.last_updated, source=cache_entry.source, count=len(cache_entry.matches))

            try:
                matches = await self.scraper.fetch_category(category)
                matches = self._dedupe(matches)
                replace_category(category, matches)
                entry = self.cache.set(category, matches, CATEGORY_TTLS[category], 'fresh-scrape')
                return MatchListResponse(matches=matches, last_updated=entry.last_updated, source=entry.source, count=len(matches))
            except Exception as exc:
                logger.exception('Failed to refresh %s data: %s', category, exc)
                db_matches = list_category(category)
                if db_matches:
                    entry = self.cache.set(category, db_matches, CATEGORY_TTLS[category], 'sqlite-fallback')
                    return MatchListResponse(matches=db_matches, last_updated=entry.last_updated, source=entry.source, count=len(db_matches))
                if cache_entry:
                    return MatchListResponse(matches=cache_entry.matches, last_updated=cache_entry.last_updated, source='memory-fallback', count=len(cache_entry.matches))
                raise

    async def refresh_categories(self, categories: Iterable[str] | None = None) -> dict[str, int]:
        categories = list(categories or CATEGORY_TTLS.keys())
        results: dict[str, int] = {}
        for category in categories:
            try:
                response = await self.get_matches(category, force_refresh=True)
                results[category] = response.count
            except Exception as exc:
                logger.exception('Refresh job failed for %s: %s', category, exc)
                results[category] = -1
        return results

    def search(self, **filters) -> list[MatchRecord]:
        return search_matches(**filters)

    def health(self) -> dict[str, int]:
        snapshot = self.cache.snapshot()
        return {
            'live': len(snapshot.get('live').matches) if snapshot.get('live') else 0,
            'upcoming': len(snapshot.get('upcoming').matches) if snapshot.get('upcoming') else 0,
            'results': len(snapshot.get('results').matches) if snapshot.get('results') else 0,
        }

    def _dedupe(self, matches: list[MatchRecord]) -> list[MatchRecord]:
        unique: dict[str, MatchRecord] = {}
        for match in matches:
            if not match.home_team or not match.away_team:
                continue
            unique[match.id] = match.model_copy(update={'last_updated': datetime.now(UTC)})
        return list(unique.values())
