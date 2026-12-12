from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from tennis_app.core.models import Match
from tennis_app.core.dto import MatchLinkDTO


class MatchService:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, dto: MatchLinkDTO):

        existing = await self.session.scalar(
            select(Match).where(
                Match.flashscore_match_id == dto.flashscore_match_id
            )
        )

        if existing:
            return

        match = Match(
            flashscore_match_id=dto.flashscore_match_id,
            flashscore_match_url=dto.flashscore_match_url,
        )

        self.session.add(match)
