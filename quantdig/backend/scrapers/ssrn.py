import logging
import asyncio
import hashlib
import httpx
import urllib.parse
from typing import List, Optional
from bs4 import BeautifulSoup

from ..models.paper import Paper, PaperAuthor

logger = logging.getLogger(__name__)

SSRN_BASE_URL = "https://papers.ssrn.com"


async def search_ssrn(query: str, max_results: int = 10) -> List[Paper]:
    try:
        encoded_query = urllib.parse.quote(query)
        search_url = f"{SSRN_BASE_URL}/sol3/search.cfm?abstract=&query={encoded_query}&searchType=all"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        async with httpx.AsyncClient(follow_redirects=True) as client:
            response = await client.get(search_url, headers=headers, timeout=30.0)
            response.raise_for_status()

        try:
            soup = BeautifulSoup(response.text, "lxml")
        except Exception:
            soup = BeautifulSoup(response.text, "html.parser")
        papers = []

        result_rows = soup.select("tr.resultRow") or soup.select("tr[class*=result]")
        for row in result_rows[:max_results]:
            link = row.select_one("a[href*='abstract=']") or row.select_one("a[href*='sol3/papers']")
            if not link:
                continue

            paper_id = link.get("href", "").split("abstract=")[-1].split("&")[0] if "abstract=" in link.get("href", "") else hashlib.sha256(link.get("href", "").encode()).hexdigest()[:16]
            title = link.get_text(strip=True) or "Unknown Title"
            paper_url = f"{SSRN_BASE_URL}/abstract={paper_id}" if paper_id else link.get("href", "")

            author_spans = row.select("span[class*=author]")
            authors = []
            for span in author_spans:
                name = span.get_text(strip=True)
                if name:
                    authors.append(PaperAuthor(name=name))

            abstract_div = row.select_one("div[class*=abstract]") or row.select_one("p[class*=abstract]")
            abstract = abstract_div.get_text(strip=True) if abstract_div else ""

            paper = Paper(
                id=f"ssrn_{paper_id}",
                title=title,
                authors=authors if authors else [PaperAuthor(name="Unknown")],
                abstract=abstract,
                url=paper_url,
                source="ssrn",
            )
            papers.append(paper)

        await asyncio.sleep(1)
        return papers
    except httpx.HTTPStatusError as e:
        logger.error(f"SSRN search HTTP error: {e}")
        raise
    except httpx.TimeoutException as e:
        logger.error(f"SSRN search timed out: {e}")
        raise
    except httpx.ConnectError as e:
        logger.error(f"SSRN connection error: {e}")
        raise


async def get_ssrn_paper(abstract_id: str) -> Optional[Paper]:
    try:
        url = f"{SSRN_BASE_URL}/abstract={abstract_id}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        async with httpx.AsyncClient(follow_redirects=True) as client:
            response = await client.get(url, headers=headers, timeout=30.0)
            if response.status_code != 200:
                return None
            response.raise_for_status()

        try:
            soup = BeautifulSoup(response.text, "lxml")
        except Exception:
            soup = BeautifulSoup(response.text, "html.parser")
        title_tag = soup.select_one("h1") or soup.select_one("title")
        title = title_tag.get_text(strip=True) if title_tag else "Unknown Title"

        author_tags = soup.select("[class*=author]")
        authors = []
        for tag in author_tags:
            name = tag.get_text(strip=True)
            if name and len(name) > 2:
                authors.append(PaperAuthor(name=name))

        abstract_tag = soup.select_one("div[class*=abstract]") or soup.select_one("section[class*=abstract]") or soup.select_one("p[class*=abstract]")
        abstract = abstract_tag.get_text(strip=True) if abstract_tag else ""

        await asyncio.sleep(1)
        return Paper(
            id=f"ssrn_{abstract_id}",
            title=title,
            authors=authors if authors else [PaperAuthor(name="Unknown")],
            abstract=abstract,
            url=url,
            source="ssrn",
        )
    except httpx.HTTPStatusError as e:
        logger.error(f"SSRN paper lookup HTTP error for {abstract_id}: {e}")
        return None
    except httpx.TimeoutException as e:
        logger.error(f"SSRN paper lookup timed out for {abstract_id}: {e}")
        return None
    except httpx.ConnectError as e:
        logger.error(f"SSRN connection error for {abstract_id}: {e}")
        return None
    except Exception as e:
        logger.error(f"SSRN paper lookup failed for {abstract_id}: {e}")
        return None