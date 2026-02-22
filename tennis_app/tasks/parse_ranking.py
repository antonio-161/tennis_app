import asyncio
from datetime import datetime, date

from tennis_app.core.browser import BrowserManager
from tennis_app.core.db import AsyncSessionLocal
from tennis_app.core.dto import RankingItem
from tennis_app.core.logger import setup_logger
from tennis_app.services.ranking_service import RankingService

from .utils import get_all_wta_feeds

logger = setup_logger("parse_ranking")


def extract_ranking_date(raw_text: str) -> date:
    """
    Извлекает дату рейтинга из общего блока фида.
    """
    try:
        marker = "PT÷DA¬PV÷"
        start = raw_text.find(marker)
        if start == -1:
            logger.warning("Дата рейтинга не найдена в фиде")
            return date.today()

        start += len(marker)
        end = raw_text.find("¬", start)

        date_str = raw_text[start:end]
        return datetime.strptime(date_str, "%d.%m.%Y").date()

    except Exception as e:
        logger.warning(f"Ошибка парсинга даты рейтинга: {e}")
        return date.today()


def parse_flashscore_ranking(raw_text: str) -> list[RankingItem]:
    """
    Парсит фид WTA/ATP из Flashscore Ninja
    """

    ranking_date = extract_ranking_date(raw_text)

    blocks = raw_text.split('TS')
    results: list[RankingItem] = []

    mapping = {
        'RA': 'rank',
        'RAP': 'rank_previous',
        'PN': 'name',
        'PI': 'id',
        'PU': 'url',
        'CN': 'country',
        'PO': 'points',
    }

    base_url = "https://www.tennis24.com"

    for block in blocks:
        if 'PT÷PN' not in block:
            continue

        item = {}
        sub_fields = block.split('PT÷')

        for sub in sub_fields:
            if '¬PV÷' in sub:
                code, value = sub.split('¬PV÷', maxsplit=1)
                value = value.replace('¬', '').strip()
                if code in mapping:
                    item[mapping[code]] = value

        if not item:
            continue

        # URL
        if item.get('url'):
            clean_path = item['url'].strip()
            if not clean_path.endswith('/'):
                clean_path += '/'
            item['url'] = f"{base_url}{clean_path}results/"

        try:
            results.append(
                RankingItem(
                    flashscore_id=item['id'],
                    name=item['name'],
                    url=item['url'],
                    country=item.get('country'),
                    rank=int(item['rank']),
                    rank_previous=int(item['rank_previous'])
                    if item.get('rank_previous') else None,
                    points=int(item['points']),
                    date=ranking_date,  # ← используем дату из фида
                )
            )
        except Exception as e:
            logger.warning(f"Ошибка создания RankingItem: {e}")

    logger.info(f"Дата рейтинга из фида: {ranking_date}")
    return results


async def run():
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
                await RankingService(session).save(item)

            await session.commit()

        logger.info("Рейтинг успешно сохранён в БД")

    except Exception as e:
        logger.error(f"Ошибка парсинга рейтинга: {e}")
        raise

    finally:
        await context.close()
        await bm.stop()


if __name__ == "__main__":
    asyncio.run(run())
