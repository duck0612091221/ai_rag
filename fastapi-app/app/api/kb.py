from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_kb_or_404, new_id
from app.common.response import ok, page
from app.core.errors import BizError
from app.db.session import get_db
from app.models.document import Document
from app.models.kb import KnowledgeBase
from app.schemas.kb import KBCreate, KBOut, KBUpdate
from app.services.pipeline.index_client import delete_document_index

router = APIRouter(prefix="/kb", tags=["知识库管理"])


@router.post("")
async def create_kb(body: KBCreate, db: AsyncSession = Depends(get_db)):
    kb = KnowledgeBase(
        kb_id=new_id("kb"),
        name=body.name,
        description=body.description,
        chunk_parent_tokens=body.chunk_parent_tokens,
        chunk_child_tokens=body.chunk_child_tokens,
        chunk_overlap_tokens=body.chunk_overlap_tokens,
    )
    db.add(kb)
    await db.commit()
    await db.refresh(kb)
    return ok(_serialize(kb))


@router.get("")
async def list_kb(
    page_no: int = Query(1, ge=1, alias="page"),
    page_size: int = Query(10, ge=1, le=100),
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(KnowledgeBase)
    if keyword:
        stmt = stmt.where(KnowledgeBase.name.like(f"%{keyword}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar()
    stmt = stmt.order_by(KnowledgeBase.created_at.desc()).offset((page_no - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()
    return ok(page([_serialize(k) for k in items], total, page_no, page_size))


@router.get("/{kb_id}")
async def get_kb(kb_id: str, db: AsyncSession = Depends(get_db)):
    kb = await get_kb_or_404(db, kb_id)
    return ok(_serialize(kb))


@router.put("/{kb_id}")
async def update_kb(kb_id: str, body: KBUpdate, db: AsyncSession = Depends(get_db)):
    kb = await get_kb_or_404(db, kb_id)
    if body.name is not None:
        kb.name = body.name
    if body.description is not None:
        kb.description = body.description
    if body.chunk_parent_tokens is not None:
        kb.chunk_parent_tokens = body.chunk_parent_tokens
    if body.chunk_child_tokens is not None:
        kb.chunk_child_tokens = body.chunk_child_tokens
    if body.chunk_overlap_tokens is not None:
        kb.chunk_overlap_tokens = body.chunk_overlap_tokens
    await db.commit()
    await db.refresh(kb)
    return ok(_serialize(kb))


@router.delete("/{kb_id}")
async def delete_kb(kb_id: str, db: AsyncSession = Depends(get_db)):
    kb = await get_kb_or_404(db, kb_id)
    docs = (await db.execute(select(Document).where(Document.kb_id == kb_id))).scalars().all()
    for doc in docs:
        try:
            await delete_document_index(doc.document_id)
        except Exception:
            pass
    doc_count = kb.document_count
    await db.delete(kb)
    await db.commit()
    return ok({"kb_id": kb_id, "deleted_document_count": doc_count})


def _serialize(kb: KnowledgeBase) -> dict:
    return KBOut.model_validate(kb).model_dump(mode="json")
