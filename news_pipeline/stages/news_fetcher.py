"""Этап 2: Получение новостей через RSS feed."""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
import feedparser
import requests
from dateutil import parser as date_parser
from langchain_core.runnables import RunnableLambda

from news_pipeline.utils.config import config
from news_pipeline.utils.json_formatter import ensure_json_format, format_news_item


def fetch_news_from_rss(search_query: str, days: int = 7) -> List[Dict[str, str]]:
    """
    Получает новости из RSS feed с фильтрацией по дате.
    
    Args:
        search_query: Поисковый запрос
        days: Количество дней для фильтрации (по умолчанию 7)
        
    Returns:
        Список словарей с новостями
    """
    # Формируем URL для RSS
    rss_url = config.get_rss_url(search_query, days)
    
    if config.DEBUG:
        print(f"[DEBUG] RSS URL: {rss_url}")
        print(f"[DEBUG] Период поиска: {days} дней")
        print(f"[DEBUG] Дата отсечки: {datetime.now() - timedelta(days=days)}")
    
    # Загружаем RSS feed через requests для лучшей обработки SSL
    try:
        response = requests.get(rss_url, timeout=30, verify=True)
        response.raise_for_status()
        feed_content = response.content
        if config.DEBUG:
            print(f"[DEBUG] HTTP статус: {response.status_code}")
            print(f"[DEBUG] Размер ответа: {len(feed_content)} байт")
    except requests.exceptions.SSLError:
        # Если SSL ошибка, пробуем без проверки сертификата (с предупреждением)
        import warnings
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        warnings.warn("SSL сертификат не может быть проверен. Используется режим без проверки.")
        response = requests.get(rss_url, timeout=30, verify=False)
        response.raise_for_status()
        feed_content = response.content
        if config.DEBUG:
            print(f"[DEBUG] HTTP статус (без SSL проверки): {response.status_code}")
            print(f"[DEBUG] Размер ответа: {len(feed_content)} байт")
    except requests.exceptions.RequestException as e:
        if config.DEBUG:
            print(f"[DEBUG] Ошибка запроса: {e}")
        raise ValueError(f"Ошибка при загрузке RSS feed: {e}")
    
    # Парсим RSS feed
    feed = feedparser.parse(feed_content)
    
    if config.DEBUG:
        print(f"[DEBUG] Всего записей в RSS: {len(feed.entries)}")
        print(f"[DEBUG] Feed title: {getattr(feed.feed, 'title', 'N/A')}")
        if feed.bozo:
            print(f"[DEBUG] Feed имеет ошибки парсинга: {feed.bozo_exception}")
    
    if feed.bozo and feed.bozo_exception:
        raise ValueError(f"Ошибка при парсинге RSS feed: {feed.bozo_exception}")
    
    # Вычисляем дату начала периода (в UTC для совместимости с RSS датами)
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Собираем новости с датами и без дат отдельно
    news_items_with_date = []  # (дата, новость)
    news_items_without_date = []  # новости без даты
    skipped_old = 0
    skipped_no_date = 0
    
    for entry in feed.entries:
        try:
            # Парсим дату публикации
            published_date = None
            
            # Пробуем разные поля для даты
            if hasattr(entry, 'published'):
                try:
                    published_date = date_parser.parse(entry.published)
                except (ValueError, TypeError) as e:
                    if config.DEBUG:
                        print(f"[DEBUG] Ошибка парсинга published: {e}, raw: {entry.published}")
            
            # Если не получилось, пробуем published_parsed (структурированная дата от feedparser)
            if not published_date and hasattr(entry, 'published_parsed') and entry.published_parsed:
                try:
                    from time import struct_time
                    if isinstance(entry.published_parsed, struct_time):
                        published_date = datetime(*entry.published_parsed[:6])
                except Exception as e:
                    if config.DEBUG:
                        print(f"[DEBUG] Ошибка парсинга published_parsed: {e}")
            
            # Если все еще нет даты, пробуем updated
            if not published_date and hasattr(entry, 'updated'):
                try:
                    published_date = date_parser.parse(entry.updated)
                except (ValueError, TypeError):
                    pass
            
            # Приводим published_date к UTC, если у него есть timezone
            if published_date:
                if published_date.tzinfo is None:
                    # Если дата без timezone, считаем что это UTC
                    published_date = published_date.replace(tzinfo=timezone.utc)
                else:
                    # Если есть timezone, конвертируем в UTC
                    published_date = published_date.astimezone(timezone.utc)
            
            if config.DEBUG:
                title_short = getattr(entry, 'title', 'N/A')[:50]
                print(f"[DEBUG] Новость: {title_short}...")
                print(f"  Дата публикации: {published_date or 'НЕТ'}")
                print(f"  Дата отсечки: {cutoff_date}")
                if hasattr(entry, 'published'):
                    print(f"  Raw published: {entry.published}")
            
            # Если дата указана и новость слишком старая, пропускаем
            if published_date and published_date < cutoff_date:
                skipped_old += 1
                if config.DEBUG:
                    print(f"  ❌ Пропущена (слишком старая: {published_date} < {cutoff_date})")
                continue
            
            # Извлекаем данные новости
            title = getattr(entry, 'title', '')
            link = getattr(entry, 'link', '')
            description = ''
            
            # Пытаемся получить описание из разных полей
            if hasattr(entry, 'summary'):
                description = entry.summary
            elif hasattr(entry, 'description'):
                description = entry.description
            
            # Форматируем дату для вывода
            published_str = published_date.strftime('%Y-%m-%d %H:%M:%S') if published_date else ''
            
            # Форматируем новость
            news_item = format_news_item(
                title=title,
                link=link,
                published=published_str,
                description=description
            )
            
            # Разделяем новости с датами и без
            if published_date:
                news_items_with_date.append((published_date, news_item))
                if config.DEBUG:
                    print(f"  ✓ Добавлена (с датой): {title[:50]}...")
            else:
                news_items_without_date.append(news_item)
                skipped_no_date += 1
                if config.DEBUG:
                    print(f"  ⚠️  Добавлена (без даты): {title[:50]}...")
            
        except Exception as e:
            # Пропускаем новости с ошибками парсинга
            if config.DEBUG:
                print(f"[DEBUG] Ошибка при обработке новости: {e}")
            continue
    
    # Сортируем новости с датами по убыванию (самые свежие первыми)
    news_items_with_date.sort(key=lambda x: x[0], reverse=True)
    
    # Берем только MAX_NEWS самых свежих новостей с датами
    max_news = config.MAX_NEWS
    news_items = [item[1] for item in news_items_with_date[:max_news]]
    
    # Если есть место, добавляем новости без даты (но не больше MAX_NEWS всего)
    remaining_slots = max_news - len(news_items)
    if remaining_slots > 0 and news_items_without_date:
        news_items.extend(news_items_without_date[:remaining_slots])
    
    if config.DEBUG:
        print(f"[DEBUG] Итого:")
        print(f"  - Всего записей в RSS: {len(feed.entries)}")
        print(f"  - Пропущено (слишком старых): {skipped_old}")
        print(f"  - Новостей с датой: {len(news_items_with_date)}")
        print(f"  - Новостей без даты: {len(news_items_without_date)}")
        print(f"  - Максимум новостей: {max_news}")
        print(f"  - Итого добавлено: {len(news_items)}")
    
    return news_items


