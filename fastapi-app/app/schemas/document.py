from datetime import datetime

from pydantic import BaseModel


class DocumentOut(BaseModel):
    document_id: str
    kb_id: str
    filename: str
    file_type: str
    file_size: int
    page_count: int | None
    status: str
    error_msg: str
    chunk_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ChunkOut(BaseModel):
    chunk_id: str
    document_id: str
    parent_id: str | None
    level: str
    content: str
    chunk_index: int
    token_count: int
    meta: dict

    model_config = {"from_attributes": True}
