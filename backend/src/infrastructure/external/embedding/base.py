from abc import ABC, abstractmethod
from typing import List


class EmbeddingService(ABC):
    """Convert text into dense semantic vectors."""

    @abstractmethod
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed one or more document texts in their original order."""
        pass

    def embed_query(self, query: str) -> List[float]:
        """Embed a single search query."""
        query = query.strip()
        if not query:
            raise ValueError("Query cannot be empty")
        return self.embed_texts([query])[0]
