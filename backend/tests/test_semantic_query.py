from uuid import uuid4

from src.application.use_cases.query_documents import QueryDocumentsUseCase
from src.infrastructure.external.embedding.base import EmbeddingService
from src.infrastructure.external.llm.base import (
    LLMAnswerResult,
    LLMExtractionResult,
    LLMService,
)
from src.infrastructure.external.reranker.base import (
    RerankResult,
    RerankService,
)
from src.infrastructure.persistence.repositories.document_chunk_repository import (
    ChunkSearchResult,
)


class FakeEmbeddingService(EmbeddingService):
    def embed_texts(self, texts):
        return [[0.1] * 1024 for _ in texts]


class FakeRerankService(RerankService):
    def __init__(self):
        self.documents = []

    def rerank(self, query, documents, top_n):
        self.documents = documents
        return [
            RerankResult(1, 0.95, documents[1]),
            RerankResult(0, 0.25, documents[0]),
        ][:top_n]


class FakeLLMService(LLMService):
    def extract_fields(self, text, document_type, schema, layout_context=None):
        return LLMExtractionResult({}, {})

    def answer_question(self, question, context):
        assert "发票父块" in context
        return LLMAnswerResult("总金额是10200美元。", [1])


class FakeChunkRepository:
    def __init__(self, hits):
        self.hits = hits

    def search_children(self, query_embedding, limit):
        assert len(query_embedding) == 1024
        assert limit == 20
        return self.hits


def make_hit(parent_id, document_id, filename, child, parent, score):
    return ChunkSearchResult(
        child_id=uuid4(),
        parent_id=parent_id,
        document_id=document_id,
        filename=filename,
        document_type="INVOICE",
        child_content=child,
        parent_content=parent,
        vector_score=score,
    )


def test_query_deduplicates_parents_then_maps_reranked_source():
    invoice_parent = uuid4()
    invoice_document = uuid4()
    customs_parent = uuid4()
    customs_document = uuid4()
    hits = [
        make_hit(
            customs_parent,
            customs_document,
            "报关单.pdf",
            "申报价值10200美元",
            "报关单父块",
            0.80,
        ),
        make_hit(
            invoice_parent,
            invoice_document,
            "商业发票.pdf",
            "总金额10200美元",
            "发票父块",
            0.75,
        ),
        make_hit(
            invoice_parent,
            invoice_document,
            "商业发票.pdf",
            "币种USD",
            "发票父块",
            0.60,
        ),
    ]
    reranker = FakeRerankService()
    use_case = QueryDocumentsUseCase(
        chunk_repository=FakeChunkRepository(hits),
        embedding_service=FakeEmbeddingService(),
        rerank_service=reranker,
        llm_service=FakeLLMService(),
    )

    response = use_case.execute("商业发票的总金额是多少？")

    assert len(reranker.documents) == 2
    assert response.answer == "总金额是10200美元。"
    assert len(response.sources) == 1
    assert response.sources[0].document_id == invoice_document
    assert response.sources[0].filename == "商业发票.pdf"
