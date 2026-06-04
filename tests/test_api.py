from fastapi.testclient import TestClient

from quantdig.backend import db
from quantdig.backend.main import _search_cache_key, app
from quantdig.backend.models.paper import SearchQuery


def test_health_and_validation(tmp_path) -> None:
    db.DB_PATH = str(tmp_path / "quantdig-test.db")

    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/papers").json() == []

        response = client.post(
            "/search",
            json={"query": "x", "sources": ["invalid"]},
        )
        assert response.status_code == 422


def test_search_cache_key_covers_search_options() -> None:
    first = SearchQuery(query="momentum", max_results=5, sources=["arxiv", "ssrn"])
    reordered = SearchQuery(query="momentum", max_results=5, sources=["ssrn", "arxiv"])
    different_limit = SearchQuery(query="momentum", max_results=10, sources=["arxiv", "ssrn"])

    assert _search_cache_key(first) == _search_cache_key(reordered)
    assert _search_cache_key(first) != _search_cache_key(different_limit)
