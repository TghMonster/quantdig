import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List

import aiosqlite

from .models.paper import Paper

_DB_DIR = Path(__file__).parent.parent.parent
DB_PATH = str(_DB_DIR / os.getenv("QUANTDIG_DB_PATH", "quantdig.db"))


def row_to_paper(row) -> Paper:
    return Paper(
        id=row["id"],
        title=row["title"],
        authors=json.loads(row["authors"]),
        abstract=row["abstract"],
        summary=row["summary"],
        url=row["url"],
        pdf_url=row["pdf_url"],
        source=row["source"],
        published_date=datetime.fromisoformat(row["published_date"]) if row["published_date"] else None,
        categories=json.loads(row["categories"]) if row["categories"] else [],
        keywords=json.loads(row["keywords"]) if row["keywords"] else [],
        citation_count=row["citation_count"],
    )


async def get_connection():
    conn = await aiosqlite.connect(DB_PATH)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA journal_mode=WAL")
    await conn.execute("PRAGMA busy_timeout=5000")
    await conn.execute("PRAGMA foreign_keys=ON")
    return conn


async def init_db():
    try:
        conn = await get_connection()
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS papers (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                authors TEXT NOT NULL,
                abstract TEXT,
                summary TEXT,
                url TEXT,
                pdf_url TEXT,
                source TEXT NOT NULL,
                published_date TEXT,
                categories TEXT,
                keywords TEXT,
                citation_count INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS search_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                results TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_search_cache_query_created 
            ON search_cache(query, created_at)
        """)
        await conn.commit()
        await conn.close()
    except Exception as e:
        raise RuntimeError(f"Failed to initialize database: {e}") from e


async def save_paper(paper: Paper):
    try:
        conn = await get_connection()
        await conn.execute(
            """INSERT OR REPLACE INTO papers
               (id, title, authors, abstract, summary, url, pdf_url, source, published_date, categories, keywords, citation_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                paper.id,
                paper.title,
                json.dumps([a.model_dump() for a in paper.authors]),
                paper.abstract,
                paper.summary,
                paper.url,
                paper.pdf_url,
                paper.source,
                paper.published_date.isoformat() if paper.published_date else None,
                json.dumps(paper.categories),
                json.dumps(paper.keywords),
                paper.citation_count,
            ),
        )
        await conn.commit()
        await conn.close()
    except Exception as e:
        raise RuntimeError(f"Failed to save paper {paper.id}: {e}") from e


async def get_paper(paper_id: str) -> Optional[Paper]:
    try:
        conn = await get_connection()
        cursor = await conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,))
        row = await cursor.fetchone()
        await conn.close()
        if row:
            return row_to_paper(row)
        return None
    except Exception as e:
        raise RuntimeError(f"Failed to get paper {paper_id}: {e}") from e


async def get_cached_search(query: str) -> Optional[List[Paper]]:
    try:
        conn = await get_connection()
        cutoff = (datetime.utcnow() - timedelta(hours=24)).isoformat()
        cursor = await conn.execute(
            "SELECT results FROM search_cache WHERE query = ? AND created_at >= ? ORDER BY created_at DESC LIMIT 1",
            (query, cutoff),
        )
        row = await cursor.fetchone()
        await conn.close()
        if row:
            return [Paper(**p) for p in json.loads(row["results"])]
        return None
    except Exception as e:
        raise RuntimeError(f"Failed to get cached search for '{query}': {e}") from e


async def cache_search(query: str, papers: List[Paper]):
    try:
        conn = await get_connection()
        await conn.execute(
            "INSERT INTO search_cache (query, results) VALUES (?, ?)",
            (query, json.dumps([p.model_dump() for p in papers])),
        )
        await conn.commit()
        await conn.close()
    except Exception as e:
        raise RuntimeError(f"Failed to cache search for '{query}': {e}") from e


async def clear_cache():
    try:
        conn = await get_connection()
        await conn.execute("DELETE FROM search_cache")
        await conn.commit()
        await conn.close()
    except Exception as e:
        raise RuntimeError(f"Failed to clear cache: {e}") from e


async def update_paper_summary(paper_id: str, summary: str):
    try:
        conn = await get_connection()
        await conn.execute(
            "UPDATE papers SET summary = ? WHERE id = ?",
            (summary, paper_id),
        )
        await conn.commit()
        await conn.close()
    except Exception as e:
        raise RuntimeError(f"Failed to update summary for paper {paper_id}: {e}") from e


async def get_all_papers() -> List[Paper]:
    try:
        conn = await get_connection()
        cursor = await conn.execute("SELECT * FROM papers ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        await conn.close()
        papers = []
        for row in rows:
            papers.append(row_to_paper(row))
        return papers
    except Exception as e:
        raise RuntimeError(f"Failed to get all papers: {e}") from e