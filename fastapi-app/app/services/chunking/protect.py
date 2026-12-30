import re

PROTECTED_PATTERNS = [
    r"\b[A-Z]+-[A-Z0-9]+\b",
    r"\b[A-Za-z]+-[A-Za-z0-9]+\b",
    r"\b[A-Za-z]+[A-Z][A-Za-z0-9]*\b",
    r"\b[A-Z0-9]+-[0-9]+[A-Za-z0-9]*\b",
]

_PATTERN = re.compile("|".join(f"(?:{p})" for p in PROTECTED_PATTERNS))
_PLACEHOLDER = "\u0001PROT{idx}\u0002"


def protect_terms(text: str) -> tuple[str, dict[str, str]]:
    matches = _PATTERN.findall(text)
    mapping: dict[str, str] = {}
    for idx, term in enumerate(matches):
        token = _PLACEHOLDER.format(idx=idx)
        mapping[token] = term
        text = text.replace(term, token)
    return text, mapping


def restore_terms(text: str, mapping: dict[str, str]) -> str:
    for token, term in mapping.items():
        text = text.replace(token, term)
    return text
