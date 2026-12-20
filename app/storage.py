"""SQLite persistence for uploaded contracts and chunks."""
import json
import sqlite3
from pathlib import Path

from .chunker import Chunk

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "contracts.db"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                page_count INTEGER NOT NULL,
                chunks_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_document(
    document_id: str,
    filename: str,
    page_count: int,
    chunks: list[Chunk],
) -> None:
    init_db()
    payload = [
        {
            "chunk_id": c.chunk_id,
            "page": c.page,
            "section": c.section,
            "text": c.text,
        }
        for c in chunks
    ]
    with _connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO documents
            (document_id, filename, page_count, chunks_json)
            VALUES (?, ?, ?, ?)
            """,
            (document_id, filename, page_count, json.dumps(payload)),
        )


def list_documents() -> list[dict]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT document_id, filename, page_count, chunks_json, created_at
            FROM documents
            ORDER BY created_at DESC
            """
        ).fetchall()
    return [
        {
            "document_id": r["document_id"],
            "filename": r["filename"],
            "page_count": r["page_count"],
            "chunk_count": len(json.loads(r["chunks_json"])),
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def load_document(document_id: str) -> dict | None:
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE document_id = ?",
            (document_id,),
        ).fetchone()
    if not row:
        return None
    raw_chunks = json.loads(row["chunks_json"])
    chunks = [Chunk(**c) for c in raw_chunks]
    return {
        "document_id": row["document_id"],
        "filename": row["filename"],
        "page_count": row["page_count"],
        "chunks": chunks,
    }


def delete_document(document_id: str) -> bool:
    init_db()
    with _connect() as conn:
        cur = conn.execute(
            "DELETE FROM documents WHERE document_id = ?",
            (document_id,),
        )
    return cur.rowcount > 0