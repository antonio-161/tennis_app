from sqlalchemy import select
from tennis_app.core.models import Player, Ranking
from tennis_app.core.dto import RankingItem
from .base_repository import BaseRepository


class RankingService(BaseRepository):
    """Сервис для работы с рейтингами"""

    async def save(self, item: RankingItem):
        """Сохраняет рейтинг в БД"""

        player = await self.session.scalar(
            select(Player).where(
                Player.flashscore_id == item.flashscore_id
            )
        )

        if not player:
            player = Player(
                flashscore_id=item.flashscore_id,
                flashscore_url=item.url,
                name=item.name,
                country=item.country,
            )
            self.session.add(player)
            await self.session.flush()

        existing = await self.session.scalar(
            select(Ranking).where(
                Ranking.player_id == player.id,
                Ranking.date == item.date
            )
        )

        if existing:
            return existing

        ranking = Ranking(
            player_id=player.id,
            date=item.date,
            rank=item.rank,
            points=item.points,
        )

        self.session.add(ranking)
        return ranking
