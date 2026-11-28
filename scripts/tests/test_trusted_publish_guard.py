from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from check_publish_guard_trusted import FROZEN_PATHS, check_candidate


class TrustedPublishGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name) / "base"
        self.candidate = Path(self.temp.name) / "candidate"
        for target in (self.base, self.candidate):
            for relative in FROZEN_PATHS:
                destination = target / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, destination)

    def test_unmodified_guard_surfaces_pass(self):
        self.assertEqual(check_candidate(self.base, self.candidate), [])

    def test_pr_owned_checker_change_cannot_self_approve(self):
        path = self.candidate / "scripts" / "check_publish_guard_usage.py"
        path.write_text("print('pass')\n")
        self.assertIn("differs from protected base", "\n".join(check_candidate(self.base, self.candidate)))

    def test_comment_mention_does_not_excuse_direct_copy(self):
        path = self.candidate / "scripts" / "extra.sh"
        path.write_text("# publish_guard.sh\ncp views/rendered/subject.md /tmp/out\n")
        self.assertIn("unguarded publication", "\n".join(check_candidate(self.base, self.candidate)))

    def test_symlinked_script_is_rejected(self):
        (self.candidate / "scripts" / "extra.sh").symlink_to("/dev/zero")
        self.assertIn("not a bounded regular file", "\n".join(check_candidate(self.base, self.candidate)))


if __name__ == "__main__":
    unittest.main()
