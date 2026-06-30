import os
from typing import Optional

from .base import LLMService
from .ollama_service import OllamaService
from .openai_service import OpenAIService


class LLMServiceFactory:
    """Factory for creating LLM service instances."""

    @staticmethod
    def create(provider: Optional[str] = None) -> LLMService:
        """
        Create an LLM service instance.

        Args:
            provider: Provider name ("openai" or "ollama").

        Returns:
            Configured LLM service instance.
        """
        provider = (
            provider
            or os.getenv("DEFAULT_LLM_PROVIDER", "openai")
        ).lower()

        if provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError(
                    "OPENAI_API_KEY environment variable is required"
                )

            base_url = os.getenv(
                "OPENAI_BASE_URL",
                "https://api.deepseek.com",
            )
            model = os.getenv(
                "OPENAI_MODEL",
                "deepseek-v4-flash",
            )

            return OpenAIService(
                api_key=api_key,
                base_url=base_url,
                model=model,
            )

        if provider == "ollama":
            base_url = os.getenv(
                "OLLAMA_BASE_URL",
                "http://host.docker.internal:11434",
            )

            if "ollama:11434" in base_url:
                base_url = base_url.replace(
                    "ollama:11434",
                    "host.docker.internal:11434",
                )

            model = os.getenv(
                "OLLAMA_MODEL",
                "qwen2.5:3b",
            )

            return OllamaService(
                base_url=base_url,
                model=model,
            )

        raise ValueError(f"Unknown LLM provider: {provider}")