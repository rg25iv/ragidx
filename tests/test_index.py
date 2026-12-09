"""Tests for tokenisation, storage, and the command line."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ragidx import cli
from ragidx.index import derive_title, rank, read_notes, term_counts, tokenize
from ragidx.store import add_document, candidates, connect, doc_frequencies, document_count


class TokenizeTest(unittest.TestCase):
    def test_lowercases_and_splits(self):
        self.assertEqual(tokenize("Host Bastion-01"), ["host", "bastion", "01"])

    def test_drops_stopwords(self):
        self.assertEqual(tokenize("the proxy for the host"), ["proxy", "host"])

    def test_term_counts(self):
        self.assertEqual(term_counts(["a", "a", "b"]), {"a": 2, "b": 1})


class TitleTest(unittest.TestCase):
    def test_uses_first_line(self):
        self.assertEqual(derive_title("\n# ProxyJump notes\nmore", "fallback"), "ProxyJump notes")

    def test_falls_back_when_empty(self):
        self.assertEqual(derive_title("\n\n", "hosts"), "hosts")


class RankTest(unittest.TestCase):
    def test_rare_terms_outrank_common_ones(self):
        pool = [(1, {"host": 3, "proxyjump": 1}), (2, {"host": 3})]
        ranked = rank(["host", "proxyjump"], pool, 2, {"host": 2, "proxyjump": 1})
        self.assertEqual([doc_id for doc_id, _ in ranked], [1, 2])


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.conn = connect(self.root / "idx.db")
        self.addCleanup(self.conn.close)

    def test_round_trip(self):
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "hosts.md").write_text("# Bastion\nProxyJump bastion\n", encoding="utf-8")
        for document in read_notes(notes):
            add_document(self.conn, document)
        self.conn.commit()
        self.assertEqual(document_count(self.conn), 1)
        self.assertEqual(doc_frequencies(self.conn, ["proxyjump"]), {"proxyjump": 1})
        self.assertEqual(len(candidates(self.conn, ["proxyjump"])), 1)

    def test_cli_build_and_query(self):
        notes = self.root / "notes"
        notes.mkdir()
        (notes / "proxy.md").write_text("# ProxyJump\nUse a bastion jump host\n", encoding="utf-8")
        db = self.root / "cli.db"
        self.assertEqual(cli.main(["build", str(notes), "--db", str(db)]), 0)
        self.assertEqual(cli.main(["query", "bastion", "--db", str(db)]), 0)
        self.assertEqual(cli.main(["query", "bastion", "--db", str(db), "--top", "0"]), 2)

    def test_empty_notes_directory(self):
        notes = self.root / "empty"
        notes.mkdir()
        db = self.root / "empty.db"
        self.assertEqual(cli.main(["build", str(notes), "--db", str(db)]), 0)
        self.assertEqual(cli.main(["query", "bastion", "--db", str(db)]), 0)

    def test_missing_notes_directory(self):
        db = self.root / "missing.db"
        self.assertEqual(cli.main(["build", str(self.root / "nope"), "--db", str(db)]), 1)


if __name__ == "__main__":
    unittest.main()
