import logging
import httpx
from typing import List, Optional
from datetime import datetime

from ..models.paper import Paper, PaperAuthor

logger = logging.getLogger(__name__)

SEMANTIC_SCHOLAR_API = "https://api.semanticscholar.org/graph/v1"


def _sanitize_text(text: str) -> str:
    if not text:
        return ""
    return text.replace("\x00", "")


async def search_semantic_scholar(query: str, max_results: int = 10) -> List[Paper]:
    try:
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,authors,abstract,url,externalIds,publicationDate,citationCount,categories",
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{SEMANTIC_SCHOLAR_API}/paper/search",
                params=params,
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()

        papers = []
        for paper_data in data.get("data", []):
            published_date = None
            if paper_data.get("publicationDate"):
                try:
                    published_date = datetime.fromisoformat(paper_data["publicationDate"])
                except (ValueError, TypeError):
                    pass

            authors = []
            for author in paper_data.get("authors", []):
                name = _sanitize_text(author.get("name", "Unknown"))
                authors.append(PaperAuthor(name=name))

            paper = Paper(
                id=_sanitize_text(paper_data.get("paperId", "")),
                title=_sanitize_text(paper_data.get("title", "")),
                authors=authors,
                abstract=_sanitize_text(paper_data.get("abstract", "")),
                url=_sanitize_text(paper_data.get("url", "")),
                source="semantic_scholar",
                published_date=published_date,
                citation_count=paper_data.get("citationCount"),
                categories=paper_data.get("categories", []),
            )
            papers.append(paper)

        return papers
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            logger.warning("Semantic Scholar rate limit exceeded (429). Try again later.")
        elif e.response.status_code == 503:
            logger.warning("Semantic Scholar service unavailable (503).")
        else:
            logger.error(f"Semantic Scholar HTTP error: {e}")
        raise
    except httpx.TimeoutException as e:
        logger.error(f"Semantic Scholar request timed out: {e}")
        raise
    except httpx.ConnectError as e:
        logger.error(f"Semantic Scholar connection error: {e}")
        raise


async def get_semantic_scholar_paper(paper_id: str) -> Optional[Paper]:
    try:
        params = {
            "fields": "title,authors,abstract,url,externalIds,publicationDate,citationCount,categories",
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{SEMANTIC_SCHOLAR_API}/paper/{paper_id}",
                params=params,
                timeout=30.0,
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()

        published_date = None
        if data.get("publicationDate"):
            try:
                published_date = datetime.fromisoformat(data["publicationDate"])
            except (ValueError, TypeError):
                pass

        authors = []
        for author in data.get("authors", []):
            name = _sanitize_text(author.get("name", "Unknown"))
            authors.append(PaperAuthor(name=name))

        return Paper(
            id=_sanitize_text(data.get("paperId", "")),
            title=_sanitize_text(data.get("title", "")),
            authors=authors,
            abstract=_sanitize_text(data.get("abstract", "")),
            url=_sanitize_text(data.get("url", "")),
            source="semantic_scholar",
            published_date=published_date,
            citation_count=data.get("citationCount"),
            categories=data.get("categories", []),
        )
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            logger.warning("Semantic Scholar rate limit exceeded (429).")
        elif e.response.status_code == 503:
            logger.warning("Semantic Scholar service unavailable (503).")
        else:
            logger.error(f"Semantic Scholar HTTP error for paper {paper_id}: {e}")
        return None
    except httpx.TimeoutException as e:
        logger.error(f"Semantic Scholar request timed out for paper {paper_id}: {e}")
        return None
    except httpx.ConnectError as e:
        logger.error(f"Semantic Scholar connection error for paper {paper_id}: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error getting Semantic Scholar paper {paper_id}: {e}")
        return None