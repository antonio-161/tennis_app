import asyncio

from sqlalchemy import select

from tennis_app.core.browser import BrowserManager
from tennis_app.core.db import AsyncSessionLocal
from tennis_app.core.models import Player
from tennis_app.services.match_service import MatchService
from tennis_app.tasks.utils import parse_feed_block


MAX_CONCURRENT_TASKS = 4
RETRY_DELAY = 3


# ---------- ПАРСИНГ ИГРОКА ----------
async def parse_match_url(context, player, semaphore):

    async with semaphore:

        name = player.name
        url = player.flashscore_url

        print(f">>> {name}")

        attempt = 0

        while True:
            attempt += 1
            page = await context.new_page()

            try:
                print(f"🔄 Попытка {attempt} загрузить страницу")

                await page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=30000,
                )

                await page.wait_for_function("""
                    () => window.cjs
                    && window.cjs.initialFeeds
                    && window.cjs.initialFeeds.results_s
                """, timeout=15000)

                print("✅ Успешно загружено")
                break

            except Exception as e:
                print(f"⚠ Ошибка: {str(e)[:80]}")
                await page.close()
                await asyncio.sleep(RETRY_DELAY)

        all_feeds = []

        try:
            initial = await page.evaluate(
                "() => window.cjs.initialFeeds.results_s.data"
            )
            all_feeds.append(initial)

            while True:
                button = page.locator(".action-navigation-arrow-down")

                if not await button.is_visible():
                    break

                await button.scroll_into_view_if_needed()
                await asyncio.sleep(0.2)

                prev_count = await page.locator(".event__match").count()

                try:
                    async with page.expect_response(
                        lambda r:
                        "flashscore.ninja" in r.url
                        and "/feed/pr_" in r.url,
                        timeout=8000,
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
                    break

            # --------- СРАЗУ В БД ---------
            async with AsyncSessionLocal() as session:
                service = MatchService(session)

                for feed in all_feeds:
                    blocks = feed.split("~AA÷")[1:]

                    for block in blocks:
                        block = "AA÷" + block
                        dto = parse_feed_block(block)

                        if dto:
                            await service.save(dto)

                await session.commit()

            print(f"✅ Saved matches: {name}")

        except Exception as e:
            print(f"❌ Error {name}: {str(e)}")

        finally:
            await page.close()


# ---------- MAIN ----------
async def run_crawler():

    bm = BrowserManager(headless=True)
    browser = await bm.start()
    context = await browser.new_context()

    async with AsyncSessionLocal() as session:
        players = (
            await session.scalars(
                select(Player).where(
                    Player.flashscore_url.is_not(None)
                )
            )
        ).all()

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_TASKS)

    tasks = [
        parse_match_url(context, player, semaphore)
        for player in players
    ]

    await asyncio.gather(*tasks)

    await bm.stop()

    print("\n🏁 DONE")


if __name__ == "__main__":
    asyncio.run(run_crawler())
