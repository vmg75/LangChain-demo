"""Этап 4: Формирование markdown обзора на основе резюме новостей."""

from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI

from news_pipeline.utils.config import config
from news_pipeline.utils.json_formatter import ensure_json_format


def create_report_generator_chain() -> RunnableLambda:
    """
    Создает цепочку для формирования markdown обзора.
    
    Returns:
        Runnable цепочка, принимающая и возвращающая JSON словарь
    """
    # Инициализируем LLM
    llm = ChatOpenAI(
        model=config.LLM_MODEL,
        temperature=config.LLM_TEMPERATURE,
        api_key=config.OPENAI_API_KEY
    )
    
    # Создаем промпт для генерации обзора
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Ты помощник для создания новостных обзоров. "
            "Твоя задача - создать структурированный обзор новостей на заданную тему в формате Markdown. "
            "Обзор должен включать:\n"
            "1. Заголовок с темой\n"
            "2. Краткое введение\n"
            "3. Список новостей с резюме каждой (используй markdown форматирование: заголовки, списки, ссылки)\n"
            "4. Заключение с основными выводами\n\n"
            "Используй правильный синтаксис Markdown. Для каждой новости укажи заголовок и ссылку. "
            "Сделай обзор информативным и структурированным."
        ),
        (
            "human",
            "Тема: {topic}\n\n"
            "Резюме новостей:\n{summaries}\n\n"
            "Создай markdown обзор на основе этих резюме:"
        )
    ])
    
    # Создаем цепочку для генерации обзора
    report_chain = prompt | llm | StrOutputParser()
    
    def generate_report(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Генерирует markdown обзор на основе резюме новостей.
        
        Args:
            data: Входные данные с массивом "summaries" и "topic"
            
        Returns:
            JSON словарь с "markdown_report" и "total_articles"
        """
        # Извлекаем данные
        summaries = data.get("summaries", [])
        topic = data.get("topic") or data.get("original_query", "Новости")
        
        if not summaries:
            # Если резюме нет, создаем пустой отчет
            result = ensure_json_format(data)
            result["markdown_report"] = f"# {topic}\n\nНовости не найдены."
            result["metadata"] = result.get("metadata", {})
            result["metadata"].update({
                "stage": "report_generator",
                "total_articles": 0
            })
            return result
        
        # Форматируем резюме для промпта
        summaries_text = ""
        for i, summary in enumerate(summaries, 1):
            title = summary.get("title", "")
            summary_text = summary.get("summary", "")
            link = summary.get("link", "")
            
            summaries_text += f"\n{i}. **{title}**\n"
            if link:
                summaries_text += f"   Ссылка: {link}\n"
            summaries_text += f"   Резюме: {summary_text}\n"
        
        # Генерируем обзор
        markdown_report = report_chain.invoke({
            "topic": topic,
            "summaries": summaries_text
        }).strip()
        
        # Формируем результат
        result = ensure_json_format(data)
        result["markdown_report"] = markdown_report
        result["metadata"] = result.get("metadata", {})
        result["metadata"].update({
            "stage": "report_generator",
            "total_articles": len(summaries)
        })
        
        return result
    
    return RunnableLambda(generate_report)


# Экспортируем функцию для создания цепочки
def get_report_generator() -> RunnableLambda:
    """Возвращает цепочку генерации отчета."""
    return create_report_generator_chain()
