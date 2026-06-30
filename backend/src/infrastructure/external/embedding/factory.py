import os

from .base import EmbeddingService
from .siliconflow_service import SiliconFlowEmbeddingService


class EmbeddingServiceFactory:
    """Create the configured embedding provider."""

    @staticmethod
    def create() -> EmbeddingService:
        api_key = os.getenv("SILICONFLOW_API_KEY")
        if not api_key:
            raise ValueError("SILICONFLOW_API_KEY environment variable is required")

        return SiliconFlowEmbeddingService(
            api_key=api_key,
            base_url=os.getenv(
                "SILICONFLOW_BASE_URL",
                "https://api.siliconflow.cn/v1",
            ),
            model=os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3"),
        )
