"""FastAPI app: upload a contract PDF, ask questions, get cited answers."""
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .analyzer import analyze_chunks
from .chunker import chunk_pages
from .pdf_extractor import extract_pages
from .qa import answer_question
from .retriever import Retriever
from .storage import delete_document, init_db, list_documents, load_document, save_document

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB

app = FastAPI(title="Contract Intelligence Engine")
STATIC = Path(__file__).resolve().parent.parent / "static"


class AskRequest(BaseModel):
    question: str


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "documents": len(list_documents())}


@app.get("/documents")
def get_documents():
    return {"documents": list_documents()}


@app.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file.")
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "PDF exceeds the 15 MB upload limit.")
    try:
        pages = extract_pages(data)
    except Exception:
        raise HTTPException(400, "Could not read that PDF.")
    if not any(p.text for p in pages):
        raise HTTPException(
            422,
            "No text found in this PDF. It may be a scanned image; "
            "OCR support is a planned extension.",
        )
    chunks = chunk_pages(pages)
    doc_id = uuid.uuid4().hex[:12]
    save_document(doc_id, filename, len(pages), chunks)
    return {
        "document_id": doc_id,
        "filename": filename,
        "page_count": len(pages),
        "chunk_count": len(chunks),
    }


@app.post("/documents/{document_id}/ask")
def ask(document_id: str, body: AskRequest):
    doc = load_document(document_id)
    if doc is None:
        raise HTTPException(404, "Document not found. Upload it again.")
    if not body.question.strip():
        raise HTTPException(400, "Question is empty.")
    retriever = Retriever(doc["chunks"])
    return answer_question(retriever, body.question)


@app.get("/documents/{document_id}/analyze")
def analyze(document_id: str):
    doc = load_document(document_id)
    if doc is None:
        raise HTTPException(404, "Document not found. Upload it again.")
    return {
        "document_id": document_id,
        "filename": doc["filename"],
        **analyze_chunks(doc["chunks"]),
    }


@app.delete("/documents/{document_id}")
def remove_document(document_id: str):
    if not delete_document(document_id):
        raise HTTPException(404, "Document not found.")
    return {"deleted": True, "document_id": document_id}