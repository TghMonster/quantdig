from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime

VALID_SOURCES = {"arxiv", "semantic_scholar", "ssrn"}
VALID_CAPABILITIES = {
    "paper_summary",
    "strategy_extraction",
    "backtest_idea",
    "literature_gap",
    "rules_extraction",
    "pseudo_code_generation",
    "multi_paper_synthesis",
    "methodology_comparison",
}
VALID_PROVIDERS = {"openai", "anthropic", "groq", "ollama"}


class PaperAuthor(BaseModel):
    name: str
    affiliation: Optional[str] = None


class Paper(BaseModel):
    id: str
    title: str
    authors: List[PaperAuthor]
    abstract: str
    summary: Optional[str] = None
    url: str
    pdf_url: Optional[str] = None
    source: str
    published_date: Optional[datetime] = None
    categories: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    citation_count: Optional[int] = None


class SearchQuery(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    max_results: int = Field(default=10, ge=1, le=100)
    sources: List[str] = Field(default=["arxiv", "semantic_scholar"])

    @field_validator("sources")
    @classmethod
    def validate_sources(cls, v):
        for item in v:
            if item not in VALID_SOURCES:
                raise ValueError(f"Invalid source '{item}'. Must be one of: {VALID_SOURCES}")
        return v


class SearchResult(BaseModel):
    papers: List[Paper]
    total_found: int
    query: str
    errors: List[dict] = Field(default_factory=list)


class SummarizeRequest(BaseModel):
    paper_id: str
    capability: str = Field(default="paper_summary")
    provider: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = Field(default=None, repr=False)
    api_base: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None

    @field_validator("capability")
    @classmethod
    def validate_capability(cls, v):
        if v not in VALID_CAPABILITIES:
            raise ValueError(f"Invalid capability '{v}'. Must be one of: {VALID_CAPABILITIES}")
        return v

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        if v is not None and v not in VALID_PROVIDERS:
            raise ValueError(f"Invalid provider '{v}'. Must be one of: {VALID_PROVIDERS}")
        return v


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    provider: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = Field(default=None, repr=False)
    api_base: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        if v is not None and v not in VALID_PROVIDERS:
            raise ValueError(f"Invalid provider '{v}'. Must be one of: {VALID_PROVIDERS}")
        return v


class SummarizeResponse(BaseModel):
    paper_id: str
    capability: str
    content: str


class LLMConfig(BaseModel):
    provider: str = Field(default="openai")
    model: Optional[str] = None
    api_key: Optional[str] = Field(default=None, repr=False)
    api_base: Optional[str] = None

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v):
        if v not in VALID_PROVIDERS:
            raise ValueError(f"Invalid provider '{v}'. Must be one of: {VALID_PROVIDERS}")
        return v


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"