"""
HTML-парсер для Wildberries: fallback на requests + BeautifulSoup.
"""
import requests
from bs4 import BeautifulSoup
import re
import logging
from typing import Optional
from datetime import datetime

from models.schemas import ProductResponse
from utils.validators import validate_articul
from config.settings import settings

logger = logging.getLogger(__name__)

def parse_from_html(url: str) -> ProductResponse:
    try:
        logger.info(f"HTML парсинг: {url}")
        articul_match = re.search(r"/catalog/(\d+)/", url)
        if not articul_match:
            raise ValueError("Артикул не найден в URL")
        articul = articul_match.group(1)

        validate_articul(articul)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html",
            "Accept-Language": "ru-RU,ru;q=0.9",
        }

        response = requests.get(
            url,
            headers=headers,
            timeout=settings.REQUEST_TIMEOUT,
            proxies=_get_proxy_dict()
        )

        if response.status_code == 404:
            return ProductResponse(articul=articul, status="NOT_FOUND", error="404")
        if response.status_code != 200:
            return ProductResponse(articul=articul, status="ERROR", error=f"HTTP {response.status_code}")

        soup = BeautifulSoup(response.text, "lxml")

        return ProductResponse(
            articul=articul,
            name=_safe_text(soup, "h1.product-page__title"),
            price=_extract_price(soup, "ins.price-block__final-price"),
            original_price=_extract_price(soup, "del.price-block__old-price"),
            discount=_calc_discount(soup),
            rating=_safe_float(_safe_text(soup, "span.product-review__rating")),
            reviews=_safe_int(re.search(r"\d+", _safe_text(soup, "span.product-review__count-review"))),
            stock=_check_stock(soup),
            status="OK",
            timestamp=datetime.now()
        )

    except Exception as e:
        logger.error(f"Ошибка парсинга HTML {url}: {e}")
        return ProductResponse(
            articul=articul or "unknown",
            status="ERROR",
            error=f"HTML parse failed: {str(e)}"
        )

def _get_proxy_dict():
    if all([settings.PROXY_URL, settings.PROXY_USER, settings.PROXY_PASS]):
        auth = f"{settings.PROXY_USER}:{settings.PROXY_PASS}@{settings.PROXY_URL}"
        return {"http": f"http://{auth}", "https": f"http://{auth}"}
    return None

def _safe_text(soup, selector):
    try:
        el = soup.select_one(selector)
        return el.get_text(strip=True) if el else "Не найдено"
    except:
        return "Не найдено"

def _extract_price(soup, selector):
    text = _safe_text(soup, selector)
    match = re.search(r"[\d\s]+", text)
    if match:
        return float(match.group().replace(" ", ""))
    return 0.0

def _calc_discount(soup):
    orig = _extract_price(soup, "del.price-block__old-price")
    final = _extract_price(soup, "ins.price-block__final-price")
    return int((orig - final) / orig * 100) if orig > 0 and final > 0 else 0

def _safe_float(text):
    try: return float(text) if text else 0.0
    except: return 0.0

def _safe_int(match):
    try: return int(match.group()) if match else 0
    except: return 0

def _check_stock(soup):
    try:
        if soup.find("div", class_="sold-out-product"): return 0
        if soup.find("button", string=re.compile("Добавить")): return 1
        return 0
    except: return 0