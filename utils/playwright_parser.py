"""Playwright-парсер для Wildberries — крайний fallback при блокировке."""
import logging
from typing import Optional
from datetime import datetime
import asyncio
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from models.schemas import ProductResponse
from config.settings import settings
import re

logger = logging.getLogger(__name__)

async def parse_with_playwright(url: str) -> ProductResponse:
    browser = None
    context = None
    page = None
    try:
        logger.info(f"Запуск Playwright для: {url}")
        articul_match = re.search(r"/catalog/(\d+)/", url)
        if not articul_match:
            raise ValueError("Артикул не найден в URL")
        articul = articul_match.group(1)

        async with async_playwright() as p:
            proxy = None
            if all([settings.PROXY_URL, settings.PROXY_USER, settings.PROXY_PASS]):
                proxy = {
                    "server": f"http://{settings.PROXY_URL}",
                    "username": settings.PROXY_USER,
                    "password": settings.PROXY_PASS,
                }

            # ← АНТИДЕТЕКТ НАСТРОЙКИ
            browser = await p.chromium.launch(
                headless=True,
                proxy=proxy,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-infobars",
                    "--disable-extensions",
                    "--disable-plugins",
                    "--disable-images",
                    "--disable-javascript",
                    "--disable-web-security",
                    "--allow-running-insecure-content",
                    "--disable-features=IsolateOrigins,site-per-process"
                ]
            )
            
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                viewport={"width": 1920, "height": 1080},
                java_script_enabled=False,
                ignore_https_errors=True,
                extra_http_headers={
                    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7"
                }
            )
            
            # ← УБИРАЕМ ФЛАГИ БОТА
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => false});
                window.chrome = {runtime: {}};
                navigator.permissions = {query: () => Promise.resolve({state: 'granted'})};
                navigator.plugins = {0: {}, 1: {}, 2: {}, length: 3};
                navigator.languages = ['ru-RU', 'ru', 'en-US', 'en'];
            """)

            page = await context.new_page()
            # ← УВЕЛИЧЕН ТАЙМАУТ И СТАДИЯ ЗАГРУЗКИ
            await page.goto(url, timeout=60000, wait_until="networkidle")
            await page.wait_for_timeout(3000)  # дополнительная задержка

            name = await _safe_text(page, "h1.product-page__title")
            price_text = await _safe_text(page, "ins.price-block__final-price")
            orig_text = await _safe_text(page, "del.price-block__old-price")
            rating_text = await _safe_text(page, "span.product-review__rating")
            reviews_text = await _safe_text(page, "span.product-review__count-review")

            price = _extract_price(price_text)
            original_price = _extract_price(orig_text)
            rating = _safe_float(rating_text)
            reviews = _safe_int(re.search(r"\d+", reviews_text))
            stock = 1 if await _safe_find(page, "button.btn-base", "Добавить") else 0
            discount = _calc_discount(original_price, price)

            logger.info(f"Playwright успешно распарсил: {articul}")

            return ProductResponse(
                articul=articul,
                name=name,
                price=price,
                original_price=original_price,
                discount=discount,
                rating=rating,
                reviews=reviews,
                stock=stock,
                status="OK",
                timestamp=datetime.now()
            )
    except PlaywrightTimeout:
        logger.error(f"Playwright: таймаут при загрузке {url}")
        return ProductResponse(
            articul=articul or "unknown",
            status="ERROR",
            error="Playwright timeout"
        )
    except Exception as e:
        logger.error(f"Playwright ошибка при парсинге {url}: {e}", exc_info=True)
        return ProductResponse(
            articul=articul or "unknown",
            status="ERROR",
            error=f"Playwright failed: {str(e)}"
        )
    finally:
        if page:
            try:
                await page.close()
            except:
                pass
        if context:
            try:
                await context.close()
            except:
                pass
        if browser:
            try:
                await browser.close()
            except:
                pass


# =============== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===============

async def _safe_text(page, selector: str) -> str:
    """Безопасно извлекает текст из элемента."""
    try:
        el = await page.query_selector(selector)
        return (await el.text_content()).strip() if el else "Не найдено"
    except:
        return "Не найдено"

async def _safe_find(page, selector: str, text: str = None) -> bool:
    """Проверяет наличие кнопки с текстом."""
    try:
        if text:
            els = await page.query_selector_all("button")
            for el in els:
                inner = await el.text_content()
                if text in inner:
                    return True
            return False
        el = await page.query_selector(selector)
        return el is not None
    except:
        return False

def _extract_price(text: str) -> float:
    """Извлекает число из строки с ценой. Возвращает 0.0, если не найдено."""
    try:
        if not text or not isinstance(text, str):
            return 0.0
        # Удаляем всё, кроме цифр и пробелов, затем извлекаем число
        cleaned = re.sub(r'[^\d\s]', '', text)
        # Ищем последовательность цифр и пробелов
        match = re.search(r'[\d\s]+', cleaned)
        if match:
            number_str = match.group().replace(" ", "")
            if number_str.isdigit():
                return float(number_str)
        return 0.0
    except Exception as e:
        logger.debug(f"Ошибка при извлечении цены из '{text}': {e}")
        return 0.0

def _calc_discount(orig: float, final: float) -> int:
    """Вычисляет скидку в процентах."""
    return int((orig - final) / orig * 100) if orig > 0 and final > 0 else 0

def _safe_float(text: str) -> float:
    """Безопасное преобразование строки в float."""
    try:
        return float(text) if text else 0.0
    except:
        return 0.0

def _safe_int(match) -> int:
    """Безопасное извлечение числа из regex-матча."""
    try:
        return int(match.group()) if match else 0
    except:
        return 0