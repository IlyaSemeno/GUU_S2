#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import check_tables_exist, wait_for_database
from sqlalchemy import inspect
from database import engine

def main():
    print("🔍 Проверка состояния базы данных")
    print("=" * 40)
    try:
        wait_for_database(max_retries=5, delay=2)
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        sys.exit(1)
    if check_tables_exist():
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"📊 Таблицы: {tables}")
        required = {'author', 'article', 'article_author'}
        missing = required - set(tables)
        if missing:
            print(f"❌ Отсутствуют таблицы: {missing}")
        else:
            print("✅ Все необходимые таблицы есть.")
    else:
        print("❌ Таблицы не найдены.")
        print("Запустите python init_db.py")

if __name__ == "__main__":
    main()