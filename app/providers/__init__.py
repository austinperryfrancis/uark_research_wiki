from __future__ import annotations

from app.config import ProviderConfig
from app.providers.base import LLMProvider
from app.providers.local_provider import LocalProvider
from app.providers.openrouter_provider import OpenRouterProvider


def build_provider(config: ProviderConfig) -> LLMProvider:
    if config.provider_type.lower() == "openrouter":
        return OpenRouterProvider(
            base_url=config.base_url,
            api_key=config.api_key,
            model_name=config.model_name,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
            timeout_seconds=config.timeout_seconds,
        )
    return LocalProvider(
        base_url=config.base_url,
        api_key=config.api_key,
        model_name=config.model_name,
        temperature=config.temperature,
        max_tokens=config.max_tokens,
        timeout_seconds=config.timeout_seconds,
    )
