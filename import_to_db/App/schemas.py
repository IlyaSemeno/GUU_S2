from pydantic import BaseModel, Field, validator
from datetime import datetime, date
from typing import Optional, List

# ---------- Author ----------
class AuthorBase(BaseModel):
    given: Optional[str] = Field(None, max_length=100)
    family: Optional[str] = Field(None, max_length=100)
    fullname: str = Field(..., max_length=200)
    orcid: Optional[str] = Field(None, max_length=50)
    affiliation: Optional[str] = Field(None, max_length=1000)

class AuthorCreate(AuthorBase):
    pass

class AuthorResponse(AuthorBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True

# ---------- Article ----------
class ArticleBase(BaseModel):
    title: str = Field(..., max_length=500)
    abstract: Optional[str] = None
    doi: Optional[str] = Field(None, max_length=100)
    pdf_url: Optional[str] = Field(None, max_length=500)
    source_url: Optional[str] = Field(None, max_length=500)
    publication_date: Optional[date] = None
    has_pdf: Optional[bool] = False
    author_str: Optional[str] = Field(None, max_length=1000)
    publisher: Optional[str] = Field(None, max_length=200)
    journal: Optional[str] = Field(None, max_length=200)
    keyword: Optional[str] = Field(None, max_length=500)
    area: Optional[str] = Field(None, max_length=200)

class ArticleCreate(ArticleBase):
    pass

class ArticleResponse(ArticleBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True

# ---------- ArticleAuthor (связь) ----------
class ArticleAuthorBase(BaseModel):
    article_id: int
    author_id: int

class ArticleAuthorCreate(ArticleAuthorBase):
    pass

class ArticleAuthorResponse(ArticleAuthorBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True

# ---------- Расширенные ответы с вложенными объектами ----------
class AuthorWithArticles(AuthorResponse):
    articles: List[ArticleResponse] = []

class ArticleWithAuthors(ArticleResponse):
    authors: List[AuthorResponse] = []