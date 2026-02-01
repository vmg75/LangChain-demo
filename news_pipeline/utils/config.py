"""Конфигурация приложения - загрузка из .env файла."""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(env_path)


class Config:
    """Класс для управления конфигурацией приложения."""
    
    # OpenAI настройки
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    
    # Настройки новостей
    NEWS_SOURCE_URL: str = os.getenv("NEWS_SOURCE_URL", "news.google.com")
    DEFAULT_DAYS: int = int(os.getenv("DEFAULT_DAYS", "7"))
    MAX_NEWS: int = int(os.getenv("MAX_NEWS", "10"))
    
    # Отладка
    DEBUG: bool = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")
    
    @classmethod
    def validate(cls) -> None:
        """Проверяет наличие обязательных параметров конфигурации."""
        if not cls.OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY не найден. "
                "Установите его в .env файле или через переменную окружения."
            )
    
    @classmethod
    def get_rss_url(cls, search_query: str, days: Optional[int] = None) -> str:
        """Формирует URL для RSS feed с news.google.com."""
        days = days or cls.DEFAULT_DAYS
        # URL-кодируем поисковый запрос
        import urllib.parse
        encoded_query = urllib.parse.quote_plus(search_query)
        return (
            f"https://news.google.com/rss/search?"
            f"q={encoded_query}&hl=ru&gl=RU&ceid=RU:ru"
        )


# Глобальный экземпляр конфигурации
config = Config()
