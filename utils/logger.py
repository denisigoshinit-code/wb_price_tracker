"""Logging configuration module."""
import logging
import os
import sys
from config.settings import settings

def setup_logger(log_level: str = None) -> logging.Logger:
    if log_level is None:
        log_level = settings.LOG_LEVEL
    
    log_dir = os.path.dirname(settings.LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    logging.getLogger().handlers.clear()
    
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(settings.LOG_FILE, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    logger = logging.getLogger(__name__)
    logger.info("Logger initialized successfully with level: %s", log_level)
    return logger