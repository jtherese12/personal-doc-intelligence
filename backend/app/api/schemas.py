from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    message: str


class ChatResponse(BaseModel):
    answer: str
    route: str
    retrieved_chunks: int
    sources: list[dict] = Field(default_factory=list)
