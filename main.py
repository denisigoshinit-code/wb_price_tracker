"""Main application entry point for WB Parser."""
import asyncio
import logging
from typing import List
import pandas as pd
from pathlib import Path

from config.settings import settings
from core.client import AsyncHTTPClient
from core.parser import WBParser
from models.schemas import ProductResponse
from utils.logger import setup_logger

logger = logging.getLogger(__name__)

class WBPriceTracker:
    def __init__(self):
        self.client = AsyncHTTPClient()
        self.parser = WBParser(self.client)
    
    async def process_products(self, articuls: List[str]) -> List[ProductResponse]:
        logger.info("Starting processing of %d products", len(articuls))
        async with self.client:
            results = await self.parser.process_batch(articuls)
        
        successful = [r for r in results if r.status == "OK"]
        failed = len(results) - len(successful)
        logger.info("Processing completed: %d successful, %d failed", len(successful), failed)
        return results
    
    def save_to_excel(self, results: List[ProductResponse], filename: str) -> None:
        try:
            Path(filename).parent.mkdir(parents=True, exist_ok=True)
            data = [result.dict() for result in results]
            df = pd.DataFrame(data)
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='WB Prices')
                workbook = writer.book
                worksheet = writer.sheets['WB Prices']
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except: pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            logger.info("Results saved to %s", filename)
        except Exception as e:
            logger.error("Failed to save results: %s", str(e))
            raise

async def main():
    setup_logger()
    try:
        logger.info("Starting WB Price Tracker...")
        logger.info("Using API URL: %s", settings.WB_API_URL)
        
        # Пример
        articuls = ["123456789", "987654321"]
        
        tracker = WBPriceTracker()
        results = await tracker.process_products(articuls)
        
        output_file = Path(settings.OUTPUT_DIR) / "wb_prices_report.xlsx"
        tracker.save_to_excel(results, str(output_file))
        
        logger.info("Application completed successfully")
    except Exception as e:
        logger.error("Application failed: %s", str(e))
        raise

if __name__ == "__main__":
    try:
        import uvloop
        uvloop.install()
    except ImportError:
        pass
    asyncio.run(main())