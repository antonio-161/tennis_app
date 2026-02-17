from dataclasses import dataclass
from datetime import date


@dataclass
class RankingItem:
    flashscore_id: str
    name: str
    url: str
    country: str | None
    rank: int
    rank_previous: int | None
    points: int
    date: date
