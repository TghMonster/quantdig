import logging
import arxiv
from typing import List, Optional

from ..models.paper import Paper, PaperAuthor

logger = logging.getLogger(__name__)


def _sanitize_text(text: str, max_len: int) -> str:
    cleaned = text.replace("\x00", "").replace("\r", " ").replace("\n", " ").replace("\t", " ")
    cleaned = " ".join(cleaned.split())
    return cleaned[:max_len]


def search_arxiv(query: str, max_results: int = 10) -> List[Paper]:
    try:
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.Relevance,
        )

        papers = []
        client = arxiv.Client()

        for result in client.results(search):
            try:
                paper = Paper(
                    id=result.entry_id,
                    title=_sanitize_text(result.title, 1000),
                    authors=[PaperAuthor(name=_sanitize_text(a.name, 500)) for a in result.authors],
                    abstract=_sanitize_text(result.summary, 5000),
                    url=result.entry_id,
                    pdf_url=result.pdf_url,
                    source="arxiv",
                    published_date=result.published,
                    categories=result.categories if hasattr(result, "categories") else [],
                )
                papers.append(paper)
            except Exception as e:
                logger.warning(f"Failed to parse arxiv result: {e}")

        return papers
    except (arxiv.ArxivError, arxiv.HTTPError, arxiv.UnexpectedEmptyPageError) as e:
        logger.error(f"ArXiv search failed: {e}")
        raise


def get_arxiv_paper_by_id(arxiv_id: str) -> Optional[Paper]:
    try:
        search = arxiv.Search(id_list=[arxiv_id])
        client = arxiv.Client()

        for result in client.results(search):
            return Paper(
                id=result.entry_id,
                title=_sanitize_text(result.title, 1000),
                authors=[PaperAuthor(name=_sanitize_text(a.name, 500)) for a in result.authors],
                abstract=_sanitize_text(result.summary, 5000),
                url=result.entry_id,
                pdf_url=result.pdf_url,
                source="arxiv",
                published_date=result.published,
                categories=result.categories if hasattr(result, "categories") else [],
            )

        return None
    except (arxiv.ArxivError, arxiv.HTTPError, arxiv.UnexpectedEmptyPageError) as e:
        logger.error(f"ArXiv paper lookup failed for {arxiv_id}: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error in arxiv paper lookup for {arxiv_id}: {e}")
        return None
