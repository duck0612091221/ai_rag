from fastapi import APIRouter, Depends, Query
from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_chunk_or_404, get_document_or_404
from app.common.response import ok, page
from app.db.session import get_db
from app.models.chunk import Chunk
from app.models.document import Document
from app.schemas.document import ChunkOut
from app.services.pipeline.index_client import submit_chunks

router = APIRouter(tags=["分块管理"])


@router.get("/documents/{document_id}/chunks/tree")
async def chunk_tree(document_id: str, db: AsyncSession = Depends(get_db)):
    await get_document_or_404(db, document_id)
    chunks = (await db.execute(select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.chunk_index))).scalars().all()
    by_id = {c.chunk_id: _node(c) for c in chunks}
    roots: list[dict] = []
    for c in chunks:
        node = by_id[c.chunk_id]
        if c.parent_id and c.parent_id in by_id:
            by_id[c.parent_id]["children"].append(node)
        else:
            roots.append(node)
    return ok({"document_id": document_id, "tree": roots})


@router.get("/documents/{document_id}/chunks")
async def list_chunks(
    document_id: str,
    page_no: int = Query(1, ge=1, alias="page"),
    page_size: int = Query(10, ge=1, le=100),
    level: str | None = None,
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    await get_document_or_404(db, document_id)
    stmt = select(Chunk).where(Chunk.document_id == document_id)
    if level:
        stmt = stmt.where(Chunk.level == level)
    if keyword:
        stmt = stmt.where(Chunk.content.like(f"%{keyword}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar()
    stmt = stmt.order_by(Chunk.chunk_index).offset((page_no - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()
    return ok(page([ChunkOut.model_validate(c).model_dump(mode="json") for c in items], total, page_no, page_size))


@router.get("/chunks/{chunk_id}")
async def get_chunk(chunk_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Chunk).where(Chunk.chunk_id == chunk_id).options(
        selectinload(Chunk.parent), selectinload(Chunk.children)
    )
    chunk = (await db.execute(stmt)).scalar_one_or_none()
    if chunk is None:
        from app.core.errors import BizError
        raise BizError(40403, "分块不存在")
    children = chunk.children
    return ok(
        {
            **ChunkOut.model_validate(chunk).model_dump(mode="json"),
            "parent": ChunkOut.model_validate(chunk.parent).model_dump(mode="json") if chunk.parent else None,
            "children": [ChunkOut.model_validate(c).model_dump(mode="json") for c in children],
        }
    )


@router.put("/chunks/{chunk_id}")
async def update_chunk(chunk_id: str, body: dict, db: AsyncSession = Depends(get_db)):
    chunk = await get_chunk_or_404(db, chunk_id)
    new_content = body.get("content")
    if new_content:
        chunk.content = new_content
    await db.commit()
    await db.refresh(chunk)

    doc = (await db.execute(
        select(Document).where(Document.document_id == chunk.document_id)
    )).scalar_one_or_none()
    try:
        await submit_chunks(
            doc.kb_id if doc else "",
            chunk.document_id,
            [_chunk_payload(chunk)],
        )
    except Exception as exc:
        logger.warning(f"re-index chunk {chunk_id} deferred: {exc}")
    return ok(ChunkOut.model_validate(chunk).model_dump(mode="json"))


def _node(chunk: Chunk) -> dict:
    return {
        "chunk_id": chunk.chunk_id,
        "parent_id": chunk.parent_id,
        "level": chunk.level,
        "content": chunk.content,
        "chunk_index": chunk.chunk_index,
        "token_count": chunk.token_count,
        "meta": chunk.meta,
        "children": [],
    }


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
