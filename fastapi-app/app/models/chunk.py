from sqlalchemy import ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Chunk(Base, TimestampMixin):
    __tablename__ = "chunk"

    chunk_id: Mapped[str] = mapped_column(String(32), primary_key=True, comment="分块 ID")
    document_id: Mapped[str] = mapped_column(String(32), ForeignKey("document.document_id"),
                                            nullable=False, index=True)
    parent_id: Mapped[str | None] = mapped_column(String(32), ForeignKey("chunk.chunk_id"),
                                                   nullable=True, index=True, comment="父块 ID")
    level: Mapped[str] = mapped_column(String(8), nullable=False, comment="parent/child")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="分块文本")
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, comment="父块内序号")
    token_count: Mapped[int] = mapped_column(Integer, default=0, comment="token 数")
    meta: Mapped[dict] = mapped_column(JSON, default=dict, comment="页码/坐标/标题路径等溯源信息")

    document: Mapped["Document"] = relationship(back_populates="chunks")
    parent: Mapped["Chunk | None"] = relationship(remote_side="Chunk.chunk_id", back_populates="children")
    children: Mapped[list["Chunk"]] = relationship(back_populates="parent")
