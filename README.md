# Contract Intelligence Engine

![CI](https://github.com/sristi-bit/contract-intelligence-engine/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)

A **citation-backed, refusal-enabled RAG engine** for analyzing contract PDFs. Upload a contract, ask questions with exact page and section citations, and run automated clause extraction—built with **SQLite persistence**, **deterministic review flags**, and a **modern dark-glass web UI**.

> **Disclaimer:** This tool performs automated document analysis only and does not provide legal advice.

---

## Why This Project Stands Out

* **Grounded Answers with Refusal:** Uses TF-IDF cosine similarity retrieval with strict confidence thresholds. Every answer cites the exact **page**, **section**, and **source quote**—if the answer isn't in the contract, the engine refuses rather than hallucinating.
* **Deterministic Clause Review:** Automatically extracts key contract clauses (termination, payment, governing law, confidentiality, liability, etc.) and surfaces neutral review flags with severity levels (`HIGH`, `MEDIUM`, `LOW`).
* **Persistent Storage:** Indexed documents and chunks are persisted locally in **SQLite** (`data/contracts.db`), allowing users to switch between or delete saved contracts without re-uploading.
* **Production-Ready Workflow:** Includes automated **pytest** coverage, **GitHub Actions CI**, and a **Dockerfile** for one-command deployment.

---

## Architecture

```text
PDF Upload (max 15 MB)
   │
   ▼
app/pdf_extractor.py  ──► Extracts page-indexed text (pypdf)
   │
   ▼
app/chunker.py        ──► Splits pages into section-aware overlapping chunks
   │
   ▼
app/storage.py        ──► Persists metadata & chunks in SQLite (data/contracts.db)
   │
   ├──► app/retriever.py + app/qa.py   ──► TF-IDF ranking → cited answer OR refusal
   └──► app/analyzer.py                ──► Deterministic clause extraction & review flags
   │
   ▼
app/main.py (FastAPI REST API) ◄──► static/index.html (Dark-Glass UI)
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/documents` | Upload, extract, chunk, and index a text-based PDF |
| `GET` | `/documents` | List all indexed contracts stored in SQLite |
| `DELETE` | `/documents/{document_id}` | Delete a contract and its indexed chunks |
| `POST` | `/documents/{document_id}/ask` | Ask a question and get a citation-backed answer or refusal |
| `GET` | `/documents/{document_id}/analyze` | Extract key clauses and generate review flags |

Interactive Swagger docs are automatically available at `/docs` when the server is running.

---

## Quickstart (Local)

```bash
# 1. Clone the repository
git clone [https://github.com/sristi-bit/contract-intelligence-engine.git](https://github.com/sristi-bit/contract-intelligence-engine.git)
cd contract-intelligence-engine

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the FastAPI server
uvicorn app.main:app --reload
```

Open **`http://127.0.0.1:8000`** in your browser, upload `sample_data/sample-contract.pdf`, and test both **Ask Questions** and **Clause Review**.

### Run with Docker

```bash
docker build -t contract-intelligence-engine .
docker run -p 8000:8000 contract-intelligence-engine
```

---

## Testing & CI

Run the automated test suite locally:

```bash
python -m pytest tests/ -q
```

Every push and pull request to `main` triggers the **GitHub Actions CI** workflow (`.github/workflows/ci.yml`), which installs dependencies and runs `pytest` automatically.

---

## Project Structure

```text
contract-intelligence-engine/
├── app/
│   ├── main.py            # FastAPI routes & static UI serving
│   ├── pdf_extractor.py   # PDF text extraction
│   ├── chunker.py         # Page & section chunking
│   ├── retriever.py       # TF-IDF similarity retriever
│   ├── qa.py              # Citation-backed Q&A with refusal logic
│   ├── analyzer.py        # Deterministic clause & flag extractor
│   └── storage.py         # SQLite persistence layer
├── static/
│   └── index.html         # Single-page dark-glass frontend UI
├── sample_data/
│   └── sample-contract.pdf
├── tests/
│   └── test_pipeline.py   # End-to-end API & pipeline tests
├── .github/workflows/
│   └── ci.yml             # GitHub Actions CI
├── Dockerfile
└── requirements.txt
```

---

## Future Improvements

* Add OCR fallback (Tesseract) for scanned image-based PDFs.
* Swap TF-IDF retrieval for hybrid BM25 + dense vector embeddings.
* Add multi-contract comparison mode to diff clauses across agreements.