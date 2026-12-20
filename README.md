# Contract Intelligence Engine

Upload a contract PDF, ask questions in plain English, and get answers that
cite the exact page and clause they came from. If the contract does not
contain the answer, the system refuses instead of guessing.

> **Boundary:** this is a document-understanding tool, **not legal advice**.
> It shows you what a contract says; it does not tell you what to sign.

This is a working starter. It runs end to end today, and the checklist at
the bottom lists the extensions to build yourself, in your own commits, to
make it a flagship portfolio project.

## Architecture

```text
Browser (static/index.html)
   |  upload PDF / ask question
   v
FastAPI (app/main.py)
   |-- app/pdf_extractor.py   PDF -> text, page by page (pypdf)
   |-- app/chunker.py         pages -> clause-aware chunks + page/section metadata
   |-- app/retriever.py       TF-IDF index over chunks, cosine-similarity search
   `-- app/qa.py              cited answer, or refusal if evidence is weak
                              (optional LLM rewrite if LLM_API_KEY is set)
```

Design rule: retrieval supplies the evidence, citations come from retrieval,
and unsupported questions are refused. The optional LLM only rewrites the
retrieved evidence into fluent text; it never decides what is true.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000, upload `sample_data/sample-contract.pdf`, and try:

- "What is the termination notice period?" (answer cites page 1)
- "How much is the monthly fee?"
- "What law governs this agreement?" (page 2)
- "What is the stock option vesting schedule?" (should refuse: not in the contract)

Run the tests:

```bash
python -m pytest tests/ -q
```

Optional LLM answers: copy `.env.example` to `.env`, add an API key for any
OpenAI-compatible endpoint, and load it before starting (for example
`export $(cat .env | xargs)`). Without a key, answers are extractive:
quoted directly from the clause, so they cannot invent wording.

## How each file works

- `app/pdf_extractor.py` — reads the PDF with pypdf and returns one `Page`
  per page. Page numbers are preserved from step one because citations need
  them. Scanned/image PDFs produce no text; the API returns a clear 422
  error for those (OCR is an extension below).
- `app/chunker.py` — clause-aware chunking. It detects numbered or ALL-CAPS
  section headings, keeps each section together, splits over-long sections
  into overlapping windows, and never merges across pages, so every chunk
  has one true page number and its section heading.
- `app/retriever.py` — builds a TF-IDF index (scikit-learn) over
  heading + chunk text and returns the top-k chunks by cosine similarity.
  TF-IDF is the starter backend: free, local, no downloads. Its weakness is
  matching words rather than meaning. The interface (`search` returns scored
  chunks) is designed so you can swap in sentence-transformers embeddings +
  FAISS/Chroma without touching the rest of the app.
- `app/qa.py` — if the best retrieval score is below `MIN_SCORE`, refuse.
  Otherwise answer extractively from the top clause, or via the optional
  LLM with a prompt that forbids using anything outside the excerpts.
  Citations (page, section, quote, score) always come from retrieval.
- `app/main.py` — FastAPI routes: `GET /` (UI), `GET /health`,
  `POST /documents` (upload + index), `POST /documents/{id}/ask`.
  Documents are stored in memory in the starter; they are lost on restart.
- `static/index.html` — single-page UI: upload, ask, see answer + citations.
- `tests/test_pipeline.py` — chunking metadata, long-section splitting,
  retrieval, page citation, refusal, and an end-to-end API test.

## Interview talking points

- "Why clause-aware chunking?" Fixed-size splitting cuts clauses in half and
  loses the heading; section-aware chunks keep the legal unit intact and
  carry page metadata for citations.
- "How do you stop hallucination?" Three layers: answers are built only from
  retrieved chunks, citations quote the source text, and weak retrieval
  triggers an explicit refusal instead of a guess.
- "Why TF-IDF first?" It is a measurable baseline that runs anywhere for
  free. The roadmap swaps in embeddings and compares retrieval quality on a
  labelled question set rather than assuming the bigger model is better.
- "What are the limitations?" Scanned PDFs need OCR; TF-IDF misses
  paraphrases; in-memory storage does not persist; the refusal threshold
  needs tuning on real evaluation data.

## Make it yours — extension checklist

Do these in your own commits, one at a time, and write what you learned in
the commit message or README. This is what turns a starter into your project.

1. [ ] Run it, break it, and add a test for the first bug you find.
2. [ ] Clause dashboard: extract parties, effective date, term, payment,
       termination, confidentiality, liability, governing law into structured
       JSON with an evidence quote and page for each.
3. [ ] Review flags: deterministic rules for auto-renewal, missing
       termination clause, long lock-in, one-sided liability. Present as
       "review points", never legal conclusions.
4. [ ] Evaluation set: 30-50 labelled questions (direct, numeric,
       cross-section, missing-information, prompt-injection) and a script
       reporting retrieval hit rate, citation accuracy, refusal accuracy and
       latency. Put the real numbers in this README, even if imperfect.
5. [ ] Compare chunk sizes (e.g. 600 vs 1200 chars) on the evaluation set
       and report which retrieves the correct clause more often.
6. [ ] Swap TF-IDF for sentence-transformers embeddings + FAISS or Chroma;
       re-run the evaluation and compare against the TF-IDF baseline.
7. [ ] Persist documents and chunks in SQLite so uploads survive restarts.
8. [ ] OCR fallback for scanned PDFs (e.g. pytesseract) behind the 422 error.
9. [ ] Dockerfile + GitHub Actions CI running the tests on every push.
10. [ ] Deploy a live demo with the sample contract preloaded, add a
        screenshot/GIF and the demo link at the top of this README.
11. [ ] Tune `MIN_SCORE` in `app/qa.py` using your evaluation set and
        document the trade-off you chose.

Only claim metrics on your resume that you actually measured in step 4.
