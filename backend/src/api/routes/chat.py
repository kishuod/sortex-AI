from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...api.dependencies import (
    get_db_session,
    get_embedding_service,
    get_llm_service,
    get_rerank_service,
)
from ...application.dtos.chat_dto import ChatQueryDTO, ChatResponseDTO
from ...application.use_cases.query_documents import QueryDocumentsUseCase
from ...infrastructure.auth.rbac import Permission, get_permission_checker
from ...infrastructure.external.llm.base import LLMService
from ...infrastructure.external.embedding.base import EmbeddingService
from ...infrastructure.external.reranker.base import RerankService
from ...infrastructure.persistence.repositories import (
    DocumentChunkRepository,
)

router = APIRouter()


@router.post("/chat/query", response_model=ChatResponseDTO)
async def query_documents(
    payload: ChatQueryDTO,
    current_user: dict = Depends(get_permission_checker(Permission.VIEW)),
    session: Session = Depends(get_db_session),
    llm_service: LLMService = Depends(get_llm_service),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    rerank_service: RerankService = Depends(get_rerank_service),
):
    """Answer a question using extracted logistics document data."""
    try:
        use_case = QueryDocumentsUseCase(
            chunk_repository=DocumentChunkRepository(session),
            embedding_service=embedding_service,
            rerank_service=rerank_service,
            llm_service=llm_service,
        )
        return use_case.execute(payload.question)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
