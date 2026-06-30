import os

from .base import RerankService
from .siliconflow_service import SiliconFlowRerankService


class RerankServiceFactory:
    """Create the configured reranking provider."""

    @staticmethod
    def create() -> RerankService:
        api_key = os.getenv("SILICONFLOW_API_KEY")
        if not api_key:
            raise ValueError("SILICONFLOW_API_KEY environment variable is required")

        return SiliconFlowRerankService(
            api_key=api_key,
            base_url=os.getenv(
                "SILICONFLOW_BASE_URL",
                "https://api.siliconflow.cn/v1",
            ),
            model=os.getenv(
                "RERANK_MODEL",
                "BAAI/bge-reranker-v2-m3",
            ),
        )
