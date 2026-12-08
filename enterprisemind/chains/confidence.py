"""STEP 5 - confidence = retrieval strength, capped by the LLM's own rating."""
from statistics import mean

import config

_RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
_NAME = {v: k for k, v in _RANK.items()}


def score_confidence(cited: list[dict], llm_confidence: str) -> tuple[str, float]:
    doc_scores = [i["score"] for i in cited if i["kind"] == "doc"]
    if doc_scores:
        avg = mean(sorted(doc_scores, reverse=True)[:3])
        base = ("HIGH" if avg >= config.HIGH_RELEVANCE
                else "MEDIUM" if avg >= config.MEDIUM_RELEVANCE else "LOW")
    else:  # exact database row: retrieval is not fuzzy
        avg, base = 1.0, "HIGH"
    return _NAME[min(_RANK[base], _RANK[llm_confidence])], avg
