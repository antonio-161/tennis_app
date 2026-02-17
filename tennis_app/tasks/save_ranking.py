from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tennis_app.core.models import Player, Ranking
from tennis_app.tasks.dto import RankingItem


async def save_ranking_item(session: AsyncSession, item: RankingItem):
    # Ищем игрока
    player = await session.scalar(
        select(Player).where(Player.flashscore_id == item.flashscore_id)
    )

    if not player:
        player = Player(
            flashscore_id=item.flashscore_id,
            flashscore_url=item.url,
            name=item.name,
            country=item.country,
        )
        session.add(player)
        await session.flush()  # получаем player.id

    # Проверяем, есть ли рейтинг за эту дату
    existing = await session.scalar(
        select(Ranking).where(
            Ranking.player_id == player.id,
            Ranking.date == item.date
        )
    )

    if existing:
        return  # уже есть — пропускаем

    # Добавляем новую запись
    ranking = Ranking(
        player_id=player.id,
        date=item.date,
        rank=item.rank,
        points=item.points,
    )
    session.add(ranking)
