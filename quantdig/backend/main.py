from __future__ import annotations

import os
import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db, save_paper, get_paper, get_cached_search, cache_search, update_paper_summary, get_all_papers
from .llm.client import LLMClient
from .models.paper import Paper, SearchQuery, SearchResult, SummarizeRequest, SummarizeResponse, AskRequest, HealthResponse
from .scrapers import arxiv as arxiv_scraper
from .scrapers import semantic as semantic_scraper
from .scrapers import ssrn as ssrn_scraper

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "30"))
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))
_rate_limits: dict[str, list[float]] = {}


def _check_rate_limit(client_ip: str) -> bool:
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW
    if client_ip not in _rate_limits:
        _rate_limits[client_ip] = []
    _rate_limits[client_ip] = [t for t in _rate_limits[client_ip] if t > window_start]
    if len(_rate_limits[client_ip]) >= RATE_LIMIT_REQUESTS:
        return False
    _rate_limits[client_ip].append(now)
    return True


def _search_cache_key(query: SearchQuery) -> str:
    return json.dumps(
        {
            "max_results": query.max_results,
            "query": query.query,
            "sources": sorted(query.sources),
        },
        sort_keys=True,
        separators=(",", ":"),
    )


async def rate_limit_dependency(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    if not _check_rate_limit(client_ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please wait before making more requests.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="QuantDig API",
    description="AI Research Assistant for Quantitative Trading & Finance",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _build_llm_client(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> LLMClient:
    if provider:
        return LLMClient(
            provider=provider,
            model=model,
            api_key=api_key,
            api_base=api_base,
        )
    provider = os.getenv("LLM_PROVIDER", "openai")
    return LLMClient(provider=provider)


@app.get("/health", response_model=HealthResponse)
async def health():
    try:
        from .db import get_connection
        conn = await get_connection()
        await conn.execute("SELECT 1")
        await conn.close()
        return HealthResponse(status="ok", version="0.1.0")
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable: database connection failed")


@app.get("/")
async def root():
    try:
        return {"message": "QuantDig API - AI Research Assistant for Quantitative Trading", "version": "0.1.0"}
    except Exception as e:
        logger.error(f"Root endpoint failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/papers", response_model=List[Paper])
async def list_papers():
    return await get_all_papers()


@app.post("/search", response_model=SearchResult, dependencies=[Depends(rate_limit_dependency)])
async def search_papers(query: SearchQuery):
    cache_key = _search_cache_key(query)
    cached = await get_cached_search(cache_key)
    if cached:
        return SearchResult(papers=cached, total_found=len(cached), query=query.query)

    all_papers = []
    seen_ids = set()
    errors = []

    if "arxiv" in query.sources:
        try:
            arxiv_papers = await asyncio.to_thread(arxiv_scraper.search_arxiv, query.query, query.max_results)
            for p in arxiv_papers:
                if p.id not in seen_ids:
                    seen_ids.add(p.id)
                    all_papers.append(p)
                    await save_paper(p)
        except Exception as e:
            logger.warning(f"ArXiv search failed: {e}")
            errors.append({"source": "arxiv", "error": str(e)})

    if "semantic_scholar" in query.sources:
        try:
            semantic_papers = await semantic_scraper.search_semantic_scholar(query.query, query.max_results)
            for p in semantic_papers:
                if p.id not in seen_ids:
                    seen_ids.add(p.id)
                    all_papers.append(p)
                    await save_paper(p)
        except Exception as e:
            logger.warning(f"Semantic Scholar search failed: {e}")
            errors.append({"source": "semantic_scholar", "error": str(e)})

    if "ssrn" in query.sources:
        try:
            ssrn_papers = await ssrn_scraper.search_ssrn(query.query, query.max_results)
            for p in ssrn_papers:
                if p.id not in seen_ids:
                    seen_ids.add(p.id)
                    all_papers.append(p)
                    await save_paper(p)
        except Exception as e:
            logger.warning(f"SSRN search failed: {e}")
            errors.append({"source": "ssrn", "error": str(e)})

    await cache_search(cache_key, all_papers)
    return SearchResult(papers=all_papers, total_found=len(all_papers), query=query.query, errors=errors)


@app.get("/papers/{paper_id}", response_model=Paper)
async def get_paper_detail(paper_id: str):
    paper = await get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@app.post("/summarize", response_model=SummarizeResponse, dependencies=[Depends(rate_limit_dependency)])
async def summarize_paper(request: SummarizeRequest):
    paper = await get_paper(request.paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    client = _build_llm_client(
        provider=request.provider,
        model=request.model,
        api_key=request.api_key,
        api_base=request.api_base,
    )
    paper_content = f"Title: {paper.title}\n\nAbstract: {paper.abstract}"

    try:
        summary = await asyncio.wait_for(
            client.summarize(
                paper_content,
                request.capability,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            ),
            timeout=120.0,
        )
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Summarization timed out after 120 seconds")

    await update_paper_summary(request.paper_id, summary)
    return SummarizeResponse(
        paper_id=request.paper_id,
        capability=request.capability,
        content=summary,
    )


@app.post("/ask", dependencies=[Depends(rate_limit_dependency)])
async def ask_question(request: AskRequest):
    client = _build_llm_client(
        provider=request.provider,
        model=request.model,
        api_key=request.api_key,
        api_base=request.api_base,
    )

    try:
        response = await asyncio.wait_for(
            client.query(
                request.question,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            ),
            timeout=120.0,
        )
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Query timed out after 120 seconds")

    return {"question": request.question, "answer": response}


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    try:
        uvicorn.run("quantdig.backend.main:app", host=host, port=port, reload=True)
    except Exception:
        uvicorn.run("backend.main:app", host=host, port=port, reload=True)
