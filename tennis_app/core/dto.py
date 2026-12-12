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


@dataclass
class MatchPlayerDTO:
    player_id: int
    is_winner: bool
    games_won: int


@dataclass
class MatchDTO:
    external_id: str
    tournament_name: str
    match_date: date
    total_games: int
    games_diff: int
    winner_player_id: int
    players: list[MatchPlayerDTO]


@dataclass
class MatchLinkDTO:
    flashscore_match_id: str
    player1_external_id: str
    player2_external_id: str
    flashscore_match_url: str
