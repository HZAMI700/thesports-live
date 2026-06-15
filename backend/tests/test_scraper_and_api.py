import pytest
from datetime import UTC, datetime
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import MatchListResponse, MatchRecord
from app.service import MatchService
from app.scraper import SportsTodayScraper


@pytest.fixture
def scraper():
    return SportsTodayScraper()


@pytest.fixture
def sample_html():
    with open('tests/fixtures/matches_sample.html', 'r', encoding='utf-8') as handle:
        return handle.read()


def test_html_parser_extracts_upcoming_match(scraper, sample_html):
    matches = scraper.parse_html_matches(sample_html, category='upcoming', source_url='https://thesports.today/live?sportType=football')
    assert len(matches) == 1
    assert matches[0].home_team == 'Alpha FC'
    assert matches[0].away_team == 'Beta United'
    assert matches[0].competition == 'Premier League Round 1'


def test_empty_html_does_not_crash(scraper):
    assert scraper.parse_html_matches('', category='results', source_url='https://thesports.today/live?sportType=football') == []


def test_matching_status_is_live(scraper):
    item = {
        'id': 'abc',
        'type': 'football',
        'league': 'FIFA World Cup',
        'status': 'MatchIng',
        'ftStatus': 'FOT_FIRST_HALF',
        'startTime': str(int(datetime.now(UTC).timestamp() * 1000) - 10 * 60 * 1000),
        'team1': {'name': 'Netherlands', 'score': '0', 'avatar': 'https://example.com/home.png'},
        'team2': {'name': 'Japan', 'score': '0', 'avatar': 'https://example.com/away.png'},
    }
    match = scraper._normalize_json_match(item, category='live')
    assert match is not None
    assert match.status == 'live'
    assert match.minute is not None


class FakeService(MatchService):
    async def get_matches(self, category: str, force_refresh: bool = False):
        match = MatchRecord(
            id='1',
            sport='football',
            competition='Premier League',
            home_team='Alpha FC',
            away_team='Beta United',
            home_logo=None,
            away_logo=None,
            kickoff_time=None,
            status='live',
            minute="12'",
            home_score=1,
            away_score=0,
            source_url='https://thesports.today/live?sportType=football',
            last_updated=datetime.now(UTC),
        )
        return MatchListResponse(matches=[match], last_updated=match.last_updated, source='test', count=1)

    def health(self):
        return {'live': 1, 'upcoming': 0, 'results': 0}


def test_live_matches_endpoint():
    from app.main import get_service

    app.dependency_overrides[get_service] = lambda: FakeService()
    client = TestClient(app)
    response = client.get('/api/matches/live')
    app.dependency_overrides.clear()

    assert response.status_code == 200
    payload = response.json()
    assert payload['count'] == 1
    assert payload['matches'][0]['home_team'] == 'Alpha FC'
