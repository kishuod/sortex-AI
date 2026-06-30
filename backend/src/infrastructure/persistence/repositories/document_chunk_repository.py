from dataclasses import dataclass
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy.orm import aliased

from ....domain.entities.document_chunk import ChunkType, DocumentChunk
from ..models import DocumentChunkModel, DocumentModel


@dataclass(frozen=True)
class ChunkSearchResult:
    child_id: UUID
    parent_id: UUID
    document_id: UUID
    filename: str
    document_type: str
    child_content: str
    parent_content: str
    vector_score: float


class DocumentChunkRepository:
    """Store and retrieve searchable document chunks."""

    def __init__(self, session: Session):
        self.session = session

    def replace_for_document(
        self,
        document_id: UUID,
        chunks: List[DocumentChunk],
    ) -> List[DocumentChunk]:
        """Atomically replace every indexed chunk for one document."""
        if any(chunk.document_id != document_id for chunk in chunks):
            raise ValueError("Every chunk must belong to the target document")

        self.session.query(DocumentChunkModel).filter(
            DocumentChunkModel.document_id == document_id
        ).delete(synchronize_session=False)

        parent_models = [
            self._to_model(chunk)
            for chunk in chunks
            if chunk.chunk_type == ChunkType.PARENT
        ]
        child_models = [
            self._to_model(chunk)
            for chunk in chunks
            if chunk.chunk_type == ChunkType.CHILD
        ]
        self.session.add_all(parent_models)
        self.session.flush()
        self.session.add_all(child_models)
        self.session.flush()
        return [
            self._to_entity(model)
            for model in parent_models + child_models
        ]

    def get_by_document_id(self, document_id: UUID) -> List[DocumentChunk]:
        models = (
            self.session.query(DocumentChunkModel)
            .filter(DocumentChunkModel.document_id == document_id)
            .order_by(DocumentChunkModel.chunk_index.asc())
            .all()
        )
        return [self._to_entity(model) for model in models]

    def delete_by_document_id(self, document_id: UUID) -> int:
        deleted = self.session.query(DocumentChunkModel).filter(
            DocumentChunkModel.document_id == document_id
        ).delete(synchronize_session=False)
        self.session.flush()
        return deleted

    def search_children(
        self,
        query_embedding: List[float],
        limit: int = 20,
    ) -> List[ChunkSearchResult]:
        """Return nearest child chunks together with their parent context."""
        if len(query_embedding) != 1024:
            raise ValueError("Query embedding must contain 1024 dimensions")
        if limit < 1:
            raise ValueError("Search limit must be at least 1")

        child = aliased(DocumentChunkModel, name="child")
        parent = aliased(DocumentChunkModel, name="parent")
        distance = child.embedding.cosine_distance(query_embedding)
        similarity = (1 - distance).label("vector_score")

        rows = (
            self.session.query(
                child.id,
                child.parent_chunk_id,
                child.document_id,
                DocumentModel.original_filename,
                DocumentModel.document_type,
                child.content,
                parent.content,
                similarity,
            )
            .join(parent, parent.id == child.parent_chunk_id)
            .join(DocumentModel, DocumentModel.id == child.document_id)
            .filter(child.chunk_type == ChunkType.CHILD.value)
            .order_by(distance.asc())
            .limit(limit)
            .all()
        )

        return [
            ChunkSearchResult(
                child_id=row[0],
                parent_id=row[1],
                document_id=row[2],
                filename=row[3],
                document_type=row[4] or "UNKNOWN",
                child_content=row[5],
                parent_content=row[6],
                vector_score=float(row[7]),
            )
            for row in rows
        ]

    @staticmethod
    def _to_model(chunk: DocumentChunk) -> DocumentChunkModel:
        return DocumentChunkModel(
            id=chunk.id,
            document_id=chunk.document_id,
            chunk_index=chunk.chunk_index,
            chunk_type=chunk.chunk_type.value,
            parent_chunk_id=chunk.parent_chunk_id,
            content=chunk.content,
            embedding=chunk.embedding,
            chunk_metadata=chunk.chunk_metadata,
            created_at=chunk.created_at,
            updated_at=chunk.updated_at,
        )

    @staticmethod
    def _to_entity(model: DocumentChunkModel) -> DocumentChunk:
        return DocumentChunk(
            id=model.id,
            document_id=model.document_id,
            chunk_index=model.chunk_index,
            chunk_type=ChunkType(model.chunk_type),
            parent_chunk_id=model.parent_chunk_id,
            content=model.content,
            embedding=list(model.embedding) if model.embedding is not None else None,
            chunk_metadata=model.chunk_metadata or {},
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
