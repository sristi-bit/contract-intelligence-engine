"""Clause-aware chunking.

Contracts are structured: numbered sections with headings like
"4. Termination". Splitting blindly every N characters can cut a clause in
half and separate it from its heading. Instead we:

1. Detect section headings (numbered or ALL-CAPS lines).
2. Keep each section together where possible.
3. If a section is too long, split it into overlapping windows so context
   is not lost at the cut points.
4. Never merge text across pages, so every chunk has one true page number
   for citations.
"""
import re
from dataclasses import dataclass

from .pdf_extractor import Page

HEADING_RE = re.compile(
    r"^\s*(\d+(?:\.\d+)*\.?\s+[A-Z][A-Za-z ,&/-]{2,60}|[A-Z][A-Z ,&/-]{4,60})\s*$"
)


@dataclass
class Chunk:
    chunk_id: int
    page: int
    section: str | None
    text: str


def _split_long(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    pieces, start = [], 0
    while start < len(text):
        end = start + max_chars
        pieces.append(text[start:end].strip())
        if end >= len(text):
            break
        start = end - overlap
    return [p for p in pieces if p]


def chunk_pages(
    pages: list[Page], max_chars: int = 1200, overlap: int = 200
) -> list[Chunk]:
    chunks: list[Chunk] = []
    current_section: str | None = None

    for page in pages:
        # Group the page's lines under the heading they belong to.
        groups: list[tuple[str | None, list[str]]] = [(current_section, [])]
        for line in page.text.splitlines():
            line = line.strip()
            if not line:
                continue
            if HEADING_RE.match(line):
                current_section = line
                groups.append((current_section, []))
            else:
                groups[-1][1].append(line)

        for section, lines in groups:
            if not lines:
                continue
            body = " ".join(lines)
            for piece in _split_long(body, max_chars, overlap):
                chunks.append(
                    Chunk(
                        chunk_id=len(chunks),
                        page=page.number,
                        section=section,
                        text=piece,
                    )
                )
    return chunks
