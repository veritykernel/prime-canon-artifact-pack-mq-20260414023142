"""Source-unit identities cannot be replaced by normalized TSV collisions."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


SOURCE = Path(__file__).resolve().parents[2]
SUBJECT = "subject-0001"


class SourceEnrollmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.repo = self.root / "repo"
        shutil.copytree(SOURCE / "canon", self.repo / "canon")
        self.tsv = self.root / "source-units.tsv"
        source_lines = (SOURCE / "work_orders" / SUBJECT / "source-units.tsv").read_text().splitlines()
        self.header = source_lines[0]
        self.row = source_lines[1]
        self.unit = self.repo / "canon" / "source_units" / SUBJECT / "unit-0001.yaml"
        self.corpus = self.repo / "canon" / "corpora" / SUBJECT / "index.yaml"
        self.original_unit = self.unit.read_bytes()
        self.original_corpus = self.corpus.read_bytes()

    def enroll(self, rows):
        self.tsv.write_text("\n".join([self.header, *rows]) + "\n")
        return subprocess.run(
            [sys.executable, str(SOURCE / "scripts" / "enroll_source_units.py"),
             str(self.repo), SUBJECT, str(self.tsv)],
            capture_output=True, text=True,
        )

    def test_duplicate_normalized_sequence_rejected_before_writes(self):
        fields = self.row.split("\t")
        first = "\t".join(fields)
        fields[0] = "1"
        second = "\t".join(fields)
        result = self.enroll([first, second])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate normalized source sequence", result.stderr)
        self.assertEqual(self.unit.read_bytes(), self.original_unit)
        self.assertEqual(self.corpus.read_bytes(), self.original_corpus)

    def test_existing_identity_rejected_without_replacing_provenance(self):
        result = self.enroll([self.row])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(self.unit.read_bytes(), self.original_unit)
        self.assertEqual(self.corpus.read_bytes(), self.original_corpus)

    def test_new_sequence_preserves_prior_units_and_updates_index(self):
        fields = self.row.split("\t")
        fields[0] = "0006"
        fields[1] = "chat://fixture#new-unit"
        fields[2] = "new-unit"
        result = self.enroll(["\t".join(fields)])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.unit.read_bytes(), self.original_unit)
        created = self.repo / "canon" / "source_units" / SUBJECT / "unit-0006.yaml"
        self.assertEqual(yaml.safe_load(created.read_text())["metadata"]["object_id"],
                         f"pc.source_unit.{SUBJECT}.0006")
        corpus = yaml.safe_load(self.corpus.read_text())
        ids = corpus["attributes"]["lineage"]["source_unit_refs"]
        self.assertIn(f"pc.source_unit.{SUBJECT}.0001", ids)
        self.assertIn(f"pc.source_unit.{SUBJECT}.0006", ids)


if __name__ == "__main__":
    unittest.main()
