from quantdig.backend.llm.client import LLMClient


def test_prompt_assets_are_packaged() -> None:
    client = LLMClient(provider="ollama")
    assert "paper_summary" in client._skills_cache


def test_model_can_be_configured_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    client = LLMClient(provider="openai", api_key="test-key")
    assert client.model == "test-model"
