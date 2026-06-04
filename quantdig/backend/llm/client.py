from __future__ import annotations

import os
import logging
import yaml
from typing import Optional
from pathlib import Path

import litellm

logger = logging.getLogger(__name__)

SKILLS_PATH = Path(__file__).parent / "prompts"

_PROMPT_FILES = [
    "quant_researcher.yaml",
    "strategy_extractor.yaml",
    "literature_review.yaml",
]


class LLMClient:
    def __init__(self, provider: str = "openai", model: Optional[str] = None, api_key: Optional[str] = None, api_base: Optional[str] = None):
        self.provider = provider
        self.model = model or self._default_model(provider)
        self.api_key = api_key or self._get_api_key(provider)
        self.api_base = api_base or self._get_api_base(provider)
        self._skills_cache: dict[str, str] = {}
        self._load_all_skills()

    def _default_model(self, provider: str) -> str:
        env_models = {
            "openai": "OPENAI_MODEL",
            "anthropic": "ANTHROPIC_MODEL",
            "groq": "GROQ_MODEL",
            "ollama": "OLLAMA_MODEL",
        }
        env_model = os.getenv(env_models.get(provider, ""))
        if env_model:
            return env_model if provider != "ollama" or env_model.startswith("ollama/") else f"ollama/{env_model}"

        models = {
            "openai": "gpt-4o-mini",
            "anthropic": "claude-3-haiku-20240307",
            "groq": "mixtral-8x7b-32768",
            "ollama": "ollama/llama3",
        }
        return models.get(provider, "gpt-4o-mini")

    def _get_api_key(self, provider: str) -> Optional[str]:
        env_keys = {
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "groq": "GROQ_API_KEY",
        }
        env_var = env_keys.get(provider)
        if env_var:
            return os.getenv(env_var)
        return None

    def _get_api_base(self, provider: str) -> Optional[str]:
        env_bases = {
            "openai": "OPENAI_API_BASE",
            "anthropic": "ANTHROPIC_API_BASE",
            "groq": "GROQ_API_BASE",
            "ollama": "OLLAMA_API_BASE",
        }
        env_var = env_bases.get(provider)
        if env_var:
            return os.getenv(env_var)
        return None

    def _load_all_skills(self):
        for prompt_file in _PROMPT_FILES:
            path = SKILLS_PATH / prompt_file
            if not path.exists():
                continue
            try:
                with open(path) as f:
                    data = yaml.safe_load(f)
                if not data:
                    continue
                for skill_name, skill_data in data.get("skills", {}).items():
                    role = skill_data.get("role", "")
                    for cap_name, cap_data in skill_data.get("capabilities", {}).items():
                        template = cap_data.get("template", "")
                        self._skills_cache[cap_name] = f"Role: {role}\n\n{template}"
            except yaml.YAMLError as e:
                logger.warning(f"Failed to load skill template from {path}: {e}")

    def _load_skill_template(self, capability: str) -> Optional[str]:
        return self._skills_cache.get(capability)

    async def summarize(
        self,
        paper_content: str,
        capability: str = "paper_summary",
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        template = self._load_skill_template(capability)
        if template:
            prompt = template.replace("{paper_content}", paper_content)
        else:
            prompt = f"Summarize the following academic paper in 3 bullet points covering strategy, methodology, and key results:\n\n{paper_content}"

        response = await litellm.acompletion(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature if temperature is not None else 0.3,
            max_tokens=max_tokens or 1000,
            api_key=self.api_key,
            api_base=self.api_base,
            timeout=60,
        )
        content = response.choices[0].message.content
        if content is None:
            raise RuntimeError("LLM returned empty response")
        return content

    async def query(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        skill_template = self._load_skill_template("paper_summary")
        if skill_template:
            messages.append({"role": "system", "content": skill_template})

        messages.append({"role": "user", "content": prompt})

        response = await litellm.acompletion(
            model=self.model,
            messages=messages,
            temperature=temperature if temperature is not None else 0.3,
            max_tokens=max_tokens or 1500,
            api_key=self.api_key,
            api_base=self.api_base,
            timeout=60,
        )
        content = response.choices[0].message.content
        if content is None:
            raise RuntimeError("LLM returned empty response")
        return content
