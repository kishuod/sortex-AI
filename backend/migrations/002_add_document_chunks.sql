CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_type VARCHAR(10) NOT NULL,
    parent_chunk_id UUID REFERENCES document_chunks(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    embedding VECTOR(1024),
    chunk_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT uq_document_chunk_index UNIQUE (
        document_id,
        chunk_type,
        chunk_index
    ),
    CONSTRAINT ck_document_chunk_hierarchy CHECK (
        (chunk_type = 'PARENT' AND parent_chunk_id IS NULL)
        OR
        (
            chunk_type = 'CHILD'
            AND parent_chunk_id IS NOT NULL
            AND embedding IS NOT NULL
        )
    )
);

CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id
    ON document_chunks(document_id);

CREATE INDEX IF NOT EXISTS idx_document_chunks_parent_id
    ON document_chunks(parent_chunk_id);

CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding_hnsw
    ON document_chunks
    USING hnsw (embedding vector_cosine_ops)
    WHERE chunk_type = 'CHILD';
