from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import os

# Импорт роутеров
import authors
import articles

# Импорт моделей для Starlette Admin
from models import Author, Article, ArticleAuthor
from starlette_admin.contrib.sqla import Admin, ModelView
from database import engine, init_database

app = FastAPI(
    title="University Research Management System (Simplified)",
    version="4.0.0",
    description="Система управления авторами и статьями",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Инициализация БД при запуске (если AUTO_CREATE_TABLES=true)
auto_create = os.getenv("AUTO_CREATE_TABLES", "false").lower() == "true"
if auto_create:
    print("🔄 Автоматическое создание таблиц включено")
    init_database(auto_create=True)

# Админ-панель
admin = Admin(engine, title="Admin Panel")
admin.add_view(ModelView(Author))
admin.add_view(ModelView(Article))
admin.add_view(ModelView(ArticleAuthor))
admin.mount_to(app)

# Подключение роутеров
app.include_router(authors.router)
app.include_router(articles.router)

@app.get("/")
def read_root():
    return {
        "message": "Добро пожаловать в систему управления авторами и статьями",
        "version": "4.0.0",
        "docs": "/api/docs",
        "admin": "/admin",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
def health_check():
    from database import check_tables_exist
    try:
        db_status = "healthy" if check_tables_exist() else "tables_missing"
        return {"status": "healthy", "database": db_status}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")