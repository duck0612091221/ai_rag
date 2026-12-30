from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class KnowledgeBase(Base, TimestampMixin):
    __tablename__ = "kb"

    kb_id: Mapped[str] = mapped_column(String(32), primary_key=True, comment="知识库 ID")
    name: Mapped[str] = mapped_column(String(128), nullable=False, index=True, comment="知识库名称")
    description: Mapped[str] = mapped_column(Text, default="", comment="描述")
    document_count: Mapped[int] = mapped_column(Integer, default=0, comment="文档数量")
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, comment="分块数量")
    chunk_parent_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="父块 token 上限，空则用全局默认")
    chunk_child_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="子块 token 上限，空则用全局默认")
    chunk_overlap_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="子块重叠 token，空则用全局默认")

    documents: Mapped[list["Document"]] = relationship(back_populates="kb", cascade="all, delete-orphan")
