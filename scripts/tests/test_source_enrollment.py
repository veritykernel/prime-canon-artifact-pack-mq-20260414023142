"""Source-unit identities cannot be replaced by normalized TSV collisions."""

from __future__ import annotations

import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import time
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

    def test_symlinked_corpus_ancestor_cannot_redirect_index(self):
        outside = self.root / "outside-corpora"
        (self.repo / "canon" / "corpora").rename(outside)
        (self.repo / "canon" / "corpora").symlink_to(outside, target_is_directory=True)
        fields = self.row.split("\t")
        fields[0] = "0006"
        result = self.enroll(["\t".join(fields)])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((outside / SUBJECT / "index.yaml").read_bytes(), self.original_corpus)
        self.assertFalse((self.repo / "canon" / "source_units" / SUBJECT / "unit-0006.yaml").exists())

    def test_concurrent_distinct_enrollments_preserve_both_lineages(self):
        lock_path = self.corpus.parent / ".enroll.lock"
        lock_fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
        os.fchmod(lock_fd, 0o600)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        processes = []
        try:
            for sequence in ("0006", "0007"):
                fields = self.row.split("\t")
                fields[0] = sequence
                fields[1] = f"chat://fixture#{sequence}"
                fields[2] = sequence
                tsv = self.root / f"source-{sequence}.tsv"
                tsv.write_text("\n".join([self.header, "\t".join(fields)]) + "\n")
                processes.append(subprocess.Popen(
                    [sys.executable, str(SOURCE / "scripts" / "enroll_source_units.py"),
                     str(self.repo), SUBJECT, str(tsv)],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                ))
            time.sleep(0.2)
            self.assertTrue(all(process.poll() is None for process in processes))
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)
        for process in processes:
            _, error = process.communicate(timeout=10)
            self.assertEqual(process.returncode, 0, error)
        corpus = yaml.safe_load(self.corpus.read_text())
        ids = corpus["attributes"]["lineage"]["source_unit_refs"]
        self.assertIn(f"pc.source_unit.{SUBJECT}.0006", ids)
        self.assertIn(f"pc.source_unit.{SUBJECT}.0007", ids)


if __name__ == "__main__":
    unittest.main()
