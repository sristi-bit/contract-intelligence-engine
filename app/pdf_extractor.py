"""Extract text from a PDF, page by page.

Page numbers are kept from the very first step because every answer this
project gives must cite the page it came from.
"""
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader


@dataclass
class Page:
    number: int  # 1-based, the way a human counts pages
    text: str


def extract_pages(pdf_bytes: bytes) -> list[Page]:
    reader = PdfReader(BytesIO(pdf_bytes))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        pages.append(Page(number=i, text=text))
    return pages
