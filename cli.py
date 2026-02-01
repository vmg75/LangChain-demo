#!/usr/bin/env python3
"""CLI интерфейс для цепочки обработки новостей."""

import argparse
import sys
from pathlib import Path

from news_pipeline.chain import run_pipeline


def main():
    """Главная функция CLI."""
    parser = argparse.ArgumentParser(
        description="Цепочка обработки новостей с использованием LangChain",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  python cli.py -q "искусственный интеллект"
  python cli.py -q "новости технологий" -d 14 -o report.md
  python cli.py --query "политика" --days 7 --api-key YOUR_API_KEY
        """
    )
    
    parser.add_argument(
        "-q", "--query",
        required=True,
        help="Запрос пользователя для поиска новостей (обязательный)"
    )
    
    parser.add_argument(
        "-d", "--days",
        type=int,
        default=7,
        help="Период для поиска новостей в днях (по умолчанию: 7)"
    )
    
    parser.add_argument(
        "-o", "--output",
        type=str,
        help="Путь для сохранения markdown отчета (опционально)"
    )
    
    parser.add_argument(
        "--api-key",
        type=str,
        help="OpenAI API ключ (опционально, если не указан - берется из .env)"
    )
    
    args = parser.parse_args()
    
    # Выводим информацию о запуске
    print("=" * 60)
    print("Цепочка обработки новостей")
    print("=" * 60)
    print(f"Запрос: {args.query}")
    print(f"Период: {args.days} дней")
    print()
    
    try:
        # Запускаем цепочку с выводом прогресса
        print("Этап 1/4: Анализ запроса и генерация поискового запроса...")
        result = run_pipeline(
            user_query=args.query,
            days=args.days,
            api_key=args.api_key
        )
        
        # Извлекаем результаты
        markdown_report = result.get("markdown_report", "")
        total_articles = result.get("metadata", {}).get("total_articles", 0)
        search_query = result.get("search_query", "")
        total_news = result.get("metadata", {}).get("total_news", 0)
        
        print(f"✓ Поисковый запрос сгенерирован: {search_query}")
        print(f"✓ Найдено новостей: {total_news}")
        print(f"✓ Создано резюме: {total_articles}")
        print()
        
        # Выводим отчет
        print("=" * 60)
        print("MARKDOWN ОТЧЕТ")
        print("=" * 60)
        print(markdown_report)
        print("=" * 60)
        
        # Сохраняем в файл, если указан путь
        if args.output:
            output_path = Path(args.output)
            output_path.write_text(markdown_report, encoding="utf-8")
            print(f"\nОтчет сохранен в: {output_path.absolute()}")
        
        return 0
        
    except ValueError as e:
        print(f"Ошибка валидации: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Ошибка при выполнении: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
