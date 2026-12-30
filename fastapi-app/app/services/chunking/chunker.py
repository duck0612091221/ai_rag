import uuid

from app.models.chunk import Chunk
from app.services.chunking.splitter import RawChunk, split_child_blocks, split_parent_blocks


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:24]}"


def build_chunks(document_id: str, sections: list[dict], chunk_cfg: dict | None = None) -> list[Chunk]:
    cfg = chunk_cfg or {}
    parent_tokens = cfg.get("parent_tokens", 800)
    child_tokens = cfg.get("child_tokens", 300)
    overlap_tokens = cfg.get("overlap_tokens", 60)

    parents = split_parent_blocks(sections, parent_tokens)
    result: list[Chunk] = []

    for parent in parents:
        parent_chunk = Chunk(
            chunk_id=_new_id("chk"),
            document_id=document_id,
            parent_id=None,
            level="parent",
            content=parent.content,
            chunk_index=0,
            token_count=_count(parent.content),
            meta=_meta(parent),
        )
        result.append(parent_chunk)

        children = split_child_blocks(parent, child_tokens, overlap_tokens)
        for child_index, child in enumerate(children):
            result.append(
                Chunk(
                    chunk_id=_new_id("chk"),
                    document_id=document_id,
                    parent_id=parent_chunk.chunk_id,
                    level="child",
                    content=child.content,
                    chunk_index=child_index,
                    token_count=_count(child.content),
                    meta=_meta(child),
                )
            )

    return result


def _count(text: str) -> int:
    import re

    cn = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z0-9]+", text))
    return cn + en


def _meta(chunk: RawChunk) -> dict:
    return {
        "page": chunk.page,
        "heading_path": chunk.heading_path,
        "source_type": chunk.source_type,
    }
