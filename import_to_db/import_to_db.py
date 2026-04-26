import time
import json
import os
import re
import codecs
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
import requests


# ================== НАСТРОЙКИ ==================

# Загрузка переменных окружения
load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL")  # твой API по умолчанию
REQUEST_DELAY = 0.5
CROSSREF_DELAY = 1.0

# Параметры импорта — меняешь только здесь
IMPORT_AREA = "physics"
IMPORT_KEYWORDS = "nano"
IMPORT_FROM_DATE = "2026-02-05"      # например "2026-03-01" или None
IMPORT_TO_DATE = "2026-02-05"        # например "2026-03-03" или None
IMPORT_MAX_RESULTS = 100


# ================== УТИЛИТЫ ==================


def remove_xml_tags(my_str: Optional[str]) -> str:
    if not my_str:
        return ""
    return re.sub(r"<[^>]+>", "", my_str)


def clean_text(text: str) -> str:
    replacements = {
        "&#xD;": "",
        "Abstract\n ": "",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()


def normalize_orcid(orcid: str) -> Optional[str]:
    if not orcid or not orcid.strip():
        return None
    orcid = orcid.strip()
    if orcid.startswith(("http://", "https://")):
        orcid = orcid.rstrip("/").split("/")[-1]
    return orcid


def api_get(endpoint: str, params: dict = None) -> Optional[Dict]:
    url = f"{API_BASE_URL}{endpoint}"
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Ошибка GET {url}: {e}")
        return None


def api_post(endpoint: str, data: dict) -> Optional[Dict]:
    url = f"{API_BASE_URL}{endpoint}"
    try:
        resp = requests.post(url, json=data, timeout=10)
        if resp.status_code in (200, 201):
            return resp.json()
        else:
            print(f"⚠️ Ошибка POST {url}: {resp.status_code} - {resp.text}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Ошибка POST {url}: {e}")
        return None


# ================== РАБОТА С CROSSREF ==================


def search_articles(
    kw_dict: Dict[str, str],
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    max_results: int = 999,
) -> List[Dict[str, Any]]:
    # Берем единственную пару area: keywords
    area, keywords = next(iter(kw_dict.items()))

    if not to_date:
        to_date = datetime.now()
    if not from_date:
        from_date = to_date - timedelta(days=2)

    from_date_str = from_date.strftime("%Y-%m-%d")
    to_date_str = to_date.strftime("%Y-%m-%d")

    filter_param = (
        f"from-pub-date:{from_date_str},"
        f"until-pub-date:{to_date_str},"
        f"type:journal-article"
    )

    url = (
        "https://api.crossref.org/works"
        f"?query={keywords}&filter={filter_param}&rows={max_results}"
    )

    articles: List[Dict[str, Any]] = []

    try:
        print(f"🔍 Запрос к Crossref: {url}")
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        items = data["message"]["items"]
        print(f"📊 Найдено статей в Crossref: {len(items)}")

        for item in items:
            title = item.get("title", ["No Title"])
            title = title[0] if title else "No Title"

            if re.search(r"issue", title, re.IGNORECASE):
                continue
            if re.search(r"Editorial", title, re.IGNORECASE):
                continue

            doi = item.get("DOI", "No DOI")

            published = item.get("published-online")
            published_date = None
            if published and "date-parts" in published:
                date_parts = list(published["date-parts"][0])
                try:
                    while len(date_parts) < 3:
                        date_parts.append(1)
                    published_date = datetime(
                        *[int(x) for x in date_parts[:3]]
                    ).strftime("%Y-%m-%d")
                except (TypeError, ValueError):
                    published_date = to_date.strftime("%Y-%m-%d")

            if not published_date:
                published_date = to_date.strftime("%Y-%m-%d")

            authors = item.get("author", [])
            author_names: List[str] = []
            author_final_list: List[Dict[str, Any]] = []

            for author in authors:
                given = author.get("given", "")
                family = author.get("family", "")
                fullname = (given + " " + family).strip()
                author_names.append(fullname)

                orcid = author.get("ORCID", "")

                # affiliation может быть пустым или разного формата, аккуратно вытаскиваем
                affiliation = ''
                try:
                    affiliation = author.get('affiliation', '')[0].get('name', '') + ' ' + author.get('affiliation', '')[0].get('place', '')[0]
                except:
                    affiliation = ''

                author_dict = {
                    "given": given,
                    "family": family,
                    "fullname": fullname,
                    "orcid": orcid,
                    "affiliation": affiliation,
                }
                author_final_list.append(author_dict)

            author_str = ", ".join(author_names) if author_names else "Unknown"

            abstract = remove_xml_tags(item.get("abstract", ""))
            pdf_url = ""
            source_url = item.get("URL", f"https://doi.org/{doi}" if doi != "No DOI" else "")
            has_pdf = False
            publisher = item.get("publisher", "")

            try:
                journal_list = item.get("container-title", [])
                journal = journal_list[0] if journal_list else ""
            except Exception:
                journal = ""

            article_data = {
                "title": title,
                "abstract": clean_text(abstract),
                "doi": doi,
                "pdf_url": pdf_url,
                "source_url": source_url,
                "publication_date": published_date,
                "has_pdf": has_pdf,
                "author_str": author_str,
                "publisher": publisher,
                "journal": journal,
                "keyword": keywords,
                "area": area,
                "author_list": author_final_list,
            }

            articles.append(article_data)

    except Exception as e:
        print(e)

    return articles


# ================== РАБОТА С ЛОКАЛЬНЫМ API ==================


def find_existing_article(doi: str) -> Optional[int]:
    if not doi or doi == "No DOI":
        return None
    result = api_get("/articles", params={"doi": doi})
    if result and isinstance(result, list) and len(result) > 0:
        return result[0]["id"]
    return None


def find_existing_author(author_data: dict) -> Optional[int]:
    orcid = normalize_orcid(author_data.get("orcid", ""))
    if orcid:
        result = api_get("/authors", params={"orcid": orcid})
        if result and isinstance(result, list) and len(result) > 0:
            return result[0]["id"]

    fullname = author_data.get("fullname")
    if fullname:
        result = api_get("/authors", params={"fullname": fullname})
        if result and isinstance(result, list) and len(result) > 0:
            return result[0]["id"]

    return None


def create_author(author_data: dict) -> Optional[int]:
    payload = {
        "given": author_data.get("given", ""),
        "family": author_data.get("family", ""),
        "fullname": author_data.get("fullname", ""),
        "orcid": normalize_orcid(author_data.get("orcid", "")),
        "affiliation": author_data.get("affiliation", ""),
    }
    payload = {k: v for k, v in payload.items() if v is not None}
    result = api_post("/authors/", payload)
    if result and "id" in result:
        return result["id"]
    return None


def create_article(article_data: dict) -> Optional[int]:
    payload = {k: v for k, v in article_data.items() if k != "author_list"}
    result = api_post("/articles/", payload)
    if result and "id" in result:
        return result["id"]
    return None


def link_author_to_article(article_id: int, author_id: int) -> bool:
    result = api_post(f"/articles/{article_id}/authors/{author_id}", {})
    return result is not None


# ================== ГЛАВНАЯ ФУНКЦИЯ ИМПОРТА ==================


def import_from_crossref(
    keywords_dict: Dict[str, str],
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
    max_results: int = 100,
) -> None:
    print(f"🔍 Запуск импорта для области: {list(keywords_dict.keys())[0]}")
    print(f"📅 Период: {from_date} - {to_date}")

    articles = search_articles(keywords_dict, from_date, to_date, max_results)
    print(f"📊 Получено статей: {len(articles)}")

    stats = {
        "total": len(articles),
        "new_articles": 0,
        "new_authors": 0,
        "links": 0,
        "skipped_articles": 0,
        "errors": [],
    }

    for idx, article in enumerate(articles, 1):
        print(f"\n--- Обработка статьи {idx}/{len(articles)}: {article['title'][:50]}...")

        existing_article_id = None
        if article["doi"] and article["doi"] != "No DOI":
            existing_article_id = find_existing_article(article["doi"])
            time.sleep(REQUEST_DELAY)

        if existing_article_id:
            print(f"⏩ Статья уже существует (ID {existing_article_id}), пропускаем создание.")
            article_id = existing_article_id
            stats["skipped_articles"] += 1
        else:
            article_id = create_article(article)
            time.sleep(REQUEST_DELAY)
            if not article_id:
                print("❌ Не удалось создать статью.")
                stats["errors"].append(
                    {"title": article["title"], "error": "create_article failed"}
                )
                continue
            stats["new_articles"] += 1
            print(f"✅ Статья создана, ID {article_id}")

        for author_data in article.get("author_list", []):
            existing_author_id = find_existing_author(author_data)
            time.sleep(REQUEST_DELAY)

            if existing_author_id:
                author_id = existing_author_id
                print(
                    f"👤 Автор {author_data['fullname']} уже существует (ID {author_id})"
                )
            else:
                author_id = create_author(author_data)
                time.sleep(REQUEST_DELAY)
                if not author_id:
                    print(
                        f"⚠️ Не удалось создать автора {author_data['fullname']}, пропускаем связь"
                    )
                    stats["errors"].append(
                        {
                            "author": author_data["fullname"],
                            "error": "create_author failed",
                        }
                    )
                    continue
                stats["new_authors"] += 1
                print(f"✅ Автор {author_data['fullname']} создан, ID {author_id}")

            if link_author_to_article(article_id, author_id):
                stats["links"] += 1
                print(f"🔗 Автор ID {author_id} привязан к статье ID {article_id}")
            else:
                print(
                    f"⚠️ Не удалось привязать автора ID {author_id} к статье {article_id}"
                )
                stats["errors"].append(
                    {
                        "article_id": article_id,
                        "author_id": author_id,
                        "error": "link failed",
                    }
                )

            time.sleep(REQUEST_DELAY)

        time.sleep(CROSSREF_DELAY)

    print("\n" + "=" * 50)
    print("📈 ИТОГОВАЯ СТАТИСТИКА")
    print(f"Всего статей обработано: {stats['total']}")
    print(f"Новых статей создано: {stats['new_articles']}")
    print(f"Пропущено (уже были): {stats['skipped_articles']}")
    print(f"Новых авторов создано: {stats['new_authors']}")
    print(f"Связей создано: {stats['links']}")
    if stats["errors"]:
        print(f"Ошибок: {len(stats['errors'])}")
        for e in stats["errors"][:5]:
            print(f" - {e}")
    print("=" * 50)


# ================== ЗАПУСК СКРИПТА ==================


if __name__ == "__main__":
    # Если заданы даты строками выше — превращаем в datetime
    from_dt = (
        datetime.strptime(IMPORT_FROM_DATE, "%Y-%m-%d")
        if IMPORT_FROM_DATE
        else None
    )
    to_dt = (
        datetime.strptime(IMPORT_TO_DATE, "%Y-%m-%d")
        if IMPORT_TO_DATE
        else None
    )

    keywords_dict = {IMPORT_AREA: IMPORT_KEYWORDS}
    import_from_crossref(
        keywords_dict,
        from_date=from_dt,
        to_date=to_dt,
        max_results=IMPORT_MAX_RESULTS,
    )
