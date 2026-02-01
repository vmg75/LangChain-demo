"""Основная цепочка обработки новостей - объединение всех этапов."""

from typing import Dict, Any
from langchain_core.runnables import Runnable

from news_pipeline.stages.query_analyzer import get_query_analyzer
from news_pipeline.stages.news_fetcher import get_news_fetcher
from news_pipeline.stages.news_analyzer import get_news_analyzer
from news_pipeline.stages.report_generator import get_report_generator


def create_news_pipeline() -> Runnable:
    """
    Создает полную цепочку обработки новостей.
    
    Цепочка состоит из 4 этапов:
    1. Анализ запроса пользователя и генерация поискового запроса
    2. Получение новостей через RSS feed
    3. Анализ новостей и создание резюме
    4. Формирование markdown обзора
    
    Returns:
        LCEL цепочка, принимающая словарь с "user_query" и опционально "days"
    """
    # Создаем все этапы
    query_analyzer = get_query_analyzer()
    news_fetcher = get_news_fetcher()
    news_analyzer = get_news_analyzer()
    report_generator = get_report_generator()
    
    # Объединяем этапы в цепочку
    pipeline = (
        query_analyzer
        | news_fetcher
        | news_analyzer
        | report_generator
    )
    
    return pipeline


def run_pipeline(user_query: str, days: int = 7, api_key: str = None) -> Dict[str, Any]:
    """
    Запускает цепочку обработки новостей.
    
    Args:
        user_query: Запрос пользователя
        days: Период для поиска новостей (в днях)
        api_key: OpenAI API ключ (опционально, если не указан - берется из конфигурации)
        
    Returns:
        JSON словарь с результатами обработки
    """
    # Валидация конфигурации
    from news_pipeline.utils.config import config
    
    # Если передан API ключ, обновляем конфигурацию
    if api_key:
        config.OPENAI_API_KEY = api_key
    
    # Проверяем наличие обязательных параметров
    config.validate()
    
    # Создаем цепочку
    pipeline = create_news_pipeline()
    
    # Подготавливаем входные данные
    input_data = {
        "user_query": user_query,
        "days": days,
        "metadata": {
            "days": days
        }
    }
    
    # Запускаем цепочку
    result = pipeline.invoke(input_data)
    
    return result


# Экспортируем функцию для создания цепочки
__all__ = ["create_news_pipeline", "run_pipeline"]
