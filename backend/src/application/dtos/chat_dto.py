from typing import List
from uuid import UUID

from pydantic import BaseModel, Field


class ChatQueryDTO(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class ChatSourceDTO(BaseModel):
    document_id: UUID
    filename: str
    document_type: str


class ChatResponseDTO(BaseModel):
    answer: str
    sources: List[ChatSourceDTO]
