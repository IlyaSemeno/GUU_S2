#!/usr/bin/env python3
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import init_database, create_tables, check_tables_exist

def main():
    print("🔧 Инициализация базы данных")
    print("=" * 40)
    if check_tables_exist():
        print("⚠️ Таблицы уже существуют.")
        resp = input("Пересоздать? (y/N): ")
        if resp.lower() != 'y':
            print("❌ Отмена")
            return
    success = create_tables()
    if success:
        print("✅ База данных инициализирована.")
    else:
        print("❌ Ошибка.")
        sys.exit(1)

if __name__ == "__main__":
    main()