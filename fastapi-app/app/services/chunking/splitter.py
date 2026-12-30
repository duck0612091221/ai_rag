import re
from dataclasses import dataclass

from app.services.chunking.protect import protect_terms, restore_terms

_SENTENCE_END = re.compile(r"(?<=[。！？；;.!?])\s+")


def _estimate_tokens(text: str) -> int:
    cn = len(re.findall(r"[\u4e00-\u9fff]", text))
    en = len(re.findall(r"[A-Za-z0-9]+", text))
    return cn + en


@dataclass
class RawChunk:
    content: str
    heading_path: list[str]
    page: int | None
    source_type: str


def _split_sentences(text: str) -> list[str]:
    parts = [s.strip() for s in _SENTENCE_END.split(text) if s.strip()]
    return parts or ([text.strip()] if text.strip() else [])


def _group_into_blocks(sentences: list[str], target_tokens: int) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    current_tokens = 0
    for sent in sentences:
        sent_tokens = _estimate_tokens(sent)
        if current and current_tokens + sent_tokens > target_tokens:
            blocks.append(" ".join(current))
            current = [sent]
            current_tokens = sent_tokens
        else:
            current.append(sent)
            current_tokens += sent_tokens
    if current:
        blocks.append(" ".join(current))
    return blocks


def split_parent_blocks(sections: list[dict], parent_tokens: int) -> list[RawChunk]:
    parents: list[RawChunk] = []
    for sec in sections:
        heading = sec.get("heading", "")
        text = (sec.get("text") or "").strip()
        if not text:
            continue
        protected, mapping = protect_terms(text)
        sentences = _split_sentences(protected)
        blocks = _group_into_blocks(sentences, parent_tokens)
        for block in blocks:
            restored = restore_terms(block, mapping)
            parents.append(
                RawChunk(
                    content=restored,
                    heading_path=[heading] if heading else [],
                    page=sec.get("page"),
                    source_type="text",
                )
            )
    return parents


def split_child_blocks(parent: RawChunk, child_tokens: int, overlap_tokens: int) -> list[RawChunk]:
    protected, mapping = protect_terms(parent.content)
    sentences = _split_sentences(protected)
    blocks = _group_into_blocks(sentences, child_tokens)
    children: list[RawChunk] = []

    for index, block in enumerate(blocks):
        if overlap_tokens > 0 and index > 0:
            prev = blocks[index - 1]
            prev_tokens = _estimate_tokens(prev)
            if prev_tokens > 0:
                keep = max(1, int(len(prev) * overlap_tokens / max(prev_tokens, 1)))
                block = prev[-keep:] + " " + block
        children.append(
            RawChunk(
                content=restore_terms(block, mapping),
                heading_path=parent.heading_path,
                page=parent.page,
                source_type=parent.source_type,
            )
        )
    return children
