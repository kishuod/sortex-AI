from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class RerankResult:
    """One candidate after semantic reranking."""

    index: int
    relevance_score: float
    document: str


class RerankService(ABC):
    """Rank candidate documents against a user query."""

    @abstractmethod
    def rerank(
        self,
        query: str,
        documents: List[str],
        top_n: int,
    ) -> List[RerankResult]:
        pass
