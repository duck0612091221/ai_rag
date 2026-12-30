from pathlib import Path

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.kb import KnowledgeBase
from app.services.chunking.chunker import build_chunks
from app.services.parsers.factory import parse_file
from app.services.pipeline.index_client import submit_chunks


def _resolve_chunk_cfg(kb: KnowledgeBase | None) -> dict:
    return {
        "parent_tokens": kb.chunk_parent_tokens if kb and kb.chunk_parent_tokens else settings.chunk_parent_tokens,
        "child_tokens": kb.chunk_child_tokens if kb and kb.chunk_child_tokens else settings.chunk_child_tokens,
        "overlap_tokens": kb.chunk_overlap_tokens if kb and kb.chunk_overlap_tokens else settings.chunk_overlap_tokens,
    }


async def process_document(db: AsyncSession, document_id: str) -> None:
    doc = (await db.execute(select(Document).where(Document.document_id == document_id))).scalar_one_or_none()
    if doc is None:
        return

    doc.status = "parsing"
    doc.error_msg = ""
    await db.commit()

    try:
        kb = (await db.execute(select(KnowledgeBase).where(KnowledgeBase.kb_id == doc.kb_id))).scalar_one_or_none()
        chunk_cfg = _resolve_chunk_cfg(kb)
        parsed = parse_file(Path(doc.file_path))
        sections = [
            {"heading": s.heading, "level": s.level, "page": s.page, "text": s.text}
            for s in parsed.sections
        ]
        chunks = build_chunks(document_id, sections, chunk_cfg)

        await db.execute(select(Chunk).where(Chunk.document_id == document_id))
        existing = (await db.execute(select(Chunk).where(Chunk.document_id == document_id))).scalars().all()
        for old in existing:
            await db.delete(old)

        db.add_all(chunks)
        doc.chunk_count = len([c for c in chunks if c.level == "child"])
        await db.commit()

        payload = [_chunk_payload(c) for c in chunks]
        try:
            await submit_chunks(doc.kb_id, document_id, payload)
            doc.status = "completed"
            doc.error_msg = ""
        except Exception as index_exc:
            doc.status = "completed"
            doc.error_msg = f"索引服务未连接，分块已入本地库待同步: {index_exc}"
            logger.warning(f"document {document_id} index sync deferred: {index_exc}")
        await db.commit()
        logger.info(f"document {document_id} ingested, chunks={len(chunks)}")
    except Exception as exc:
        doc.status = "failed"
        doc.error_msg = str(exc)
        await db.commit()
        logger.error(f"document {document_id} failed: {exc}")


def _chunk_payload(chunk: Chunk) -> dict:
    return {
        "chunk_id": chunk.chunk_id,
        "parent_id": chunk.parent_id,
        "level": chunk.level,
        "content": chunk.content,
        "chunk_index": chunk.chunk_index,
        "token_count": chunk.token_count,
        "meta": chunk.meta,
    }
