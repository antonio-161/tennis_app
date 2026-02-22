import asyncio
from typing import Optional, TypedDict

from playwright.async_api import (
    async_playwright,
    Browser,
    BrowserContext,
    Page
)
from playwright_stealth import Stealth

from tennis_app.core.logger import setup_logger


# Логирование
logger = setup_logger("browser")


class ProxyConfig(TypedDict):
    server: str
    username: str
    password: str


class BrowserManager:
    def __init__(
        self,
        headless: bool = True,
        proxy: Optional[ProxyConfig] = None,
        retries: int = 3,
        retry_delay: float = 2.0,
    ):
        self.headless = headless
        self.proxy = proxy
        self.retries = retries
        self.retry_delay = retry_delay

        self.stealth_obj = Stealth()
        self.p_manager = None
        self.playwright = None
        self.browser: Optional[Browser] = None

    async def start(self) -> Browser:
        """Запуск браузера с retry-механикой."""

        attempt = 1
        while attempt <= self.retries:
            try:
                logger.info(
                    f"Запуск браузера (попытка {attempt}/{self.retries})..."
                )

                self.p_manager = self.stealth_obj.use_async(async_playwright())
                self.playwright = await self.p_manager.__aenter__()

                launch_args: dict = {
                    "headless": self.headless,
                }

                # ВАЖНО: теперь Pylance доволен
                if self.proxy is not None:
                    launch_args["proxy"] = {
                        "server": self.proxy["server"],
                        "username": self.proxy.get("username", ""),
                        "password": self.proxy.get("password", ""),
                    }

                self.browser = (
                    await self.playwright.chromium.launch(**launch_args)
                )
                logger.info("Браузер успешно запущен")
                return self.browser

            except Exception as e:
                logger.error(f"Ошибка запуска браузера: {e}")

                if attempt == self.retries:
                    logger.critical("Все попытки запуска браузера исчерпаны")
                    raise

                logger.info(
                    f"Повторный запуск через {self.retry_delay} сек..."
                )
                await asyncio.sleep(self.retry_delay)
                attempt += 1

        raise RuntimeError("Не удалось запустить браузер")

    async def new_context(self, **kwargs) -> BrowserContext:
        if not self.browser:
            raise RuntimeError("Браузер не запущен")
        return await self.browser.new_context(**kwargs)

    async def new_page(self, **kwargs) -> Page:
        context = await self.new_context()
        return await context.new_page()

    async def stop(self):
        """Корректное закрытие браузера и Playwright."""
        logger.info("Остановка браузера...")

        try:
            if self.browser:
                await self.browser.close()
                logger.info("Браузер закрыт")

            if self.p_manager:
                await self.p_manager.__aexit__(None, None, None)
                logger.info("Playwright остановлен")

        except Exception as e:
            logger.error(f"Ошибка при остановке браузера: {e}")
