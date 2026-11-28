"""Proof helper must reject unsafe destinations before a remote write."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "prove_merge_queue.sh"


class SafeMergeQueueProofTests(unittest.TestCase):
    def test_requires_explicit_private_fixture_retention(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp) / "gh"
            marker = Path(temp) / "gh-called"
            fake.write_text(f"#!/bin/sh\nprintf called > {marker}\n")
            fake.chmod(0o755)
            env = os.environ.copy()
            env.update(PATH=f"{temp}:{env['PATH']}", MQ_REPO="", RETAIN_MQ_REPO="")
            result = subprocess.run([str(SCRIPT)], cwd=ROOT, env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 4)
            self.assertFalse(marker.exists())

    def test_public_fixture_is_rejected_before_any_push(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp) / "gh"
            log = Path(temp) / "gh.log"
            fake.write_text(
                "#!/bin/sh\n"
                f"printf '%s\\n' \"$*\" >> {log}\n"
                "printf '%s' '{\"nameWithOwner\":\"veritykernel/proof-fixture\",\"isPrivate\":false,"
                "\"isEmpty\":true,\"description\":\"prime-canon-merge-queue-fixture-v1\"}'\n"
            )
            fake.chmod(0o755)
            env = os.environ.copy()
            env.update(PATH=f"{temp}:{env['PATH']}", MQ_REPO="veritykernel/proof-fixture",
                       RETAIN_MQ_REPO="1")
            result = subprocess.run([str(SCRIPT)], cwd=ROOT, env=env,
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("empty private fixture", result.stderr)
            self.assertEqual(log.read_text().splitlines(),
                             ["repo view veritykernel/proof-fixture --json nameWithOwner,isPrivate,isEmpty,description"])

    def test_source_branch_is_never_pushed_or_mirrored(self):
        text = SCRIPT.read_text()
        self.assertNotIn("private=false", text)
        self.assertNotIn("SOURCE_BRANCH", text)
        self.assertNotIn("orgs/$ORG_SLUG/repos", text)
        self.assertIn('git -C "$WORK_DIR" push', text)
        self.assertIn('"$SOURCE_REPO/scripts/select_proof_run.py"', text)


if __name__ == "__main__":
    unittest.main()
