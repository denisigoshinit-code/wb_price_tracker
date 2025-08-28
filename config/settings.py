"""Configuration settings for WB Parser application."""
import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, AnyHttpUrl

class Settings(BaseSettings):
    # ← СМЕНА НА РАБОЧИЙ API
    WB_API_URL: AnyHttpUrl = Field(
        default="https://search.wb.ru/exactmatch/catalog",
        description="Wildberries API endpoint URL"
    )
    
    REQUEST_TIMEOUT: int = Field(default=30, description="HTTP request timeout")
    MAX_RETRIES: int = Field(default=3, description="Maximum retry attempts")
    RETRY_DELAY: int = Field(default=2, description="Initial delay between retries")
    RATE_LIMIT: int = Field(default=60, description="Maximum requests per minute")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    
    # ← ПРОКСИ — ТОЛЬКО ЕСЛИ ЕСТЬ
    PROXY_URL: Optional[str] = Field(default=None, description="Proxy URL")
    PROXY_USER: Optional[str] = Field(default=None, description="Proxy username")
    PROXY_PASS: Optional[str] = Field(default=None, description="Proxy password")
    
    LOG_FILE: str = Field(default="data/app.log", description="Log file path")
    INPUT_FILE: str = Field(default="data/input.xlsx", description="Input file path")
    OUTPUT_DIR: str = Field(default="data/output/", description="Output directory")
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()