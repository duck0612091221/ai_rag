import uuid

import jwt
from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BizError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.kb import KnowledgeBase
from app.models.user import User


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:24]}"


async def get_kb_or_404(db: AsyncSession, kb_id: str) -> KnowledgeBase:
    kb = (await db.execute(select(KnowledgeBase).where(KnowledgeBase.kb_id == kb_id))).scalar_one_or_none()
    if kb is None:
        raise BizError(40401, "知识库不存在")
    return kb


async def get_document_or_404(db: AsyncSession, document_id: str) -> Document:
    doc = (await db.execute(select(Document).where(Document.document_id == document_id))).scalar_one_or_none()
    if doc is None:
        raise BizError(40402, "文档不存在")
    return doc


async def get_chunk_or_404(db: AsyncSession, chunk_id: str) -> Chunk:
    chunk = (await db.execute(select(Chunk).where(Chunk.chunk_id == chunk_id))).scalar_one_or_none()
    if chunk is None:
        raise BizError(40403, "分块不存在")
    return chunk


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise BizError(40101, "未登录或登录已过期", status=401)
    token = authorization[7:].strip()
    try:
        payload = decode_access_token(token)
    except jwt.PyJWTError:
        raise BizError(40101, "登录状态无效或已过期", status=401)
    stmt = select(User).where(User.user_id == payload.get("sub"))
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user is None:
        raise BizError(40101, "用户不存在", status=401)
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise BizError(40103, "需要管理员权限", status=403)
    return user
