from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.config import settings


def ensure_db_dir() -> None:
    Path(settings.sports_db_path).parent.mkdir(parents=True, exist_ok=True)


def init_db() -> None:
    ensure_db_dir()
    with get_connection() as conn:
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS matches (
                id TEXT PRIMARY KEY,
                sport TEXT NOT NULL,
                competition TEXT NOT NULL,
                home_team TEXT NOT NULL,
                away_team TEXT NOT NULL,
                home_logo TEXT,
                away_logo TEXT,
                kickoff_time TEXT,
                status TEXT NOT NULL,
                minute TEXT,
                home_score INTEGER,
                away_score INTEGER,
                source_url TEXT NOT NULL,
                last_updated TEXT NOT NULL,
                category TEXT NOT NULL
            )
            '''
        )
        conn.execute('CREATE INDEX IF NOT EXISTS idx_matches_category ON matches(category)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_matches_search ON matches(sport, competition, home_team, away_team)')
        conn.commit()


@contextmanager
def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.sports_db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
