import uuid

import httpx
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.eval import EvalSample
from app.services.eval import judge, metrics


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:24]}"


def _judge_note(rec: float, prec: float, faith: float, rel: float) -> str:
    if faith < 0.5:
        return "答案与标准答案的资料支撑度偏低，需核对检索内容与生成依据"
    if rel < 0.5:
        return "答案与问题相关性不足，存在答非所问或偏题风险"
    if rec < 0.5:
        return "参考分块召回不足，可能漏检关键依据"
    return "答案切题且有检索资料支撑"


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=2, trust_env=False)


async def _probe_alive() -> bool:
    try:
        async with _client() as client:
            resp = await client.get(f"{settings.retrieval_service_url}/api/v1/health")
            return resp.status_code == 200
    except Exception as exc:
        logger.warning(f"retrieval service unavailable: {exc}")
        return False


async def _retrieve(
    db: AsyncSession,
    kb_id: str,
    question: str,
    top_k: int,
    alive: bool,
    enable_rerank: bool = False,
    filters: dict | None = None,
) -> list[dict]:
    if alive:
        try:
            async with _client() as client:
                body: dict = {"kb_id": kb_id, "query": question, "top_k": top_k, "enable_rerank": enable_rerank}
                if filters:
                    body["filters"] = filters
                resp = await client.post(
                    f"{settings.retrieval_service_url}/api/v1/retrieval/search",
                    json=body,
                )
                resp.raise_for_status()
                return resp.json().get("data", {}).get("results", [])
        except Exception as exc:
            logger.warning(f"retrieve fallback to local keyword: {exc}")

    stmt = (
        select(Chunk.content, Chunk.chunk_id, Document.kb_id)
        .join(Document, Chunk.document_id == Document.document_id)
        .where(Document.kb_id == kb_id)
    )
    chunks = (await db.execute(stmt)).all()
    scored = sorted(
        chunks,
        key=lambda row: metrics.keyword_score(question, row.content),
        reverse=True,
    )
    return [
        {"chunk_id": row.chunk_id, "child_content": row.content, "parent_content": row.content}
        for row in scored[:top_k]
    ]


async def _generate_answer(
    question: str,
    retrieved: list[dict],
    alive: bool,
    kb_id: str = "",
    enable_rerank: bool = False,
    history: list | None = None,
) -> str:
    if alive:
        try:
            async with _client() as client:
                resp = await client.post(
                    f"{settings.retrieval_service_url}/api/v1/chat/completion",
                    json={
                        "kb_id": kb_id,
                        "query": question,
                        "history": history or [],
                        "top_k": 5,
                        "enable_rerank": enable_rerank,
                    },
                )
                resp.raise_for_status()
                return resp.json().get("data", {}).get("answer", "")
        except Exception:
            pass
    if not retrieved:
        return ""
    return retrieved[0].get("child_content", "")


async def run_evaluation(db: AsyncSession, dataset_id: str, kb_id: str, params: dict) -> dict:
    samples = (await db.execute(select(EvalSample).where(EvalSample.dataset_id == dataset_id))).scalars().all()
    top_k = params.get("top_k", 5)
    enable_rerank = bool(params.get("enable_rerank", False))
    filters = params.get("filters")
    history = params.get("history") or []
    alive = await _probe_alive()
    rows: list[dict] = []
    agg = {"recall@k": [], "precision@k": [], "faithfulness": [], "relevancy": []}
    by_scenario: dict[str, dict] = {}

    for sample in samples:
        retrieved = await _retrieve(db, kb_id, sample.question, top_k, alive, enable_rerank, filters)
        retrieved_ids = [r.get("chunk_id") for r in retrieved]
        answer = await _generate_answer(sample.question, retrieved, alive, kb_id, enable_rerank, history)
        retrieved_text = "\n".join(r.get("child_content", "") for r in retrieved)

        rec = metrics.recall_at_k(sample.reference_chunk_ids or [], retrieved_ids)
        prec = metrics.precision_at_k(sample.reference_chunk_ids or [], retrieved_ids)
        faith = await judge.score_faithfulness(answer, sample.ground_truth, retrieved_text)
        rel = await judge.score_relevancy(sample.question, answer)

        for key, val in [("recall@k", rec), ("precision@k", prec), ("faithfulness", faith), ("relevancy", rel)]:
            agg[key].append(val)

        bucket = by_scenario.setdefault(sample.scenario, {"recall@k": [], "precision@k": [], "faithfulness": [], "relevancy": []})
        for key, val in [("recall@k", rec), ("precision@k", prec), ("faithfulness", faith), ("relevancy", rel)]:
            bucket[key].append(val)

        rows.append({
            "sample_id": sample.sample_id,
            "question": sample.question,
            "answer": answer,
            "retrieved_ids": retrieved_ids,
            "retrieved_chunks": [
                {"chunk_id": r.get("chunk_id"), "child_content": r.get("child_content", "")}
                for r in retrieved
            ],
            "judge_note": _judge_note(rec, prec, faith, rel),
            "recall@k": rec,
            "precision@k": prec,
            "faithfulness": faith,
            "relevancy": rel,
        })

    summary = {k: round(sum(v) / len(v), 4) if v else 0.0 for k, v in agg.items()}
    summary["sample_count"] = len(samples)

    breakdown = []
    for scenario, vals in by_scenario.items():
        breakdown.append({
            "scenario": scenario,
            **{k: round(sum(v) / len(v), 4) if v else 0.0 for k, v in vals.items()},
        })

    return {"summary": summary, "scenario_breakdown": breakdown, "rows": rows}
