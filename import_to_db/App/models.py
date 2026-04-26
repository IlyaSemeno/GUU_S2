from sqlalchemy import Column, Integer, String, Text, DateTime, Date, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

class Author(Base):
    __tablename__ = 'author'

    id = Column(Integer, primary_key=True)
    given = Column(String)               # имя
    family = Column(String)               # фамилия
    fullname = Column(String, nullable=False)  # полное имя
    orcid = Column(String, unique=True)   # ORCID
    affiliation = Column(String)           # аффилиация
    created_at = Column(DateTime, server_default=func.now())

    article_links = relationship("ArticleAuthor", back_populates="author", cascade="all, delete-orphan")


class Article(Base):
    __tablename__ = 'article'

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    abstract = Column(Text)
    doi = Column(String, unique=True)
    pdf_url = Column(String)
    source_url = Column(String)
    created_at = Column(DateTime, server_default=func.now())
    publication_date = Column(Date)
    has_pdf = Column(Boolean, default=False)
    author_str = Column(String)            # строка с авторами (как в исходном источнике)
    publisher = Column(String)              # издательство
    journal = Column(String)                # журнал
    keyword = Column(String)                # ключевые слова
    area = Column(String)                   # область науки

    author_links = relationship("ArticleAuthor", back_populates="article", cascade="all, delete-orphan")


class ArticleAuthor(Base):
    __tablename__ = 'article_author'

    id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('article.id', ondelete='CASCADE'))
    author_id = Column(Integer, ForeignKey('author.id', ondelete='CASCADE'))
    created_at = Column(DateTime, server_default=func.now())

    article = relationship("Article", back_populates="author_links")
    author = relationship("Author", back_populates="article_links")