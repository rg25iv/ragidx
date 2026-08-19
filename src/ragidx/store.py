"""SQLite persistence for the keyword index."""

import sqlite3

from .index import term_counts, tokenize

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
    path TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS terms (
    term TEXT NOT NULL,
    doc_id INTEGER NOT NULL,
    tf INTEGER NOT NULL,
    PRIMARY KEY (term, doc_id)
);
CREATE INDEX IF NOT EXISTS terms_doc_idx ON terms (doc_id);
"""


def connect(db_path):
    """Open the index file and make sure the schema exists."""
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA)
    return conn


def reset(conn):
    """Drop every row before a rebuild."""
    conn.execute("DELETE FROM terms")
    conn.execute("DELETE FROM documents")
    conn.commit()


def add_document(conn, document):
    """Insert one document and its term frequencies."""
    cursor = conn.execute(
        "INSERT INTO documents (path, title, body) VALUES (?, ?, ?)",
        (document.path, document.title, document.body),
    )
    doc_id = cursor.lastrowid
    counts = term_counts(tokenize(f"{document.title}\n{document.body}"))
    conn.executemany(
        "INSERT INTO terms (term, doc_id, tf) VALUES (?, ?, ?)",
        [(term, doc_id, tf) for term, tf in counts.items()],
    )
    return doc_id


def document_count(conn):
    row = conn.execute("SELECT COUNT(*) FROM documents").fetchone()
    return int(row[0])


def doc_frequencies(conn, terms):
    """Number of documents containing each term."""
    if not terms:
        return {}
    placeholders = ",".join("?" for _ in terms)
    rows = conn.execute(
        "SELECT term, COUNT(DISTINCT doc_id) FROM terms "
        f"WHERE term IN ({placeholders}) GROUP BY term",
        list(terms),
    )
    return {term: count for term, count in rows}


def candidates(conn, terms):
    """Group term frequencies by document for the given terms."""
    if not terms:
        return []
    placeholders = ",".join("?" for _ in terms)
    rows = conn.execute(
        "SELECT doc_id, term, tf FROM terms "
        f"WHERE term IN ({placeholders})",
        list(terms),
    )
    grouped = {}
    for doc_id, term, tf in rows:
        grouped.setdefault(doc_id, {})[term] = tf
    return list(grouped.items())


def fetch_documents(conn, doc_ids):
    """Look up path and title for a list of document ids."""
    if not doc_ids:
        return {}
    placeholders = ",".join("?" for _ in doc_ids)
    rows = conn.execute(
        "SELECT id, path, title FROM documents "
        f"WHERE id IN ({placeholders})",
        list(doc_ids),
    )
    return {row[0]: {"path": row[1], "title": row[2]} for row in rows}
