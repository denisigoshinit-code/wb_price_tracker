# WB Price Tracker

Система парсинга цен с Wildberries с цепочкой fallback-методов:
1. **API** — быстрый запрос
2. **HTML-парсинг** — если API недоступен
3. **Playwright** — крайний случай, когда сайт блокирует

## ⚠️ Важно
Wildberries активно блокирует автоматизированные запросы.  
Этот парсер **работает на чистых IP** и **не гарантирует 100% обход**.  
Цель проекта — демонстрация архитектуры, а не вечный парсинг.

## 🚀 Запуск

```bash
# Установка зависимостей
pip install -r requirements.txt

# Установка Playwright и Chromium
playwright install chromium

# Запуск по артикулу
python run.py --articul 185271531

# Запуск по файлу
python run.py --input data/input.xlsx