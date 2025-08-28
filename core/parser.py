"""Wildberries marketplace parser."""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from utils.html_parser import parse_from_html
from utils.playwright_parser import parse_with_playwright

from core.client import AsyncHTTPClient
from core.exceptions import ParserError, ProductNotFound
from config.settings import settings
from models.schemas import ProductResponse
from utils.validators import validate_articul

logger = logging.getLogger(__name__)

class WBParser:
    """Wildberries marketplace parser."""
    
    def __init__(self, client: AsyncHTTPClient):
        self.client = client
    
    async def get_product_data(self, articul: str) -> ProductResponse:
        """Get product data by articul with fallback chain: API → HTML → Playwright."""
        try:
            validate_articul(articul)
            log_articul = f"{articul[:3]}...{articul[-3:]}" if len(articul) > 6 else "***"
            logger.info("Processing product: %s", log_articul)
            
            # ШАГ 1: Пробуем API
            card_data = await self._get_card_data(articul)
            if not card_data:
                raise ProductNotFound(f"Product {log_articul} not found")
            
            product_data = self._parse_card_data(card_data, articul)
            
            stock_data = await self._get_stock_data(articul)
            if stock_data:
                product_data.stock = self._parse_stock_data(stock_data)
            
            logger.info("Successfully processed product: %s", log_articul)
            return product_data
            
        except ProductNotFound as e:
            # ШАГ 2: Fallback на HTML
            logger.warning("API не нашёл товар %s, пробуем HTML...", articul)
            url = f"https://www.wildberries.ru/catalog/{articul}/detail.aspx"
            html_result = parse_from_html(url)
            
            if html_result.status == "OK":
                return html_result
            
            # ШАГ 3: Fallback на Playwright
            logger.warning("HTML тоже не сработал, пробуем Playwright...")
            return await parse_with_playwright(url)
            
        except Exception as e:
            logger.error("Processing error for %s: %s", articul[:6], str(e))
            logger.info("Переход на HTML → Playwright...")
            url = f"https://www.wildberries.ru/catalog/{articul}/detail.aspx"
            html_result = parse_from_html(url)
            if html_result.status != "OK":
                return await parse_with_playwright(url)
            return html_result
    
    async def _get_card_data(self, articul: str) -> Optional[Dict[str, Any]]:
        """Fetch product card data from Wildberries API."""
        try:
            params = {
                'dest': '-1257786',
                'nm': articul,
                'locale': 'ru',
                'lang': 'ru',
                'curr': 'rub'
            }
            
            base_url = str(settings.WB_API_URL).rstrip('/')
            url = f"{base_url}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
            
            data = await self.client.get_json(url)
            products = data.get('data', {}).get('products', [])
            return products[0] if products else None
            
        except Exception as e:
            logger.error("Failed to fetch card data for %s: %s", articul[:6], str(e))
            raise ParserError(f"Card data fetch failed: {str(e)}")
    
    def _parse_card_data(self, raw_data: Dict[str, Any], articul: str) -> ProductResponse:
        """Parse product card data into structured format."""
        try:
            price = raw_data.get('price', 0)  # обычная цена
            sale_price = raw_data.get('salePriceU', 0) // 100  # цена со скидкой
            discount = raw_data.get('sale', 0)  # скидка в %
            rating = raw_data.get('reviewRating', 0.0)
            reviews = raw_data.get('feedbacks', 0)
            name = raw_data.get('name', 'Не найдено')

            return ProductResponse(
                articul=articul,
                name=name,
                price=sale_price,
                original_price=price,
                discount=discount,
                rating=rating,
                reviews=reviews,
                stock=0,
                status="OK",
                timestamp=datetime.now()
            )
        except Exception as e:
            logger.error("Failed to parse card data: %s", str(e))
            raise ParserError(f"Card parsing failed: {str(e)}")
    
    async def _get_stock_data(self, articul: str) -> Optional[Dict[str, Any]]:
        """Fetch product stock data."""
        try:
            stock_url = f"https://product-order-qnt.wildberries.ru/by-nm/{articul}"
            return await self.client.get_json(stock_url)
        except Exception:
            logger.debug("Failed to get stock data for %s", articul[:6])
            return None
    
    def _parse_stock_data(self, stock_data: Dict[str, Any]) -> int:
        """Parse stock data to extract available quantity."""
        try:
            if isinstance(stock_data, list) and stock_data:
                return stock_data[0].get('qnt', 0)
            elif isinstance(stock_data, dict):
                return stock_data.get('qnt', 0)
            return 0
        except Exception:
            return 0
    
    async def process_batch(self, articuls: List[str]) -> List[ProductResponse]:
        """Process multiple products sequentially."""
        results = []
        for articul in articuls:
            result = await self.get_product_data(articul)
            results.append(result)
        return results