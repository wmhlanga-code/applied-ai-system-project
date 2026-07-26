"""Dependency-free TF-IDF retriever over the strategy knowledge base.

This is the retrieval half of the coach's RAG (retrieval-augmented
generation) pipeline. Markdown documents under ``knowledge/`` are split into
chunks at each ``##`` heading, indexed with TF-IDF, and ranked against a
query built from the current game situation. The coach then augments its
rule-based tip with the top-scoring chunk.

Design notes:
* Pure standard library — no numpy/sklearn — so the game stays reproducible
  and installable with only ``streamlit`` + ``pytest``.
* Multiple data sources: every ``*.md`` file in the knowledge directory is a
  separate source, and each ``##`` section within it is a separately
  retrievable chunk.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


@dataclass
class Chunk:
    """One retrievable passage of the knowledge base."""

    doc_id: str          # e.g. "strategies.md#opening-move"
    source: str          # file name the chunk came from
    title: str           # section heading
    text: str            # section body (heading + prose)
    tf: Counter = field(default_factory=Counter)


@dataclass
class RetrievedChunk:
    """A chunk paired with its similarity score for a given query."""

    chunk: Chunk
    score: float

    @property
    def doc_id(self) -> str:
        return self.chunk.doc_id

    @property
    def source(self) -> str:
        return self.chunk.source

    @property
    def title(self) -> str:
        return self.chunk.title

    @property
    def text(self) -> str:
        return self.chunk.text


def _split_into_chunks(source: str, content: str) -> List[Chunk]:
    """Split a markdown document into (heading, body) chunks at each `##`."""
    chunks: List[Chunk] = []
    current_title: Optional[str] = None
    current_lines: List[str] = []

    def flush():
        if current_title is not None:
            body = "\n".join(current_lines).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", current_title.lower()).strip("-")
            text = f"{current_title}\n{body}".strip()
            chunks.append(
                Chunk(
                    doc_id=f"{source}#{slug}",
                    source=source,
                    title=current_title,
                    text=text,
                )
            )

    for line in content.splitlines():
        if line.startswith("## "):
            flush()
            current_title = line[3:].strip()
            current_lines = []
        elif line.startswith("# "):
            # Top-level document title; not a retrievable chunk on its own.
            continue
        else:
            current_lines.append(line)
    flush()
    return chunks


class Retriever:
    """Loads the knowledge base and ranks chunks by TF-IDF cosine similarity."""

    def __init__(self, knowledge_dir: Path = KNOWLEDGE_DIR):
        self.knowledge_dir = Path(knowledge_dir)
        self.chunks: List[Chunk] = []
        self.idf: Dict[str, float] = {}
        self._load()

    def _load(self) -> None:
        if not self.knowledge_dir.exists():
            raise FileNotFoundError(
                f"Knowledge directory not found: {self.knowledge_dir}"
            )
        for path in sorted(self.knowledge_dir.glob("*.md")):
            content = path.read_text(encoding="utf-8")
            self.chunks.extend(_split_into_chunks(path.name, content))

        if not self.chunks:
            raise ValueError(
                f"No document chunks loaded from {self.knowledge_dir}"
            )

        # Term frequencies per chunk.
        for chunk in self.chunks:
            chunk.tf = Counter(_tokenize(chunk.text))

        # Inverse document frequency across all chunks.
        n_docs = len(self.chunks)
        df: Counter = Counter()
        for chunk in self.chunks:
            for term in chunk.tf:
                df[term] += 1
        self.idf = {
            term: math.log((n_docs + 1) / (count + 1)) + 1.0
            for term, count in df.items()
        }

    def _vector(self, tf: Counter) -> Dict[str, float]:
        return {term: freq * self.idf.get(term, 0.0) for term, freq in tf.items()}

    @staticmethod
    def _cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
        if not a or not b:
            return 0.0
        # Iterate the smaller vector for the dot product.
        if len(a) > len(b):
            a, b = b, a
        dot = sum(weight * b.get(term, 0.0) for term, weight in a.items())
        norm_a = math.sqrt(sum(w * w for w in a.values()))
        norm_b = math.sqrt(sum(w * w for w in b.values()))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    def retrieve(self, query: str, top_k: int = 1) -> List[RetrievedChunk]:
        """Return the ``top_k`` chunks most similar to ``query``.

        Args:
            query: Natural-language description of the current situation.
            top_k: How many chunks to return, ranked by descending score.

        Returns:
            A list of :class:`RetrievedChunk`. Empty only if the query has no
            terms in common with the corpus.
        """
        q_vec = self._vector(Counter(_tokenize(query)))
        scored = [
            RetrievedChunk(chunk=chunk, score=self._cosine(q_vec, self._vector(chunk.tf)))
            for chunk in self.chunks
        ]
        scored = [r for r in scored if r.score > 0.0]
        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:top_k]

    @property
    def sources(self) -> List[str]:
        """Distinct source files currently indexed."""
        return sorted({chunk.source for chunk in self.chunks})
