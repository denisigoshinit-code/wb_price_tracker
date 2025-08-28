#!/usr/bin/env python3
"""Production entry point with CLI arguments and auto-generated input."""
import asyncio
import argparse
import pandas as pd
from pathlib import Path
import logging
import os
from main import WBPriceTracker
from utils.logger import setup_logger
from utils.html_parser import parse_from_html
from utils.playwright_parser import parse_with_playwright

logger = logging.getLogger(__name__)

async def main():
    parser = argparse.ArgumentParser(description='WB Price Tracker - Production CLI')
    parser.add_argument('--input', '-i', default='data/input.xlsx', help='Input Excel file path')
    parser.add_argument('--output', '-o', default='data/output/results.xlsx', help='Output Excel file path')
    parser.add_argument('--articul', '-a', help='Single articul to process')
    parser.add_argument('--debug', '-d', action='store_true', help='Enable debug mode')
    parser.add_argument('--playwright', action='store_true', help='Force use Playwright')
    parser.add_argument('--html-only', action='store_true', help='Force use HTML parsing')

    args = parser.parse_args()
    
    log_level = 'DEBUG' if args.debug else 'INFO'
    setup_logger(log_level)

    # ← АВТОСОЗДАНИЕ input.xlsx, если его нет
    if not os.path.exists(args.input):
        logger.info(f"Файл {args.input} не найден. Создаём пример с реальными артикулами...")
        input_dir = os.path.dirname(args.input)
        os.makedirs(input_dir, exist_ok=True)

        # Реальные артикулы с Wildberries (актуальные на 2025)
        sample_data = [
            {"Артикул": "185271531", "Название товара": "Футболка мужская", "Моя цена": 1990},
            {"Артикул": "95834181",  "Название товара": "Кроссовки мужские", "Моя цена": 5990},
            {"Артикул": "138112155", "Название товара": "Смартфон Realme", "Моя цена": 12990},
            {"Артикул": "177934095", "Название товара": "Чехол для телефона", "Моя цена": 499},
            {"Артикул": "115506189", "Название товара": "Наушники TWS", "Моя цена": 1290},
        ]
        df_sample = pd.DataFrame(sample_data)
        df_sample.to_excel(args.input, index=False, engine='openpyxl')
        logger.info(f"Пример файла создан: {args.input}")

    tracker = WBPriceTracker()
    
    try:
        # Режим: один артикул
        if args.articul:
            logger.info(f"Обработка одного артикула: {args.articul}")
            articuls = [args.articul]
        
        # Режим: файл
        else:
            logger.info(f"Чтение данных из: {args.input}")
            df = pd.read_excel(args.input, engine='openpyxl')
            # Поддержка разных названий колонки
            col_name = "Артикул"
            if col_name not in df.columns:
                raise ValueError(f"Колонка '{col_name}' не найдена в файле. Проверьте формат.")
            articuls = df[col_name].astype(str).str.strip().tolist()
            logger.info(f"Найдено {len(articuls)} артикулов для обработки")

        # Выбор метода парсинга
        if args.playwright:
            logger.info("Принудительный запуск через Playwright")
            results = []
            for articul in articuls:
                url = f"https://www.wildberries.ru/catalog/{articul}/detail.aspx"
                result = await parse_with_playwright(url)
                results.append(result)
        elif args.html_only:
            logger.info("Принудительный запуск через HTML")
            results = []
            for articul in articuls:
                url = f"https://www.wildberries.ru/catalog/{articul}/detail.aspx"
                result = parse_from_html(url)
                results.append(result)
        else:
            results = await tracker.process_products(articuls)

        # Сохранение результата
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tracker.save_to_excel(results, str(output_path))
        logger.info(f"✅ Отчёт сохранён: {output_path}")

    except Exception as e:
        logger.error(f"❌ Ошибка приложения: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())