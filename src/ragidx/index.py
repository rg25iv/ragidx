"""Tokenisation and scoring primitives for the keyword index."""

import math
import re
from dataclasses import dataclass
from pathlib import Path

TOKEN_RE = re.compile(r"[a-z0-9_]+")
STOPWORDS = frozenset({"the", "a", "an", "and", "or", "of", "to", "in", "is", "for"})


@dataclass(frozen=True)
class Document:
    path: str
    title: str
    body: str


def tokenize(text):
    """Lowercase and split text into searchable terms."""
    return [tok for tok in TOKEN_RE.findall(text.lower()) if tok not in STOPWORDS]


def term_counts(tokens):
    """Count occurrences of each token."""
    counts = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    return counts


def derive_title(text, fallback):
    """Use the first non-empty line as the document title."""
    for line in text.splitlines():
        stripped = line.strip().lstrip("#").strip()
        if stripped:
            return stripped[:120]
    return fallback


def read_notes(root):
    """Load every Markdown file below root as a Document."""
    base = Path(root)
    if not base.is_dir():
        raise FileNotFoundError(f"notes directory not found: {root}")
    documents = []
    for path in sorted(base.rglob("*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")
        documents.append(
            Document(
                path=str(path.relative_to(base)),
                title=derive_title(text, path.stem),
                body=text,
            )
        )
    return documents


def idf(total_docs, doc_freq):
    """Smoothed inverse document frequency for one term."""
    return math.log((1 + total_docs) / (1 + doc_freq)) + 1.0


def rank(query_terms, candidates, total_docs, doc_freq):
    """Score candidate documents and return them best first."""
    unique = set(query_terms)
    scored = []
    for doc_id, counts in candidates:
        length = sum(counts.values()) or 1
        score = 0.0
        for term in unique:
            tf = counts.get(term, 0)
            if tf:
                score += (tf / length) * idf(total_docs, doc_freq.get(term, 0))
        if score > 0:
            scored.append((doc_id, round(score, 6)))
    scored.sort(key=lambda item: (-item[1], item[0]))
    return scored
