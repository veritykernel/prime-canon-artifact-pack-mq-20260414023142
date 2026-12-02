#!/usr/bin/env python3
"""Base-owned successor for an exact, independently reviewed preflight repair.

The original trusted guard continues to check every frozen surface and prior
immutable receipt. Only one pinned replacement for promotion_preflight.py is
admitted. This policy and its workflow must themselves match the protected base.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import check_publish_guard_trusted as original


APPROVED_PREFLIGHT_SHA256 = "c7f83625cb8e18f94e755ce668f9011baafa5b378d0b6f24646d31c63ccf0946"
PREFLIGHT_DIFFERENCE = "scripts/promotion_preflight.py: differs from protected base"
POLICY_PATHS = (
    ".github/workflows/publish-guard-policy-v2.yml",
    "scripts/check_publish_guard_policy_v2.py",
)


def check_candidate(base: Path, candidate: Path) -> list[str]:
    issues = original.check_candidate(base, candidate)

    try:
        preflight = original.bounded_regular_bytes(candidate, "scripts/promotion_preflight.py")
    except (OSError, ValueError):
        pass  # The original guard already reports this unsafe candidate.
    else:
        if hashlib.sha256(preflight).hexdigest() == APPROVED_PREFLIGHT_SHA256:
            if PREFLIGHT_DIFFERENCE in issues:
                issues.remove(PREFLIGHT_DIFFERENCE)
        else:
            issues.append("scripts/promotion_preflight.py: not the approved repaired digest")

    for relative in POLICY_PATHS:
        try:
            if original.bounded_regular_bytes(base, relative) != original.bounded_regular_bytes(candidate, relative):
                issues.append(f"{relative}: differs from protected base")
        except (OSError, ValueError) as exc:
            issues.append(f"{relative}: {exc}")

    # The original guard runs the usage check only when it sees no differences.
    # Run it again after admitting the one pinned preflight replacement.
    if not issues:
        issues.extend(original.check(candidate))
    return issues


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_publish_guard_policy_v2.py BASE_CHECKOUT CANDIDATE_CHECKOUT")
    base, candidate = map(lambda arg: Path(arg).resolve(strict=True), sys.argv[1:])
    if base == candidate:
        raise SystemExit("base and candidate must be distinct checkouts")
    issues = check_candidate(base, candidate)
    if issues:
        print("trusted publish policy v2 failed:", file=sys.stderr)
        for issue in issues:
            print(issue, file=sys.stderr)
        raise SystemExit(1)
    print("trusted publish policy v2 passed")


if __name__ == "__main__":
    main()
