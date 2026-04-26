from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os
import time

load_dotenv()

SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")
if not SQLALCHEMY_DATABASE_URL:
    SQLALCHEMY_DATABASE_URL = "postgresql://admin:admin123@localhost:5432/research_db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def wait_for_database(max_retries=30, delay=2):
    print("⏳ Ожидание готовности базы данных...")
    for i in range(max_retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("✅ База данных готова")
            return True
        except Exception as e:
            if i < max_retries - 1:
                print(f"⏳ Попытка {i+1}/{max_retries} не удалась, повтор через {delay} сек...")
                time.sleep(delay)
            else:
                print(f"❌ Не удалось подключиться: {e}")
                raise
    return False

def check_tables_exist():
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"📊 Найдено таблиц: {len(tables)}")
        return len(tables) > 0
    except Exception as e:
        print(f"⚠️ Ошибка при проверке таблиц: {e}")
        return False

def create_tables():
    try:
        print("🔨 Создание таблиц...")
        Base.metadata.create_all(bind=engine)
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        print(f"✅ Таблицы созданы: {tables}")
        return True
    except Exception as e:
        print(f"❌ Ошибка создания таблиц: {e}")
        return False

def init_database(auto_create=True):
    try:
        wait_for_database()
        tables_exist = check_tables_exist()
        if not tables_exist and auto_create:
            print("📝 Таблицы не найдены, создаём...")
            return create_tables()
        elif tables_exist:
            print("✅ Таблицы уже существуют.")
            return True
        else:
            print("⚠️ Таблицы не существуют и auto_create=False")
            return False
    except Exception as e:
        print(f"❌ Ошибка инициализации: {e}")
        return False

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()