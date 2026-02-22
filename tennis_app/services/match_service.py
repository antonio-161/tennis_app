from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tennis_app.core.models import Match, MatchPlayer
from tennis_app.core.dto import MatchDTO


class MatchService:
    """Сервис для работы с матчами"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, dto: MatchDTO):
        """Сохраняет матч в БД"""

        # Проверяем дубликат по external_id
        existing = await self.session.scalar(
            select(Match).where(Match.flashscore_match_id == dto.external_id)
        )

        if existing:
            return existing

        match = Match(
            flashscore_match_id=dto.external_id,
            tournament_name=dto.tournament_name,
            match_date=dto.match_date,
            total_games=dto.total_games,
            games_diff=dto.games_diff,
            winner_player_id=dto.winner_player_id,
        )

        self.session.add(match)
        await self.session.flush()

        for p in dto.players:
            mp = MatchPlayer(
                match_id=match.id,
                player_id=p.player_id,
                is_winner=p.is_winner,
                games_won=p.games_won,
            )
            self.session.add(mp)

        return match
