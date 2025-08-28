"""Async HTTP client with retry mechanism and rate limiting."""
import aiohttp
import asyncio
import logging
from typing import Optional, Dict, Any
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
from core.exceptions import NetworkError
from config.settings import settings
from utils.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)

class AsyncHTTPClient:
    # core/client.py
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.proxy: Optional[str] = None
        self.rate_limiter = RateLimiter(max_requests=settings.RATE_LIMIT)
        
        # ← Проверяем, что все три параметра прокси заданы
        if settings.PROXY_URL and settings.PROXY_USER and settings.PROXY_PASS:
            auth = f"{settings.PROXY_USER}:{settings.PROXY_PASS}"
            self.proxy = f"http://{auth}@{settings.PROXY_URL}"
            logger.info("Proxy configured: %s", settings.PROXY_URL)
        else:
            logger.info("Proxy не задан. Используется прямое подключение.")
    
    async def __aenter__(self):
        timeout = aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT)
        self.session = aiohttp.ClientSession(
            timeout=timeout,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
                "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7"
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session and not self.session.closed:
            await self.session.close()
    
    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=settings.RETRY_DELAY, max=10),
        retry=retry_if_exception_type((aiohttp.ClientError, asyncio.TimeoutError, ConnectionError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True
    )
    async def get_json(self, url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        if not self.session:
            raise RuntimeError("Session not initialized. Use async with.")
        
        await self.rate_limiter.acquire()
        
        try:
            logger.debug("Requesting URL: %s", url)
            async with self.session.get(url, params=params, proxy=self.proxy) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise NetworkError(f"HTTP error {response.status}: {error_text}")
                return await response.json()
        except Exception as e:
            logger.error("Unexpected error: %s", e)
            raise NetworkError(f"Unexpected error: {str(e)}") from e