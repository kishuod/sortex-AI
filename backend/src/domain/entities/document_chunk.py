from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4


class ChunkType(str, Enum):
    PARENT = "PARENT"
    CHILD = "CHILD"


class DocumentChunk:
    """A searchable text segment and its semantic vector."""

    def __init__(
        self,
        document_id: UUID,
        chunk_index: int,
        content: str,
        chunk_type: ChunkType,
        embedding: Optional[List[float]] = None,
        parent_chunk_id: Optional[UUID] = None,
        chunk_metadata: Optional[Dict[str, Any]] = None,
        id: Optional[UUID] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        if chunk_index < 0:
            raise ValueError("Chunk index cannot be negative")
        if not content.strip():
            raise ValueError("Chunk content cannot be empty")
        if chunk_type == ChunkType.PARENT:
            if parent_chunk_id is not None:
                raise ValueError("Parent chunk cannot reference another parent")
        elif chunk_type == ChunkType.CHILD:
            if parent_chunk_id is None:
                raise ValueError("Child chunk must reference a parent chunk")
            if embedding is None or len(embedding) != 1024:
                raise ValueError("Child BGE-M3 embedding must contain 1024 dimensions")

        self.id = id or uuid4()
        self.document_id = document_id
        self.chunk_index = chunk_index
        self.content = content
        self.chunk_type = chunk_type
        self.embedding = embedding
        self.parent_chunk_id = parent_chunk_id
        self.chunk_metadata = chunk_metadata or {}
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
