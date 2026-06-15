from __future__ import annotations

from datetime import datetime

from app.database import get_connection
from app.schemas import MatchRecord


def replace_category(category: str, matches: list[MatchRecord]) -> None:
    with get_connection() as conn:
        conn.execute('DELETE FROM matches WHERE category = ?', (category,))
        conn.executemany(
            '''
            INSERT OR REPLACE INTO matches (
                id, sport, competition, home_team, away_team, home_logo, away_logo,
                kickoff_time, status, minute, home_score, away_score, source_url,
                last_updated, category
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            [
                (
                    match.id,
                    match.sport,
                    match.competition,
                    match.home_team,
                    match.away_team,
                    str(match.home_logo) if match.home_logo else None,
                    str(match.away_logo) if match.away_logo else None,
                    match.kickoff_time.isoformat() if match.kickoff_time else None,
                    match.status,
                    match.minute,
                    match.home_score,
                    match.away_score,
                    match.source_url,
                    match.last_updated.isoformat(),
                    category,
                )
                for match in matches
            ],
        )
        conn.commit()


def list_category(category: str) -> list[MatchRecord]:
    with get_connection() as conn:
        rows = conn.execute('SELECT * FROM matches WHERE category = ? ORDER BY kickoff_time ASC', (category,)).fetchall()
    return [_row_to_match(row) for row in rows]


def search_matches(q: str = '', sport: str | None = None, competition: str | None = None, team: str | None = None, date: str | None = None) -> list[MatchRecord]:
    query = 'SELECT * FROM matches WHERE 1=1'
    params: list[str] = []
    if q:
        query += ' AND (competition LIKE ? OR home_team LIKE ? OR away_team LIKE ? OR sport LIKE ?)'
        like = f'%{q}%'
        params.extend([like, like, like, like])
    if sport:
        query += ' AND sport = ?'
        params.append(sport)
    if competition:
        query += ' AND competition LIKE ?'
        params.append(f'%{competition}%')
    if team:
        query += ' AND (home_team LIKE ? OR away_team LIKE ?)'
        like = f'%{team}%'
        params.extend([like, like])
    if date:
        query += ' AND kickoff_time LIKE ?'
        params.append(f'{date}%')
    query += ' ORDER BY last_updated DESC, kickoff_time ASC LIMIT 200'
    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_match(row) for row in rows]


def _row_to_match(row) -> MatchRecord:
    return MatchRecord(
        id=row['id'],
        sport=row['sport'],
        competition=row['competition'],
        home_team=row['home_team'],
        away_team=row['away_team'],
        home_logo=row['home_logo'],
        away_logo=row['away_logo'],
        kickoff_time=datetime.fromisoformat(row['kickoff_time']) if row['kickoff_time'] else None,
        status=row['status'],
        minute=row['minute'],
        home_score=row['home_score'],
        away_score=row['away_score'],
        source_url=row['source_url'],
        last_updated=datetime.fromisoformat(row['last_updated']),
    )
