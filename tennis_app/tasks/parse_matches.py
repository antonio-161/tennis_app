import asyncio
from sqlalchemy import select

from tennis_app.core.browser import BrowserManager
from tennis_app.core.db import AsyncSessionLocal
from tennis_app.core.models import Player
from tennis_app.services.match_service import MatchService
from tennis_app.core.dto import MatchDTO, MatchPlayerDTO

MAX_CONCURRENT_PLAYERS = 5


async def parse_player(context, player_row, semaphore):

    async with semaphore:

        player_id = player_row.id
        url = player_row.flashscore_url

        page = await context.new_page()

        try:
            print(f">>> Parsing player {player_id}")

            await page.goto(url, wait_until="domcontentloaded")

            await page.wait_for_function("""
                () => window.cjs
                && window.cjs.initialFeeds
                && window.cjs.initialFeeds.results_s
            """)

            raw_matches = await page.evaluate(
                "() => window.cjs.initialFeeds.results_s.data"
            )

            parsed_dtos = transform_raw_matches(
                raw_matches,
                player_id
            )

            async with AsyncSessionLocal() as session:
                service = MatchService(session)

                for dto in parsed_dtos:
                    await service.save(dto)

                await session.commit()

        except Exception as e:
            print(f"Error parsing player {player_id}: {e}")

        finally:
            await page.close()


def transform_raw_matches(raw_data, player_id) -> list[MatchDTO]:

    """
    Здесь ты парсишь flashscore feed
    и превращаешь его в MatchDTO.
    """

    matches = []

    for raw in raw_data:

        # ⛔ Здесь твоя логика извлечения данных
        external_id = raw["id"]
        match_date = raw["date"]

        p1_id = raw["p1_id"]
        p2_id = raw["p2_id"]

        p1_games = raw["p1_games"]
        p2_games = raw["p2_games"]

        total_games = p1_games + p2_games
        games_diff = abs(p1_games - p2_games)

        winner_id = p1_id if p1_games > p2_games else p2_id

        dto = MatchDTO(
            external_id=external_id,
            tournament_name=raw["tournament"],
            match_date=match_date,
            total_games=total_games,
            games_diff=games_diff,
            winner_player_id=winner_id,
            players=[
                MatchPlayerDTO(
                    player_id=p1_id,
                    is_winner=p1_id == winner_id,
                    games_won=p1_games
                ),
                MatchPlayerDTO(
                    player_id=p2_id,
                    is_winner=p2_id == winner_id,
                    games_won=p2_games
                ),
            ]
        )

        matches.append(dto)

    return matches


async def run():

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_PLAYERS)

    bm = BrowserManager(headless=True)
    browser = await bm.start()
    context = await browser.new_context()

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Player.id, Player.flashscore_url)
        )
        players = result.all()

    tasks = [
        parse_player(context, player, semaphore)
        for player in players
    ]

    await asyncio.gather(*tasks)

    await bm.stop()

    print("DONE")


if __name__ == "__main__":
    asyncio.run(run())
