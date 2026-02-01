"""Этап 1: Анализ запроса пользователя и генерация поискового запроса."""

from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI

from news_pipeline.utils.config import config
from news_pipeline.utils.json_formatter import ensure_json_format


def create_query_analyzer_chain() -> RunnableLambda:
    """
    Создает цепочку для анализа запроса пользователя и генерации поискового запроса.
    
    Returns:
        Runnable цепочка, принимающая и возвращающая JSON словарь
    """
    # Инициализируем LLM
    llm = ChatOpenAI(
        model=config.LLM_MODEL,
        temperature=config.LLM_TEMPERATURE,
        api_key=config.OPENAI_API_KEY
    )
    
    # Создаем промпт для анализа запроса
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Ты помощник для генерации поисковых запросов для новостных агрегаторов. "
            "Твоя задача - проанализировать запрос пользователя и создать оптимизированный "
            "поисковый запрос для news.google.com. "
            "Запрос должен быть кратким, точным и содержать ключевые слова для поиска новостей. "
            "Ответь ТОЛЬКО поисковым запросом, без дополнительных объяснений."
        ),
        ("human", "Запрос пользователя: {user_query}")
    ])
    
    # Создаем цепочку для генерации поискового запроса
    search_query_chain = prompt | llm | StrOutputParser()
    
    def analyze_query(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Анализирует запрос пользователя и генерирует поисковый запрос.
        
        Args:
            data: Входные данные с ключом "user_query" или "original_query"
            
        Returns:
            JSON словарь с original_query, search_query и topic
        """
        # Извлекаем запрос пользователя
        user_query = data.get("user_query") or data.get("original_query", "")
        
        if not user_query:
            raise ValueError("Запрос пользователя не может быть пустым")
        
        # Генерируем поисковый запрос
        search_query = search_query_chain.invoke({"user_query": user_query}).strip()
        
        # Определяем тему (используем оригинальный запрос как тему)
        topic = user_query
        
        # Формируем результат
        result = ensure_json_format({
            "original_query": user_query,
            "search_query": search_query,
            "topic": topic,
            "metadata": {
                "stage": "query_analyzer",
                "search_query_generated": True
            }
        })
        
        return result
    
    return RunnableLambda(analyze_query)


# Экспортируем функцию для создания цепочки
def get_query_analyzer() -> RunnableLambda:
    """Возвращает цепочку анализа запроса."""
    return create_query_analyzer_chain()
