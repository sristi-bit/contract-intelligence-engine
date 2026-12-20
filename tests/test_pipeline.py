"""Tests for chunking, retrieval, refusal, and the API end to end."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.chunker import chunk_pages
from app.main import app
from app.pdf_extractor import Page, extract_pages
from app.qa import REFUSAL, answer_question
from app.retriever import Retriever

SAMPLE = Path(__file__).resolve().parent.parent / "sample_data" / "sample-contract.pdf"


def make_retriever() -> Retriever:
    pages = extract_pages(SAMPLE.read_bytes())
    return Retriever(chunk_pages(pages))


def test_chunking_keeps_page_and_section():
    pages = [
        Page(1, "1. Payment\nInvoices are due within thirty days."),
        Page(2, "2. Termination\nEither party may terminate with notice."),
    ]
    chunks = chunk_pages(pages)
    assert chunks[0].page == 1 and "Payment" in chunks[0].section
    assert chunks[1].page == 2 and "Termination" in chunks[1].section


def test_chunking_splits_long_sections_with_overlap():
    pages = [Page(1, "1. Scope\n" + "word " * 600)]
    chunks = chunk_pages(pages, max_chars=500, overlap=100)
    assert len(chunks) > 1
    assert all(c.page == 1 for c in chunks)


def test_retrieval_finds_termination_clause():
    hits = make_retriever().search("termination notice period")
    assert hits and "terminate" in hits[0].chunk.text.lower()


def test_answer_cites_page():
    result = answer_question(make_retriever(), "How much is the monthly fee?")
    assert result["citations"], "expected at least one citation"
    assert "50000" in result["citations"][0]["quote"]


def test_refusal_when_not_in_contract():
    result = answer_question(
        make_retriever(), "What is the employee stock option vesting schedule?"
    )
    assert result["answer"] == REFUSAL
    assert result["citations"] == []


def test_api_upload_and_ask():
    client = TestClient(app)
    with open(SAMPLE, "rb") as f:
        r = client.post(
            "/documents",
            files={"file": ("sample-contract.pdf", f, "application/pdf")},
        )
    assert r.status_code == 200
    doc_id = r.json()["document_id"]
    r = client.post(
        f"/documents/{doc_id}/ask",
        json={"question": "What law governs this agreement?"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["citations"] and body["citations"][0]["page"] == 2
