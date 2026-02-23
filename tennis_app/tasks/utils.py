from playwright.async_api import Page
from tennis_app.core.logger import setup_logger

logger = setup_logger("flashscore")

FLASHCORE_URL_PART = "flashscore.ninja"
FEED_PART = "/feed/ran_"


async def wait_feed(
    page: Page,
    suffix: str = "",
    timeout: int = 20000,
) -> str:
    """
    Ожидает ninja-фид Flashscore.

    suffix=""
        → основной фид (первые 100 игроков)

    suffix="_2"
        → фид после нажатия Show more
    """

    logger.info(
        f"Ожидание фида Flashscore {suffix or '(основной)'}"
    )

    try:
        async with page.expect_response(
            lambda r: (
                FLASHCORE_URL_PART in r.url
                and FEED_PART in r.url
                and suffix in r.url
            ),
            timeout=timeout,
        ) as response_info:
            pass

        response = await response_info.value

        text = await response.text()

        if not text.strip():
            raise ValueError("Flashscore вернул пустой ответ")

        logger.info(
            f"Фид {suffix or '(основной)'} успешно получен"
        )

        return text

    except Exception as e:
        logger.error(
            f"Ошибка получения фида {suffix or '(основной)'}: {e}"
        )
        raise


async def click_and_wait_feed(
    page: Page,
    button_locator,
    suffix: str,
    timeout: int = 20000,
) -> str:
    """
    Нажимает кнопку и ждёт соответствующий ninja-фид.
    """

    logger.info(f"Нажимаем кнопку и ждём фид {suffix}")

    try:
        async with page.expect_response(
            lambda r: (
                FLASHCORE_URL_PART in r.url
                and FEED_PART in r.url
                and suffix in r.url
            ),
            timeout=timeout,
        ) as response_info:

            await button_locator.click()

        response = await response_info.value
        text = await response.text()

        if not text.strip():
            raise ValueError("Flashscore вернул пустой ответ")

        logger.info(f"Фид {suffix} успешно получен")

        return text

    except Exception as e:
        logger.error(f"Ошибка при клике/получении фида {suffix}: {e}")
        raise


async def get_all_wta_feeds(page: Page) -> list[str]:
    """
    Загружает страницу рейтинга WTA и получает все фиды.
    """

    logger.info("Открываем страницу рейтинга WTA...")

    await page.goto(
        "https://www.tennis24.com/rankings/wta/",
        wait_until="domcontentloaded",
    )

    # 1️⃣ Основной фид
    raw1 = await wait_feed(page, suffix="")

    # 2️⃣ Кнопка Show more
    logger.info("Ищем кнопку 'Show more'...")

    show_more_btn = page.get_by_test_id("wcl-scores-caption-05")

    await show_more_btn.wait_for(state="visible", timeout=10000)

    # 3️⃣ Второй фид
    raw2 = await click_and_wait_feed(
        page,
        show_more_btn,
        suffix="_2",
    )

    logger.info("Все фиды успешно получены")

    return [raw1, raw2]


def parse_feed_block(block: str):
    """
    Парсит один матч (~AA÷...)
    """
    data = {}

    for field in block.split("¬"):
        if "÷" not in field:
            continue
        key, value = field.split("÷", 1)
        data[key] = value

    required = ["AA", "CX", "AF", "PY", "PX", "WV", "WU"]
    if not all(k in data for k in required):
        return None

    match_url = (
        f"https://www.tennis24.com/match/"
        f"{data['WV']}-{data['PY']}/"
        f"{data['WU']}-{data['PX']}/"
        f"?mid={data['AA']}"
    )

    return {
        "match_id": data["AA"],
        "player1": data["CX"],
        "player2": data["AF"],
        "match_url": match_url,
    }


def process_file(path):
    with open(path, encoding="utf-8") as f:
        content = f.read()

    matches = []

    blocks = content.split("~AA÷")[1:]
    for block in blocks:
        block = "AA÷" + block
        parsed = parse_feed_block(block)
        if parsed:
            matches.append(parsed)

    return matches
