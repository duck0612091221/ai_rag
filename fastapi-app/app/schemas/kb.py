from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class KBCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: str = ""
    chunk_parent_tokens: int | None = Field(None, ge=64, le=4096)
    chunk_child_tokens: int | None = Field(None, ge=32, le=2048)
    chunk_overlap_tokens: int | None = Field(None, ge=0, le=512)

    @model_validator(mode="after")
    def _check(self):
        if None not in (self.chunk_parent_tokens, self.chunk_child_tokens):
            if self.chunk_parent_tokens < self.chunk_child_tokens:
                raise ValueError("父块 token 上限必须大于子块 token 上限")
        if None not in (self.chunk_child_tokens, self.chunk_overlap_tokens):
            if self.chunk_overlap_tokens >= self.chunk_child_tokens:
                raise ValueError("重叠 token 必须小于子块 token 上限")
        return self


class KBUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=128)
    description: str | None = None
    chunk_parent_tokens: int | None = Field(None, ge=64, le=4096)
    chunk_child_tokens: int | None = Field(None, ge=32, le=2048)
    chunk_overlap_tokens: int | None = Field(None, ge=0, le=512)

    @model_validator(mode="after")
    def _check(self):
        if None not in (self.chunk_parent_tokens, self.chunk_child_tokens):
            if self.chunk_parent_tokens < self.chunk_child_tokens:
                raise ValueError("父块 token 上限必须大于子块 token 上限")
        if None not in (self.chunk_child_tokens, self.chunk_overlap_tokens):
            if self.chunk_overlap_tokens >= self.chunk_child_tokens:
                raise ValueError("重叠 token 必须小于子块 token 上限")
        return self


class KBOut(BaseModel):
    kb_id: str
    name: str
    description: str
    document_count: int
    chunk_count: int
    chunk_parent_tokens: int | None
    chunk_child_tokens: int | None
    chunk_overlap_tokens: int | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
