"""Утилиты для валидации и форматирования JSON данных между этапами."""

from typing import Dict, Any, List, Optional
import json


def validate_json_structure(data: Dict[str, Any], required_keys: List[str]) -> bool:
    """
    Проверяет наличие обязательных ключей в JSON структуре.
    
    Args:
        data: Словарь для проверки
        required_keys: Список обязательных ключей
        
    Returns:
        True если все ключи присутствуют, иначе False
    """
    return all(key in data for key in required_keys)


def ensure_json_format(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Обеспечивает правильный формат JSON для передачи между этапами.
    Добавляет недостающие поля со значениями по умолчанию.
    
    Args:
        data: Входные данные
        
    Returns:
        Данные в правильном формате
    """
    result = data.copy()
    
    # Убеждаемся, что есть базовые поля
    if "original_query" not in result:
        result["original_query"] = ""
    if "search_query" not in result:
        result["search_query"] = ""
    if "news" not in result:
        result["news"] = []
    if "summaries" not in result:
        result["summaries"] = []
    if "metadata" not in result:
        result["metadata"] = {}
    
    return result


def merge_json_data(base: Dict[str, Any], update: Dict[str, Any]) -> Dict[str, Any]:
    """
    Объединяет два JSON объекта, обновляя базовый объект данными из update.
    
    Args:
        base: Базовый JSON объект
        update: Объект с обновлениями
        
    Returns:
        Объединенный JSON объект
    """
    result = base.copy()
    
    for key, value in update.items():
        if key == "metadata" and isinstance(value, dict):
            # Для metadata делаем глубокое объединение
            result["metadata"] = {**result.get("metadata", {}), **value}
        else:
            result[key] = value
    
    return result


def format_news_item(title: str, link: str, published: str, description: str) -> Dict[str, str]:
    """
    Форматирует элемент новости в стандартный формат.
    
    Args:
        title: Заголовок новости
        link: Ссылка на новость
        published: Дата публикации
        description: Описание новости
        
    Returns:
        Словарь с данными новости
    """
    return {
        "title": title or "",
        "link": link or "",
        "published": published or "",
        "description": description or ""
    }


def format_summary_item(title: str, summary: str, link: str) -> Dict[str, str]:
    """
    Форматирует резюме новости в стандартный формат.
    
    Args:
        title: Заголовок новости
        summary: Резюме новости
        link: Ссылка на новость
        
    Returns:
        Словарь с данными резюме
    """
    return {
        "title": title or "",
        "summary": summary or "",
        "link": link or ""
    }


def to_json_string(data: Dict[str, Any], indent: Optional[int] = None) -> str:
    """
    Преобразует словарь в JSON строку.
    
    Args:
        data: Словарь для преобразования
        indent: Отступ для форматирования (None для компактного формата)
        
    Returns:
        JSON строка
    """
    return json.dumps(data, ensure_ascii=False, indent=indent)


def from_json_string(json_str: str) -> Dict[str, Any]:
    """
    Парсит JSON строку в словарь.
    
    Args:
        json_str: JSON строка
        
    Returns:
        Словарь с данными
    """
    return json.loads(json_str)
