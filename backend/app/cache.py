from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from app.schemas import MatchRecord


@dataclass
class CacheEntry:
    matches: list[MatchRecord] = field(default_factory=list)
    last_updated: datetime = field(default_factory=lambda: datetime.fromtimestamp(0, tz=timezone.utc))
    ttl_seconds: int = 0
    source: str = 'empty'

    @property
    def is_valid(self) -> bool:
        return datetime.now(timezone.utc) - self.last_updated < timedelta(seconds=self.ttl_seconds)


class MatchCache:
    def __init__(self) -> None:
        self._entries: dict[str, CacheEntry] = {}

    def get(self, category: str) -> CacheEntry | None:
        return self._entries.get(category)

    def set(self, category: str, matches: list[MatchRecord], ttl_seconds: int, source: str) -> CacheEntry:
        entry = CacheEntry(matches=matches, last_updated=datetime.now(timezone.utc), ttl_seconds=ttl_seconds, source=source)
        self._entries[category] = entry
        return entry

    def snapshot(self) -> dict[str, CacheEntry]:
        return dict(self._entries)
