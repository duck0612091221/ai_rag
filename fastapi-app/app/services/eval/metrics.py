import re

_WORD = re.compile(r"[A-Za-z0-9]+")


def _tokens(text: str) -> set[str]:
    text = text.lower()
    en = set(_WORD.findall(text))
    cn = [ch for ch in text if "\u4e00" <= ch <= "\u9fff"]
    bigrams = {cn[i] + cn[i + 1] for i in range(len(cn) - 1)}
    return en | bigrams


def recall_at_k(reference_ids: list[str], retrieved_ids: list[str]) -> float:
    if not reference_ids:
        return 0.0
    hit = len(set(reference_ids) & set(retrieved_ids))
    return round(hit / len(set(reference_ids)), 4)


def precision_at_k(reference_ids: list[str], retrieved_ids: list[str]) -> float:
    if not retrieved_ids:
        return 0.0
    hit = len(set(reference_ids) & set(retrieved_ids))
    return round(hit / len(retrieved_ids), 4)


def faithfulness(answer: str, ground_truth: str, retrieved_text: str) -> float:
    if not answer:
        return 0.0
    truth_tokens = _tokens(ground_truth)
    if not truth_tokens:
        return 0.5
    answer_tokens = _tokens(answer)
    supported = truth_tokens & answer_tokens
    return round(len(supported) / len(truth_tokens), 4)


def relevancy(question: str, answer: str) -> float:
    if not answer:
        return 0.0
    q_tokens = _tokens(question)
    if not q_tokens:
        return 0.5
    a_tokens = _tokens(answer)
    return round(len(q_tokens & a_tokens) / len(q_tokens), 4)


def keyword_score(question: str, content: str) -> int:
    return len(_tokens(question) & _tokens(content))
