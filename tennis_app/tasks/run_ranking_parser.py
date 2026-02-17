import asyncio
from tennis_app.tasks.browser import BrowserManager
from tennis_app.tasks.utils import get_all_wta_feeds
from tennis_app.tasks.parse_ranking import parse_flashscore_ranking
from tennis_app.tasks.save_ranking import save_ranking_item
from tennis_app.core.db import AsyncSessionLocal
from tennis_app.core.logger import setup_logger

logger = setup_logger("ranking_parser")


async def run_wta_ranking_parser():
    bm = BrowserManager(headless=True)
    browser = await bm.start()

    context = await browser.new_context()
    page = await context.new_page()

    try:
        # 1️⃣ Получаем фиды
        feeds = await get_all_wta_feeds(page)

        all_items = []

        # 2️⃣ Парсим каждый фид
        for i, raw in enumerate(feeds, start=1):
            items = parse_flashscore_ranking(raw)

            logger.info(
                f"Игроков в фиде {i}: {len(items)}"
            )

            all_items.extend(items)

        logger.info(
            f"Всего игроков получено: {len(all_items)}"
        )

        # 3️⃣ Сохраняем в БД
        async with AsyncSessionLocal() as session:
            for item in all_items:
                await save_ranking_item(session, item)

            await session.commit()

        logger.info("Рейтинг успешно сохранён в БД")

    except Exception as e:
        logger.error(f"Ошибка парсинга рейтинга: {e}")
        raise

    finally:
        await context.close()
        await bm.stop()


if __name__ == "__main__":
    asyncio.run(run_wta_ranking_parser())
