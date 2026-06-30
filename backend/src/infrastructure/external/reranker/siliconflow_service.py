from typing import Any, Dict, List

import httpx

from .base import RerankResult, RerankService


class SiliconFlowRerankService(RerankService):
    """BGE reranker adapter for the SiliconFlow API."""

    def __init__(
        self,
        api_key: str,
        model: str = "BAAI/bge-reranker-v2-m3",
        base_url: str = "https://api.siliconflow.cn/v1",
        timeout_seconds: float = 60.0,
    ):
        if not api_key:
            raise ValueError("SILICONFLOW_API_KEY is required")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def rerank(
        self,
        query: str,
        documents: List[str],
        top_n: int,
    ) -> List[RerankResult]:
        query = query.strip()
        cleaned_documents = [document.strip() for document in documents]

        if not query:
            raise ValueError("Rerank query cannot be empty")
        if not cleaned_documents:
            return []
        if any(not document for document in cleaned_documents):
            raise ValueError("Rerank documents cannot contain empty text")
        if top_n < 1:
            raise ValueError("top_n must be at least 1")

        top_n = min(top_n, len(cleaned_documents))
        payload = {
            "model": self.model,
            "query": query,
            "documents": cleaned_documents,
            "top_n": top_n,
            "return_documents": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(
                    f"{self.base_url}/rerank",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                body: Dict[str, Any] = response.json()
        except httpx.HTTPStatusError as error:
            detail = error.response.text[:500]
            raise ValueError(
                "SiliconFlow rerank API returned "
                f"{error.response.status_code}: {detail}"
            ) from error
        except httpx.RequestError as error:
            raise ValueError(
                f"Cannot connect to SiliconFlow rerank API: {error}"
            ) from error

        raw_results = body.get("results", [])
        if not isinstance(raw_results, list):
            raise ValueError("Rerank API returned invalid results")

        results = []
        seen_indexes = set()
        for item in raw_results:
            try:
                index = int(item["index"])
                score = float(item["relevance_score"])
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError("Rerank API returned an invalid item") from error

            if index < 0 or index >= len(cleaned_documents):
                raise ValueError("Rerank API returned an out-of-range index")
            if index in seen_indexes:
                raise ValueError("Rerank API returned a duplicate index")

            seen_indexes.add(index)
            results.append(
                RerankResult(
                    index=index,
                    relevance_score=score,
                    document=cleaned_documents[index],
                )
            )

        results.sort(key=lambda result: result.relevance_score, reverse=True)
        return results[:top_n]
