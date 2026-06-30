from typing import Dict, List
from uuid import UUID

from ..dtos.chat_dto import ChatResponseDTO, ChatSourceDTO
from ...infrastructure.external.embedding.base import EmbeddingService
from ...infrastructure.external.llm.base import LLMService
from ...infrastructure.external.reranker.base import RerankService
from ...infrastructure.persistence.repositories.document_chunk_repository import (
    ChunkSearchResult,
    DocumentChunkRepository,
)


class QueryDocumentsUseCase:
    """Vector retrieval, parent deduplication, reranking and grounded QA."""

    def __init__(
        self,
        chunk_repository: DocumentChunkRepository,
        embedding_service: EmbeddingService,
        rerank_service: RerankService,
        llm_service: LLMService,
        retrieval_limit: int = 20,
        rerank_limit: int = 3,
    ):
        self.chunk_repository = chunk_repository
        self.embedding_service = embedding_service
        self.rerank_service = rerank_service
        self.llm_service = llm_service
        self.retrieval_limit = retrieval_limit
        self.rerank_limit = rerank_limit

    def execute(self, question: str) -> ChatResponseDTO:
        question = question.strip()
        if not question:
            raise ValueError("Question cannot be empty")

        query_vector = self.embedding_service.embed_query(question)
        child_hits = self.chunk_repository.search_children(
            query_embedding=query_vector,
            limit=self.retrieval_limit,
        )
        if not child_hits:
            return ChatResponseDTO(
                answer="当前知识库还没有可查询的向量索引。",
                sources=[],
            )

        unique_parents = self._deduplicate_parents(child_hits)
        parent_texts = [item.parent_content for item in unique_parents]
        reranked = self.rerank_service.rerank(
            query=question,
            documents=parent_texts,
            top_n=min(self.rerank_limit, len(parent_texts)),
        )
        ranked_parents = [unique_parents[item.index] for item in reranked]
        if not ranked_parents:
            return ChatResponseDTO(answer="未找到匹配信息。", sources=[])

        context = self._build_context(ranked_parents, reranked)
        answer = self.llm_service.answer_question(question, context)
        sources = self._map_sources(answer.source_indexes, ranked_parents)
        return ChatResponseDTO(answer=answer.answer, sources=sources)

    @staticmethod
    def _deduplicate_parents(
        child_hits: List[ChunkSearchResult],
    ) -> List[ChunkSearchResult]:
        """Keep the highest-scoring child hit for each parent chunk."""
        best_by_parent: Dict[UUID, ChunkSearchResult] = {}
        for hit in child_hits:
            current = best_by_parent.get(hit.parent_id)
            if current is None or hit.vector_score > current.vector_score:
                best_by_parent[hit.parent_id] = hit
        return sorted(
            best_by_parent.values(),
            key=lambda item: item.vector_score,
            reverse=True,
        )

    @staticmethod
    def _build_context(
        parents: List[ChunkSearchResult],
        reranked,
    ) -> str:
        blocks = []
        for record_index, (parent, rank_result) in enumerate(
            zip(parents, reranked),
            start=1,
        ):
            blocks.append(
                f"[Record {record_index}]\n"
                f"Filename: {parent.filename}\n"
                f"Document type: {parent.document_type}\n"
                f"Vector score: {parent.vector_score:.6f}\n"
                f"Rerank score: {rank_result.relevance_score:.6f}\n"
                f"Matched child:\n{parent.child_content}\n"
                f"Parent context:\n{parent.parent_content}"
            )
        return "\n\n".join(blocks)

    @staticmethod
    def _map_sources(
        source_indexes: List[int],
        parents: List[ChunkSearchResult],
    ) -> List[ChatSourceDTO]:
        sources = []
        seen_documents = set()
        for index in source_indexes:
            if index < 1 or index > len(parents):
                continue
            parent = parents[index - 1]
            if parent.document_id in seen_documents:
                continue
            seen_documents.add(parent.document_id)
            sources.append(
                ChatSourceDTO(
                    document_id=parent.document_id,
                    filename=parent.filename,
                    document_type=parent.document_type,
                )
            )
        return sources
