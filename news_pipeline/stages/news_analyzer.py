"""Этап 3: Анализ новостей и создание кратких резюме."""

from typing import Dict, Any, List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI

from news_pipeline.utils.config import config
from news_pipeline.utils.json_formatter import ensure_json_format, format_summary_item


def create_news_analyzer_chain() -> RunnableLambda:
    """
    Создает цепочку для анализа новостей и создания резюме.
    
    Returns:
        Runnable цепочка, принимающая и возвращающая JSON словарь
    """
    # Инициализируем LLM
    llm = ChatOpenAI(
        model=config.LLM_MODEL,
        temperature=config.LLM_TEMPERATURE,
        api_key=config.OPENAI_API_KEY
    )
    
    # Создаем промпт для анализа новости
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Ты помощник для анализа новостей. "
            "Твоя задача - прочитать новость и создать краткое резюме (2-3 предложения), "
            "которое передает суть новости. "
            "Резюме должно быть информативным, объективным и содержать ключевые факты. "
            "Ответь ТОЛЬКО резюме, без дополнительных комментариев."
        ),
        (
            "human",
            "Заголовок: {title}\n\nОписание: {description}\n\nСоздай краткое резюме этой новости:"
        )
    ])
    
    # Создаем цепочку для генерации резюме
    summary_chain = prompt | llm | StrOutputParser()
    
    def analyze_news(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Анализирует новости и создает резюме для каждой.
        
        Args:
            data: Входные данные с массивом "news"
            
        Returns:
            JSON словарь с массивом "summaries"
        """
        # Извлекаем новости
        news_items = data.get("news", [])
        
        if not news_items:
            # Если новостей нет, возвращаем пустой список резюме
            result = ensure_json_format(data)
            result["summaries"] = []
            result["metadata"] = result.get("metadata", {})
            result["metadata"].update({
                "stage": "news_analyzer",
                "total_summaries": 0
            })
            return result
        
        summaries = []
        
        # Обрабатываем каждую новость
        for news_item in news_items:
            try:
                title = news_item.get("title", "")
                description = news_item.get("description", "")
                link = news_item.get("link", "")
                
                # Если нет заголовка, пропускаем
                if not title:
                    continue
                
                # Генерируем резюме
                summary_text = summary_chain.invoke({
                    "title": title,
                    "description": description
                }).strip()
                
                # Форматируем резюме
                summary_item = format_summary_item(
                    title=title,
                    summary=summary_text,
                    link=link
                )
                
                summaries.append(summary_item)
                
            except Exception as e:
                # Пропускаем новости с ошибками анализа
                continue
        
        # Формируем результат
        result = ensure_json_format(data)
        result["summaries"] = summaries
        result["metadata"] = result.get("metadata", {})
        result["metadata"].update({
            "stage": "news_analyzer",
            "total_summaries": len(summaries)
        })
        
        return result
    
    return RunnableLambda(analyze_news)


# Экспортируем функцию для создания цепочки
def get_news_analyzer() -> RunnableLambda:
    """Возвращает цепочку анализа новостей."""
    return create_news_analyzer_chain()
