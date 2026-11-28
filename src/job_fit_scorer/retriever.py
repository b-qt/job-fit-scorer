""" Chunk the resume by headings and use rank-bm25 to extract keywords/tool matching alongside the resume context so neither tool names or semantic experience get lost """

from __future__ import annotations
import re
from rank_bm25 import BM25Okapi


def chunk_markdown_resume(resume_md: str) -> list[str]:
    """Split a Markdown resume into logical sections and bullet groups."""
    sections = re.split(r"(?=^#{1,3}\s)", resume_md.strip(), flags=re.MULTILINE)
    chunks: list[str] = []
    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        # Keep short sections whole; split long experience sections by role/subheading or paragraphs
        if len(sec) <= 900:
            chunks.append(sec)
        else:
            parts = [p.strip() for p in sec.split("\n\n") if p.strip()]
            chunks.extend(parts)
    return chunks or [resume_md.strip()]


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+#.-]+", text.lower())


class ResumeRetriever:
    """BM25 lexical retriever over structured resume chunks."""

    def __init__(self, resume_md: str) -> None:
        self.full_resume = resume_md
        self.chunks = chunk_markdown_resume(resume_md)
        tokenized = [_tokenize(c) for c in self.chunks]
        self.bm25 = BM25Okapi(tokenized)

    def retrieve_for_requirements(self, queries: list[str], top_k: int = 2) -> str:
        """Retrieve the highest-matching resume sections across all JD requirements."""
        seen: dict[str, None] = {}
        for query in queries:
            tokens = _tokenize(query)
            if not tokens:
                continue
            scores = self.bm25.get_scores(tokens)
            ranked = sorted(range(len(self.chunks)), key=lambda i: scores[i], reverse=True)
            for idx in ranked[:top_k]:
                if scores[idx] > 0:
                    seen[self.chunks[idx]] = None
        if not seen:
            return self.full_resume
        return "\n\n---\n\n".join(seen.keys())