"""Command line entry point for the keyword index."""

import argparse
import sys
from pathlib import Path

from .index import rank, read_notes, tokenize
from .store import (
    add_document,
    candidates,
    connect,
    doc_frequencies,
    document_count,
    fetch_documents,
    reset,
)


def build_index(conn, notes_dir, rebuild):
    """Index every note below notes_dir and return the document count."""
    if rebuild:
        reset(conn)
    documents = read_notes(notes_dir)
    for document in documents:
        add_document(conn, document)
    conn.commit()
    return len(documents)


def run_query(conn, text, top, min_score):
    """Return (document, score) pairs best first."""
    terms = tokenize(text)
    if not terms:
        return []
    total = document_count(conn)
    frequencies = doc_frequencies(conn, terms)
    ranked = rank(terms, candidates(conn, terms), total, frequencies)
    ranked = [item for item in ranked if item[1] > min_score][:top]
    documents = fetch_documents(conn, [doc_id for doc_id, _ in ranked])
    return [(documents[doc_id], score) for doc_id, score in ranked if doc_id in documents]


def build_parser():
    parser = argparse.ArgumentParser(prog="ragidx", description="Keyword index over local notes")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="index a notes directory")
    build.add_argument("notes", type=Path)
    build.add_argument("--db", type=Path, default=Path("idx.db"))
    build.add_argument("--rebuild", action="store_true")

    query = sub.add_parser("query", help="search the index")
    query.add_argument("text")
    query.add_argument("--db", type=Path, default=Path("idx.db"))
    query.add_argument("--top", type=int, default=5)
    query.add_argument("--min-score", type=float, default=0.0)

    stats = sub.add_parser("stats", help="show index counts")
    stats.add_argument("--db", type=Path, default=Path("idx.db"))
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "query" and args.top < 1:
        print("--top must be at least 1", file=sys.stderr)
        return 2
    if args.command == "build" and not args.notes.is_dir():
        print(f"notes directory not found: {args.notes}", file=sys.stderr)
        return 1
    if args.command != "build" and not args.db.exists():
        print(f"index not found: {args.db}", file=sys.stderr)
        return 1

    conn = connect(args.db)
    try:
        if args.command == "build":
            count = build_index(conn, args.notes, args.rebuild)
            print(f"indexed {count} documents into {args.db}")
            return 0
        if args.command == "query":
            hits = run_query(conn, args.text, args.top, args.min_score)
            if not hits:
                print("no matches")
                return 0
            for document, score in hits:
                print(f"{score:.4f}  {document['path']}  {document['title']}")
            return 0
        print(f"documents: {document_count(conn)}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
