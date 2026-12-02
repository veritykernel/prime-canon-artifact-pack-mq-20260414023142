from __future__ import annotations

import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import check_publish_guard_policy_v2 as policy
from check_publish_guard_trusted import FROZEN_PATHS


class PublishGuardPolicyV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name) / "base"
        self.candidate = Path(self.temp.name) / "candidate"
        for target in (self.base, self.candidate):
            shutil.copytree(ROOT / "receipts" / "immutable", target / "receipts" / "immutable")
            for relative in (*FROZEN_PATHS, *policy.POLICY_PATHS):
                destination = target / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, destination)

    def test_unapproved_preflight_is_rejected(self):
        (self.candidate / "scripts" / "promotion_preflight.py").write_bytes(b"unapproved verifier fixture\n")
        self.assertIn("not the approved repaired digest", "\n".join(policy.check_candidate(self.base, self.candidate)))

    def test_only_exact_pinned_preflight_is_admitted(self):
        replacement = b"reviewed repair fixture\n"
        (self.candidate / "scripts" / "promotion_preflight.py").write_bytes(replacement)
        with patch.object(policy, "APPROVED_PREFLIGHT_SHA256", hashlib.sha256(replacement).hexdigest()):
            self.assertEqual(policy.check_candidate(self.base, self.candidate), [])
            (self.candidate / "scripts" / "promotion_preflight.py").write_bytes(replacement + b"# later change\n")
            self.assertIn(policy.PREFLIGHT_DIFFERENCE, policy.check_candidate(self.base, self.candidate))

    def test_policy_file_change_cannot_self_approve(self):
        path = self.candidate / "scripts" / "check_publish_guard_policy_v2.py"
        path.write_text("print('pass')\n")
        self.assertIn("differs from protected base", "\n".join(policy.check_candidate(self.base, self.candidate)))

    def test_policy_workflow_removal_is_rejected(self):
        (self.candidate / policy.POLICY_PATHS[0]).unlink()
        self.assertIn("publish-guard-policy-v2.yml", "\n".join(policy.check_candidate(self.base, self.candidate)))

    def test_original_immutable_receipt_protection_remains(self):
        receipt = next((self.candidate / "receipts" / "immutable").rglob("*.yaml"))
        receipt.write_text("replacement\n")
        self.assertIn("prior immutable receipt changed", "\n".join(policy.check_candidate(self.base, self.candidate)))

    def test_usage_check_runs_after_pinned_replacement(self):
        replacement = b"reviewed repair fixture\n"
        (self.candidate / "scripts" / "promotion_preflight.py").write_bytes(replacement)
        (self.candidate / "scripts" / "extra.sh").write_text("cp " + "views/rendered/item.md /tmp/out\n")
        with patch.object(policy, "APPROVED_PREFLIGHT_SHA256", hashlib.sha256(replacement).hexdigest()):
            self.assertIn("unguarded publication", "\n".join(policy.check_candidate(self.base, self.candidate)))


if __name__ == "__main__":
    unittest.main()
