from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from typing import List, Optional
from database import get_db
import models
import schemas

router = APIRouter(prefix="/authors", tags=["authors"])

def normalize_orcid(orcid: Optional[str]) -> Optional[str]:
    """Приводит ORCID к единому формату или возвращает None для пустых значений."""
    if not orcid:
        return None
    orcid = orcid.strip()
    if orcid.startswith(("http://", "https://")):
        orcid = orcid.rstrip('/').split('/')[-1]
    return orcid

@router.post("/", response_model=schemas.AuthorResponse, status_code=201)
def create_author(author: schemas.AuthorCreate, db: Session = Depends(get_db)):
    author_dict = author.dict(exclude_unset=True)
    if "orcid" in author_dict:
        author_dict["orcid"] = normalize_orcid(author_dict["orcid"])
    db_author = models.Author(**author_dict)
    db.add(db_author)
    try:
        db.commit()
        db.refresh(db_author)
        return db_author
    except IntegrityError as e:
        db.rollback()
        if "orcid" in str(e.orig):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Автор с таким ORCID уже существует"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ошибка целостности данных: {str(e.orig)}"
        )

@router.get("/", response_model=List[schemas.AuthorResponse])
def read_authors(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    fullname: Optional[str] = None,
    orcid: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Author)
    if fullname:
        query = query.filter(models.Author.fullname.ilike(f"%{fullname}%"))
    if orcid:
        orcid_norm = normalize_orcid(orcid)
        query = query.filter(models.Author.orcid == orcid_norm)
    authors = query.offset(skip).limit(limit).all()
    return authors

@router.get("/{author_id}", response_model=schemas.AuthorWithArticles)
def read_author(author_id: int, db: Session = Depends(get_db)):
    author = db.query(models.Author).options(
        joinedload(models.Author.article_links).joinedload(models.ArticleAuthor.article)
    ).filter(models.Author.id == author_id).first()
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    articles = [link.article for link in author.article_links]
    author_data = schemas.AuthorWithArticles.from_orm(author)
    author_data.articles = articles
    return author_data

@router.put("/{author_id}", response_model=schemas.AuthorResponse)
def update_author(author_id: int, author: schemas.AuthorCreate, db: Session = Depends(get_db)):
    db_author = db.query(models.Author).filter(models.Author.id == author_id).first()
    if not db_author:
        raise HTTPException(status_code=404, detail="Author not found")
    author_dict = author.dict(exclude_unset=True)
    if "orcid" in author_dict:
        author_dict["orcid"] = normalize_orcid(author_dict["orcid"])
    for key, value in author_dict.items():
        setattr(db_author, key, value)
    try:
        db.commit()
        db.refresh(db_author)
        return db_author
    except IntegrityError as e:
        db.rollback()
        if "orcid" in str(e.orig):
            raise HTTPException(status_code=400, detail="Автор с таким ORCID уже существует")
        raise HTTPException(status_code=400, detail=str(e.orig))

@router.delete("/{author_id}")
def delete_author(author_id: int, db: Session = Depends(get_db)):
    db_author = db.query(models.Author).filter(models.Author.id == author_id).first()
    if not db_author:
        raise HTTPException(status_code=404, detail="Author not found")
    db.delete(db_author)
    db.commit()
    return {"message": "Author deleted successfully"}