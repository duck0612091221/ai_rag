import hashlib
import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, UploadFile, Query, BackgroundTasks
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_document_or_404, get_kb_or_404, new_id
from app.common.response import ok, page
from app.core.config import settings
from app.core.errors import BizError
from app.db.session import get_db
from app.models.document import Document
from app.schemas.document import DocumentOut
from app.services.pipeline.ingest import process_document
from app.services.pipeline.index_client import delete_document_index

router = APIRouter(tags=["文档管理"])


@router.post("/kb/{kb_id}/documents")
async def upload_document(
    kb_id: str,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    parse_options: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
):
    kb = await get_kb_or_404(db, kb_id)

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in settings.allowed_ext_list:
        raise BizError(40002, "文件格式不支持")

    options: dict = {}
    if parse_options:
        try:
            options = json.loads(parse_options)
            if not isinstance(options, dict):
                raise ValueError
        except Exception:
            raise BizError(40001, "parse_options 不是合法 JSON 对象")

    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise BizError(40003, "文件超出大小限制")

    file_hash = hashlib.sha256(content).hexdigest()
    dup = (await db.execute(select(Document).where(Document.file_hash == file_hash))).scalar_one_or_none()
    if dup is not None:
        raise BizError(40901, "文档重复（文件哈希已存在）")

    upload_dir = Path(settings.upload_dir).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    stored_path = upload_dir / stored_name
    stored_path.write_bytes(content)

    doc = Document(
        document_id=new_id("doc"),
        kb_id=kb.kb_id,
        filename=file.filename,
        file_type=_file_type(ext),
        file_path=str(stored_path),
        file_size=len(content),
        file_hash=file_hash,
        status="pending",
        parse_options=options,
    )
    db.add(doc)
    kb.document_count += 1
    await db.commit()
    await db.refresh(doc)

    background.add_task(_run_ingest, doc.document_id)
    return ok(DocumentOut.model_validate(doc).model_dump(mode="json"))


@router.get("/kb/{kb_id}/documents")
async def list_documents(
    kb_id: str,
    page_no: int = Query(1, ge=1, alias="page"),
    page_size: int = Query(10, ge=1, le=100),
    status: str | None = None,
    keyword: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    await get_kb_or_404(db, kb_id)
    stmt = select(Document).where(Document.kb_id == kb_id)
    if status:
        stmt = stmt.where(Document.status == status)
    if keyword:
        stmt = stmt.where(Document.filename.like(f"%{keyword}%"))
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar()
    stmt = stmt.order_by(Document.created_at.desc()).offset((page_no - 1) * page_size).limit(page_size)
    items = (await db.execute(stmt)).scalars().all()
    return ok(page([DocumentOut.model_validate(d).model_dump(mode="json") for d in items], total, page_no, page_size))


@router.get("/documents/{document_id}")
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)):
    doc = await get_document_or_404(db, document_id)
    return ok(DocumentOut.model_validate(doc).model_dump(mode="json"))


@router.get("/documents/{document_id}/preview")
async def preview_document(document_id: str, db: AsyncSession = Depends(get_db)):
    doc = await get_document_or_404(db, document_id)
    from app.services.parsers.factory import parse_file

    parsed = parse_file(Path(doc.file_path))
    return ok(
        {
            "document_id": document_id,
            "raw_text": parsed.raw_text,
            "sections": [
                {"heading": s.heading, "level": s.level, "page": s.page, "text": s.text}
                for s in parsed.sections
            ],
        }
    )


@router.post("/documents/{document_id}/reparse")
async def reparse_document(document_id: str, background: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    doc = await get_document_or_404(db, document_id)
    if doc.status not in ("failed", "completed"):
        raise BizError(40902, "文档当前状态不允许该操作")
    doc.status = "pending"
    doc.error_msg = ""
    await db.commit()
    background.add_task(_run_ingest, doc.document_id)
    return ok(DocumentOut.model_validate(doc).model_dump(mode="json"))


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, db: AsyncSession = Depends(get_db)):
    doc = await get_document_or_404(db, document_id)
    try:
        await delete_document_index(document_id)
    except Exception:
        pass
    chunk_count = doc.chunk_count
    await db.delete(doc)
    if doc.kb:
        doc.kb.document_count = max(0, doc.kb.document_count - 1)
    await db.commit()
    return ok({"document_id": document_id, "deleted_chunk_count": chunk_count})


async def _run_ingest(document_id: str) -> None:
    from app.db.session import async_session_factory

    async with async_session_factory() as session:
        await process_document(session, document_id)


def _file_type(ext: str) -> str:
    mapping = {"pdf": "pdf", "docx": "docx", "doc": "docx", "pptx": "pptx", "xlsx": "xlsx",
               "md": "md", "html": "html", "txt": "txt", "jpg": "image", "jpeg": "image", "png": "image"}
    return mapping.get(ext, ext)
