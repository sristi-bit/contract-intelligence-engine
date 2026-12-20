"""Retrieval: find the chunks most relevant to a question.

Default backend is TF-IDF (scikit-learn). It runs anywhere, needs no API
key and no model download, which makes it a good starter. Its weakness:
it matches words, not meaning ("notice period" vs "days of warning" may
miss). The upgrade path, noted in the README, is sentence-transformers
embeddings + a vector store such as FAISS or Chroma. The interface here
(search returns scored chunks) stays the same either way, so swapping the
backend does not touch the rest of the app.
"""
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .chunker import Chunk


@dataclass
class Hit:
    chunk: Chunk
    score: float


class Retriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(stop_words="english")
        # Index section heading + text so "termination" matches its clause.
        corpus = [f"{c.section or ''} {c.text}" for c in chunks]
        self.matrix = self.vectorizer.fit_transform(corpus) if corpus else None

    def search(self, question: str, top_k: int = 4) -> list[Hit]:
        if self.matrix is None:
            return []
        q = self.vectorizer.transform([question])
        scores = cosine_similarity(q, self.matrix)[0]
        ranked = sorted(range(len(self.chunks)), key=lambda i: -scores[i])
        return [
            Hit(chunk=self.chunks[i], score=float(scores[i]))
            for i in ranked[:top_k]
        ]
