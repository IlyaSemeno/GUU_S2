from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from database import get_db
import models
import schemas

router = APIRouter(prefix="/articles", tags=["articles"])

@router.post("/", response_model=schemas.ArticleResponse, status_code=201)
def create_article(article: schemas.ArticleCreate, db: Session = Depends(get_db)):
    db_article = models.Article(**article.dict(exclude_unset=True))
    db.add(db_article)
    db.commit()
    db.refresh(db_article)
    return db_article

@router.get("/", response_model=List[schemas.ArticleResponse])
def read_articles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    title: Optional[str] = None,
    doi: Optional[str] = None,
    journal: Optional[str] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Article)
    if title:
        query = query.filter(models.Article.title.ilike(f"%{title}%"))
    if doi:
        query = query.filter(models.Article.doi == doi)
    if journal:
        query = query.filter(models.Article.journal.ilike(f"%{journal}%"))
    if year:
        # Фильтр по году из publication_date
        query = query.filter(
            models.Article.publication_date.isnot(None),
            models.Article.publication_date >= f"{year}-01-01",
            models.Article.publication_date <= f"{year}-12-31"
        )
    articles = query.offset(skip).limit(limit).all()
    return articles

@router.get("/{article_id}", response_model=schemas.ArticleWithAuthors)
def read_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(models.Article).options(
        joinedload(models.Article.author_links).joinedload(models.ArticleAuthor.author)
    ).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    authors = [link.author for link in article.author_links]
    article_data = schemas.ArticleWithAuthors.from_orm(article)
    article_data.authors = authors
    return article_data

@router.put("/{article_id}", response_model=schemas.ArticleResponse)
def update_article(article_id: int, article: schemas.ArticleCreate, db: Session = Depends(get_db)):
    db_article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not db_article:
        raise HTTPException(status_code=404, detail="Article not found")
    for key, value in article.dict(exclude_unset=True).items():
        setattr(db_article, key, value)
    db.commit()
    db.refresh(db_article)
    return db_article

@router.delete("/{article_id}")
def delete_article(article_id: int, db: Session = Depends(get_db)):
    db_article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not db_article:
        raise HTTPException(status_code=404, detail="Article not found")
    db.delete(db_article)
    db.commit()
    return {"message": "Article deleted successfully"}

# ----- Управление связями статья-автор -----
@router.post("/{article_id}/authors/{author_id}")
def add_author_to_article(article_id: int, author_id: int, db: Session = Depends(get_db)):
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    author = db.query(models.Author).filter(models.Author.id == author_id).first()
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    existing = db.query(models.ArticleAuthor).filter_by(
        article_id=article_id, author_id=author_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Author already linked to this article")
    link = models.ArticleAuthor(article_id=article_id, author_id=author_id)
    db.add(link)
    db.commit()
    return {"message": "Author added to article"}

@router.delete("/{article_id}/authors/{author_id}")
def remove_author_from_article(article_id: int, author_id: int, db: Session = Depends(get_db)):
    link = db.query(models.ArticleAuthor).filter_by(
        article_id=article_id, author_id=author_id
    ).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    db.delete(link)
    db.commit()
    return {"message": "Author removed from article"}

@router.get("/{article_id}/authors", response_model=List[schemas.AuthorResponse])
def get_article_authors(article_id: int, db: Session = Depends(get_db)):
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    authors = [link.author for link in article.author_links]
    return authors