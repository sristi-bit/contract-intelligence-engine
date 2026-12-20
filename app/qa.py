"""Question answering with citations and refusal.

Two modes:
- Extractive (default, no API key): the answer is built directly from the
  retrieved clause text. It cannot invent wording that is not in the
  contract, which is exactly the safety property we want to demonstrate.
- LLM (optional): if LLM_API_KEY is set in the environment, an
  OpenAI-compatible chat API rewrites the evidence into a fluent answer.
  The prompt forbids using anything outside the retrieved chunks, and the
  citations still come from retrieval, not from the model.

Refusal: if the best retrieval score is below MIN_SCORE, we refuse instead
of guessing. Tune MIN_SCORE with your evaluation set (see README).
"""
import os

import httpx

from .retriever import Hit, Retriever

MIN_SCORE = 0.08
REFUSAL = "I could not find this in the uploaded contract."


def _extractive_answer(hits: list[Hit]) -> str:
    best = hits[0].chunk
    where = f"page {best.page}"
    if best.section:
        where += f", section '{best.section}'"
    return f"According to {where}: {best.text}"


def _llm_answer(question: str, hits: list[Hit]) -> str | None:
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        return None
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    evidence = "\n\n".join(
        f"[page {h.chunk.page}] {h.chunk.text}" for h in hits
    )
    prompt = (
        "Answer the question using ONLY the contract excerpts below. "
        "If the excerpts do not contain the answer, reply exactly: "
        f"'{REFUSAL}'\n\nExcerpts:\n{evidence}\n\nQuestion: {question}"
    )
    try:
        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None  # fall back to extractive; never fail the request


def answer_question(retriever: Retriever, question: str) -> dict:
    hits = [h for h in retriever.search(question) if h.score >= MIN_SCORE]
    if not hits:
        return {"answer": REFUSAL, "citations": [], "confidence": "low"}
    answer = _llm_answer(question, hits) or _extractive_answer(hits)
    citations = [
        {
            "page": h.chunk.page,
            "section": h.chunk.section,
            "quote": h.chunk.text,
            "score": round(h.score, 3),
        }
        for h in hits
    ]
    return {
        "answer": answer,
        "citations": citations,
        "confidence": "high" if hits[0].score >= 0.25 else "medium",
    }
