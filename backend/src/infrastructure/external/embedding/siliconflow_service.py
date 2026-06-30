from typing import Any, Dict, List

import httpx

from .base import EmbeddingService


class SiliconFlowEmbeddingService(EmbeddingService):
    """BGE-M3 embedding adapter for the SiliconFlow API."""

    def __init__(
        self,
        api_key: str,
        model: str = "BAAI/bge-m3",
        base_url: str = "https://api.siliconflow.cn/v1",
        timeout_seconds: float = 60.0,
    ):
        if not api_key:
            raise ValueError("SILICONFLOW_API_KEY is required")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        cleaned_texts = [text.strip() for text in texts]
        if not cleaned_texts:
            raise ValueError("At least one text is required")
        if any(not text for text in cleaned_texts):
            raise ValueError("Embedding input cannot contain empty text")

        payload = {
            "model": self.model,
            "input": cleaned_texts,
            "encoding_format": "float",
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(
                    f"{self.base_url}/embeddings",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                body: Dict[str, Any] = response.json()
        except httpx.HTTPStatusError as error:
            detail = error.response.text[:500]
            raise ValueError(
                "SiliconFlow embedding API returned "
                f"{error.response.status_code}: {detail}"
            ) from error
        except httpx.RequestError as error:
            raise ValueError(
                f"Cannot connect to SiliconFlow embedding API: {error}"
            ) from error

        items = body.get("data", [])
        if not isinstance(items, list) or len(items) != len(cleaned_texts):
            raise ValueError("Embedding API returned an unexpected item count")

        items.sort(key=lambda item: item.get("index", 0))
        vectors = [item.get("embedding") for item in items]
        if any(not isinstance(vector, list) or not vector for vector in vectors):
            raise ValueError("Embedding API returned an invalid vector")

        dimensions = {len(vector) for vector in vectors}
        if len(dimensions) != 1:
            raise ValueError("Embedding vectors have inconsistent dimensions")

        return vectors
