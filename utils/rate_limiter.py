"""Rate limiting implementation for API requests."""
import asyncio
import time
from typing import List
import logging

logger = logging.getLogger(__name__)

class RateLimiter:
    def __init__(self, max_requests: int = 60, time_window: int = 60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests: List[float] = []
        self.lock = asyncio.Lock()
    
    async def acquire(self) -> None:
        async with self.lock:
            current_time = time.time()
            self._clean_old_requests(current_time)
            
            if len(self.requests) >= self.max_requests:
                sleep_time = self.time_window - (current_time - self.requests[0])
                if sleep_time > 0:
                    logger.warning("Rate limit exceeded. Sleeping for %.2fs", sleep_time)
                    await asyncio.sleep(sleep_time)
                    current_time = time.time()
                    self._clean_old_requests(current_time)
            
            self.requests.append(current_time)
    
    def _clean_old_requests(self, current_time: float) -> None:
        self.requests = [
            req_time for req_time in self.requests
            if current_time - req_time < self.time_window
        ]