"""Deterministic clause extraction and review-point flags.

Presents extracted facts and neutral review points—never legal advice.
"""
import re

from .chunker import Chunk

CLAUSE_KEYWORDS: dict[str, list[str]] = {
    "parties": ["parties", "between", "provider", "client"],
    "term": ["term", "begins on", "continues for", "renewal"],
    "payment": ["payment", "fee", "invoice", "due within", "interest"],
    "termination": ["termination", "terminate", "notice"],
    "confidentiality": ["confidentiality", "confidential", "secret"],
    "liability": ["liability", "liable", "damages", "exceed"],
    "governing_law": ["governing law", "governed by", "laws of", "disputes", "courts"],
}


def _find_best_chunk(chunks: list[Chunk], keywords: list[str]) -> Chunk | None:
    best_chunk = None
    best_hits = 0
    for chunk in chunks:
        haystack = f"{chunk.section or ''} {chunk.text}".lower()
        hits = sum(1 for kw in keywords if kw in haystack)
        if hits > best_hits:
            best_hits = hits
            best_chunk = chunk
    return best_chunk


def analyze_chunks(chunks: list[Chunk]) -> dict:
    clauses: dict[str, dict | None] = {}
    for name, keywords in CLAUSE_KEYWORDS.items():
        match = _find_best_chunk(chunks, keywords)
        if match:
            clauses[name] = {
                "page": match.page,
                "section": match.section,
                "quote": match.text,
            }
        else:
            clauses[name] = None

    full_text = " ".join(c.text for c in chunks).lower()
    review_flags: list[dict] = []

    if re.search(r"renews?\s+automatically|auto[- ]?renew", full_text):
        review_flags.append({
            "severity": "medium",
            "title": "Auto-renewal clause detected",
            "detail": "Contract mentions automatic renewal. Verify the non-renewal notice window.",
        })

    if clauses["termination"] is None:
        review_flags.append({
            "severity": "high",
            "title": "No clear termination clause found",
            "detail": "Verify how either party can exit the agreement.",
        })

    if re.search(r"shall not exceed the fees paid", full_text):
        review_flags.append({
            "severity": "medium",
            "title": "Liability cap detected",
            "detail": "Total liability appears capped to prior fees paid. Confirm whether the cap is balanced.",
        })

    if "late payments attract interest" in full_text or "late fee" in full_text:
        review_flags.append({
            "severity": "low",
            "title": "Late-payment interest/fee noted",
            "detail": "Late invoices may incur extra charges. Check payment due dates.",
        })

    return {
        "clauses": clauses,
        "review_flags": review_flags,
        "disclaimer": "Document-understanding output only, not legal advice.",
    }