def create_news_fetcher_chain() -> RunnableLambda:
    """
    Создает цепочку для получения новостей из RSS.
    
    Returns:
        Runnable цепочка, принимающая и возвращающая JSON словарь
    """
    def fetch_news(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Получает новости на основе поискового запроса.
        
        Args:
            data: Входные данные с ключом "search_query" и опционально "days"
            
        Returns:
            JSON словарь с массивом новостей
        """
        # Извлекаем поисковый запрос
        search_query = data.get("search_query", "")
        if not search_query:
            raise ValueError("Поисковый запрос не найден в данных")
        
        # Извлекаем период (из данных или конфигурации)
        days = data.get("days") or data.get("metadata", {}).get("days") or config.DEFAULT_DAYS
        
        # Получаем новости
        news_items = fetch_news_from_rss(search_query, days)
        
        # Формируем результат
        result = ensure_json_format(data)
        result["news"] = news_items
        result["metadata"] = result.get("metadata", {})
        result["metadata"].update({
            "stage": "news_fetcher",
            "total_news": len(news_items),
            "days": days,
            "search_query": search_query
        })
        
        return result
    
    return RunnableLambda(fetch_news)


# Экспортируем функцию для создания цепочки
def get_news_fetcher() -> RunnableLambda:
    """Возвращает цепочку получения новостей."""
    return create_news_fetcher_chain()
