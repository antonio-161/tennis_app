import asyncio
from sqlalchemy import select

from tennis_app.core.browser import BrowserManager
from tennis_app.core.db import AsyncSessionLocal
from tennis_app.core.models import Player
from tennis_app.services.match_service import MatchService
from tennis_app.core.dto import MatchDTO, MatchPlayerDTO

MAX_CONCURRENT_PLAYERS = 5
RETRY_DELAY = 3


async def parse_player(context, player_row, semaphore):
    """Парсит матчи игрока и сохраняет их в БД"""

    async with semaphore:

        player_id = player_row.id
        url = player_row.flashscore_url
        name = player_row.name

        print(f">>> {name}")

        attempt = 0

        while True:
            attempt += 1
            page = await context.new_page()

            try:
                print(f"🔄 Попытка {attempt} загрузить страницу {name}")

                await page.goto(
                    url, wait_until="domcontentloaded", timeout=30000
                )

                # Ждём инициализации фида
                await page.wait_for_function("""
                    () => window.cjs
                    && window.cjs.initialFeeds
                    && window.cjs.initialFeeds.results_s
                """, timeout=15000)

                # Если дошли сюда — retry больше не нужен
                print(f"✅ Успешно загружено: {name}")
                break

            except Exception as e:
                print(f"⚠ Ошибка загрузки {name}: {str(e)[:80]}")
                print(f"⏳ Жду {RETRY_DELAY} сек и пробую снова...")
                await page.close()
                await asyncio.sleep(RETRY_DELAY)
                continue

        # --- Если мы здесь — страница успешно загружена ---
        all_feeds = []

        try:
            initial = await page.evaluate(
                "() => window.cjs.initialFeeds.results_s.data"
            )
            all_feeds.append(initial)

            # Основной цикл подгрузки
            while True:
                button = page.locator(".action-navigation-arrow-down")

                if not await button.is_visible():
                    break

                await button.scroll_into_view_if_needed()
                await asyncio.sleep(0.2)

                try:
                    await button.wait_for(state="visible", timeout=5000)
                except Exception:
                    break

                prev_count = await page.locator(".event__match").count()

                try:
                    async with page.expect_response(
                        lambda r: "flashscore.ninja" in
                        r.url and "/feed/pr_" in r.url,
                        timeout=8000
                    ) as resp:
                        await button.click()
                except asyncio.TimeoutError:
                    await button.click()
                    await asyncio.sleep(1)
                    new_count = await page.locator(".event__match").count()
                    if new_count == prev_count:
                        break
                    continue

                response = await resp.value
                feed = await response.text()

                if not feed.strip():
                    break

                all_feeds.append(feed)

                await asyncio.sleep(0.5)

                new_count = await page.locator(".event__match").count()
                if new_count == prev_count:
                    await asyncio.sleep(0.5)
                    new_count = await page.locator(".event__match").count()
                    if new_count == prev_count:
                        break

        except Exception as e:
            print(f"Error parsing player {player_id}: {e}")

        finally:
            await page.close()

        return all_feeds


def transform_raw_matches(raw_data, player_id) -> list[MatchDTO]:

    """Преобразует данные о матчах в список DTO"""

    matches = []

    for raw in raw_data:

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
