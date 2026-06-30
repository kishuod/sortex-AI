from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from ...domain.entities.document_chunk import ChunkType, DocumentChunk
from ...domain.services.document_chunker import LightweightDocumentChunker
from ...infrastructure.external.embedding.base import EmbeddingService
from ...infrastructure.persistence.repositories import (
    DocumentChunkRepository,
    DocumentRepository,
    ExtractionRepository,
    ReviewRepository,
)


class IndexDocumentUseCase:
    """Create or replace the parent-child semantic index for one document."""

    def __init__(
        self,
        document_repository: DocumentRepository,
        extraction_repository: ExtractionRepository,
        review_repository: ReviewRepository,
        chunk_repository: DocumentChunkRepository,
        embedding_service: EmbeddingService,
        chunker: Optional[LightweightDocumentChunker] = None,
        embedding_batch_size: int = 32,
    ):
        if embedding_batch_size < 1:
            raise ValueError("Embedding batch size must be at least 1")
        self.document_repository = document_repository
        self.extraction_repository = extraction_repository
        self.review_repository = review_repository
        self.chunk_repository = chunk_repository
        self.embedding_service = embedding_service
        self.chunker = chunker or LightweightDocumentChunker()
        self.embedding_batch_size = embedding_batch_size

    def execute(self, document_id: UUID) -> Dict[str, int]:
        document = self.document_repository.get_by_id(document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")

        extraction = self.extraction_repository.get_by_document_id(document_id)
        if not extraction:
            raise ValueError(f"Extraction for document {document_id} not found")

        structured_data: Dict[str, Any] = dict(
            extraction.structured_data or {}
        )
        review = self.review_repository.get_by_document_id(document_id)
        if review and review.corrections:
            structured_data.update(review.corrections)

        metadata = extraction.extraction_metadata or {}
        regions = metadata.get("ocr_regions") or []
        plan = self.chunker.chunk(
            raw_text=extraction.raw_text or "",
            structured_data=structured_data,
            regions=regions,
            filename=document.original_filename,
            document_type=document.document_type.value,
        )

        if not plan.parents or not plan.children:
            self.chunk_repository.replace_for_document(document_id, [])
            return {"parents": 0, "children": 0}

        vectors = []
        child_texts = [child.content for child in plan.children]
        for offset in range(0, len(child_texts), self.embedding_batch_size):
            batch = child_texts[offset:offset + self.embedding_batch_size]
            vectors.extend(self.embedding_service.embed_texts(batch))
        if len(vectors) != len(plan.children):
            raise ValueError("Embedding service returned an unexpected vector count")
        parent_ids = {
            parent.index: uuid4() for parent in plan.parents
        }

        entities = []
        for parent in plan.parents:
            entities.append(
                DocumentChunk(
                    id=parent_ids[parent.index],
                    document_id=document_id,
                    chunk_index=parent.index,
                    chunk_type=ChunkType.PARENT,
                    content=parent.content,
                    chunk_metadata=parent.metadata,
                )
            )

        for child, vector in zip(plan.children, vectors):
            entities.append(
                DocumentChunk(
                    document_id=document_id,
                    chunk_index=child.index,
                    chunk_type=ChunkType.CHILD,
                    parent_chunk_id=parent_ids[child.parent_index],
                    content=child.content,
                    embedding=vector,
                    chunk_metadata=child.metadata,
                )
            )

        self.chunk_repository.replace_for_document(document_id, entities)
        return {
            "parents": len(plan.parents),
            "children": len(plan.children),
        }
