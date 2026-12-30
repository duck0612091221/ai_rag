from sqlalchemy import ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Document(Base, TimestampMixin):
    __tablename__ = "document"

    document_id: Mapped[str] = mapped_column(String(32), primary_key=True, comment="文档 ID")
    kb_id: Mapped[str] = mapped_column(String(32), ForeignKey("kb.kb_id"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False, comment="文件名")
    file_type: Mapped[str] = mapped_column(String(16), nullable=False, comment="pdf/docx/pptx/md/html/image")
    file_path: Mapped[str] = mapped_column(String(512), nullable=False, comment="原始文件落盘路径")
    file_size: Mapped[int] = mapped_column(Integer, default=0, comment="字节")
    file_hash: Mapped[str] = mapped_column(String(64), index=True, comment="SHA-256 去重")
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="页数")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True,
                                       comment="pending/parsing/completed/failed")
    error_msg: Mapped[str] = mapped_column(Text, default="", comment="失败原因")
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, comment="分块数")
    parse_options: Mapped[dict | None] = mapped_column(JSON, nullable=True, comment="单文档分块参数覆盖")

    kb: Mapped["KnowledgeBase"] = relationship(back_populates="documents")
    chunks: Mapped[list["Chunk"]] = relationship(back_populates="document", cascade="all, delete-orphan")
