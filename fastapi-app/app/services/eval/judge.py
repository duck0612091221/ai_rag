import re

from loguru import logger
from openai import AsyncOpenAI

from app.core.config import settings
from app.services.eval import metrics


def _client() -> AsyncOpenAI | None:
    if not settings.dashscope_api_key:
        return None
    return AsyncOpenAI(
        api_key=settings.dashscope_api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )


async def _ask(prompt: str) -> float | None:
    client = _client()
    if client is None:
        return None
    try:
        resp = await client.chat.completions.create(
            model=settings.judge_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=64,
        )
        raw = resp.choices[0].message.content or ""
        match = re.search(r"[-+]?\d*\.?\d+", raw)
        if not match:
            return None
        return max(0.0, min(1.0, float(match.group())))
    except Exception as exc:
        logger.warning(f"LLM judge failed, fallback to heuristic: {exc}")
        return None


async def score_faithfulness(answer: str, ground_truth: str, retrieved_text: str) -> float:
    prompt = (
        "你是 RAG 质量评测裁判。请判断【模型答案】相对【标准答案】是否被【参考资料】支持，"
        "只输出 0 到 1 之间的分数：1 表示答案与标准答案一致且全部有资料支撑，0 表示包含无关信息或与标准答案矛盾。\n"
        f"【标准答案】{ground_truth}\n【参考资料】{retrieved_text}\n【模型答案】{answer}\n只回复一个数值分数。"
    )
    score = await _ask(prompt)
    return round(score, 4) if score is not None else metrics.faithfulness(answer, ground_truth, retrieved_text)


async def score_relevancy(question: str, answer: str) -> float:
    prompt = (
        "你是 RAG 质量评测裁判。请判断【模型答案】是否切题回答了【用户问题】，"
        "只输出 0 到 1 之间的分数：1 表示完全回答了问题，0 表示答非所问或与问题无关。\n"
        f"【用户问题】{question}\n【模型答案】{answer}\n只回复一个数值分数。"
    )
    score = await _ask(prompt)
    return round(score, 4) if score is not None else metrics.relevancy(question, answer)
