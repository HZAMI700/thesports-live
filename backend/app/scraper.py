from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from playwright.async_api import async_playwright
from scrapling import Adaptor

from app.config import settings
from app.schemas import MatchRecord

logger = logging.getLogger(__name__)

STATUS_MAP = {
    'MatchNotStart': 'upcoming',
    'MatchLive': 'live',
    'MatchIng': 'live',
    'MatchEnded': 'finished',
    'MatchCancel': 'finished',
}

SPORT_PATHS = {
    'football': 'football',
    'basketball': 'basketball',
    'cricket': 'cricket',
}


class SportsTodayScraper:
    def __init__(self) -> None:
        self.headers = {
            'User-Agent': settings.scraper_user_agent,
            'Accept': 'application/json, text/html;q=0.9,*/*;q=0.8',
            'Referer': settings.scraper_base_url,
        }

    async def fetch_category(self, category: str) -> list[MatchRecord]:
        try:
            return await self._fetch_json_first(category)
        except Exception as exc:
            logger.warning('JSON scraping failed for %s: %s. Falling back to Playwright+Scrapling.', category, exc)
            return await self._fetch_html_fallback(category)

    async def _fetch_json_first(self, category: str) -> list[MatchRecord]:
        records: list[MatchRecord] = []

        if category == 'hot':
            data = await self._get_json(self._build_json_url(category))
            payload = data.get('data', {})
            source = payload.get('matchList', [])
            for item in source:
                parsed = self._normalize_json_match(item, category)
                if parsed:
                    records.append(parsed)
            logger.info('Fetched %s %s matches from public JSON endpoint', len(records), category)
            return records

        for sport in SPORT_PATHS:
            data = await self._get_json(self._build_json_url(category, sport))
            payload = data.get('data', {})
            grouped_matches: list[dict[str, Any]] = []
            for group in payload.get('list', []):
                grouped_matches.extend(group.get('matchList', []) if isinstance(group, dict) else [])

            for item in grouped_matches:
                parsed = self._normalize_json_match(item, category)
                if parsed:
                    records.append(parsed)

        logger.info('Fetched %s %s matches from public JSON endpoint across %s sports', len(records), category, len(SPORT_PATHS))
        return records

    def _build_json_url(self, category: str, sport: str = 'football') -> str:
        now = datetime.now(UTC)
        if category == 'hot':
            return f"{settings.scraper_api_base_url}/sport/aggregate-v1?leagueId=0"
        if category == 'live':
            start = self._to_ms(now - timedelta(hours=4))
            end = self._to_ms(now + timedelta(hours=8))
        elif category == 'upcoming':
            start = self._to_ms(now)
            end = self._to_ms(now + timedelta(days=3))
        elif category == 'results':
            start = self._to_ms(now - timedelta(days=3))
            end = self._to_ms(now)
        else:
            raise ValueError(f'Unsupported category: {category}')
        return f"{settings.scraper_api_base_url}/live/match-list-v3?status=0&matchType={sport}&startTime={start}&endTime={end}"

    async def _get_json(self, url: str) -> dict[str, Any]:
        last_error: Exception | None = None
        async with httpx.AsyncClient(timeout=settings.scraper_request_timeout, follow_redirects=True, headers=self.headers) as client:
            for attempt in range(1, settings.scraper_max_retries + 1):
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    return response.json()
                except Exception as exc:
                    last_error = exc
                    logger.warning('Attempt %s/%s failed for %s: %s', attempt, settings.scraper_max_retries, url, exc)
                    await asyncio.sleep(2 ** (attempt - 1))
        raise RuntimeError(f'Unable to fetch {url}') from last_error

    def _normalize_json_match(self, item: dict[str, Any], category: str) -> MatchRecord | None:
        home = item.get('team1') or {}
        away = item.get('team2') or {}
        competition = item.get('league') or item.get('matchRound') or ''
        home_name = (home.get('name') or '').strip()
        away_name = (away.get('name') or '').strip()
        if not home_name or not away_name:
            logger.warning('Skipping invalid JSON match with missing teams: %s', item.get('id'))
            return None

        status = STATUS_MAP.get(item.get('status'), 'upcoming')
        if category == 'live' and status != 'live':
            return None
        if category == 'upcoming' and status != 'upcoming':
            return None
        if category == 'results' and status != 'finished':
            return None

        kickoff = self._parse_ms_timestamp(item.get('startTime'))
        minute = item.get('timeDesc') or self._derive_live_minute(item, kickoff)
        source_url = f"{settings.scraper_base_url}/live?sportType={SPORT_PATHS.get(item.get('type', 'football'), 'football')}"
        return MatchRecord(
            id=str(item.get('id') or self._make_fallback_id(home_name, away_name, kickoff, competition)),
            sport=(item.get('type') or 'football').lower(),
            competition=competition,
            home_team=home_name,
            away_team=away_name,
            home_logo=home.get('avatar'),
            away_logo=away.get('avatar'),
            kickoff_time=kickoff,
            status=status,
            minute=minute,
            home_score=self._safe_int(home.get('score')),
            away_score=self._safe_int(away.get('score')),
            source_url=source_url,
            last_updated=datetime.now(UTC),
        )

    async def _fetch_html_fallback(self, category: str) -> list[MatchRecord]:
        url = self._category_page(category)
        html = await self._render_page(url)
        return self.parse_html_matches(html, category=category, source_url=url)

    async def _render_page(self, url: str) -> str:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(user_agent=settings.scraper_user_agent)
            page = await context.new_page()
            page.set_default_timeout(settings.scraper_page_timeout_ms)
            try:
                await page.goto(url, wait_until='networkidle')
                return await page.content()
            finally:
                await context.close()
                await browser.close()

    def parse_html_matches(self, html: str, category: str, source_url: str) -> list[MatchRecord]:
        if not html.strip():
            logger.warning('Received empty HTML for %s', category)
            return []

        adaptor = Adaptor(text=html)
        cards = adaptor.css('button')
        records: list[MatchRecord] = []
        for index, card in enumerate(cards):
            text = ' '.join(card.get_all_text(strip=True, separator=' ').split())
            teams = card.css('h3') or card.css('p')
            team_names = [getattr(name, 'text', '').strip() for name in teams if getattr(name, 'text', '').strip()]
            if len(team_names) < 2:
                logger.info('Fallback selector missed team names on card %s for %s', index, category)
                continue
            status = 'live' if 'live' in text.lower() else 'finished' if 'finished' in text.lower() or 'full time' in text.lower() else 'upcoming'
            if category == 'live' and status != 'live':
                continue
            if category == 'upcoming' and status != 'upcoming':
                continue
            if category == 'results' and status != 'finished':
                continue
            record = MatchRecord(
                id=self._make_fallback_id(team_names[0], team_names[1], None, source_url + str(index)),
                sport='football',
                competition=self._extract_competition_text(text, team_names),
                home_team=team_names[0],
                away_team=team_names[1],
                home_logo=None,
                away_logo=None,
                kickoff_time=None,
                status=status,
                minute=self._extract_minute(text),
                home_score=None,
                away_score=None,
                source_url=source_url,
                last_updated=datetime.now(UTC),
            )
            records.append(record)
        return records

    def _category_page(self, category: str) -> str:
        if category == 'hot':
            return settings.scraper_base_url
        return f"{settings.scraper_base_url}/live?sportType=football"

    def _extract_competition_text(self, text: str, team_names: list[str] | None = None) -> str:
        cleaned = text
        for team_name in team_names or []:
            cleaned = cleaned.replace(team_name, '').strip()
        parts = [part.strip() for part in cleaned.split() if part.strip()]
        if len(parts) >= 3:
            if parts[1].lower() in {'upcoming', 'finished', 'live'} or parts[0].endswith("'"):
                return ' '.join(parts[2:]) if len(parts) > 2 else 'Unknown competition'
        return cleaned if cleaned else 'Unknown competition'

    def _extract_minute(self, text: str) -> str | None:
        for token in text.split():
            if token.endswith("'") or token.endswith('min'):
                return token
        return None

    def _derive_live_minute(self, item: dict[str, Any], kickoff: datetime | None) -> str | None:
        if STATUS_MAP.get(item.get('status')) != 'live':
            return None
        ft_status = str(item.get('ftStatus') or '').upper()
        if ft_status == 'FOT_HALF_TIME':
            return 'HT'
        if kickoff:
            elapsed = int((datetime.now(UTC) - kickoff).total_seconds() // 60)
            if elapsed > 0:
                return f"{elapsed}'"
        if ft_status.startswith('FOT_'):
            return ft_status.replace('FOT_', '').replace('_', ' ').title()
        return 'Live'

    def _parse_ms_timestamp(self, value: Any) -> datetime | None:
        try:
            if not value:
                return None
            return datetime.fromtimestamp(int(value) / 1000, tz=UTC)
        except Exception:
            return None

    def _safe_int(self, value: Any) -> int | None:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    def _make_fallback_id(self, home: str, away: str, kickoff: datetime | None, competition: str) -> str:
        raw = json.dumps({'home': home, 'away': away, 'kickoff': kickoff.isoformat() if kickoff else '', 'competition': competition}, sort_keys=True)
        return hashlib.sha1(raw.encode('utf-8')).hexdigest()

    def _to_ms(self, value: datetime) -> int:
        return int(value.timestamp() * 1000)
