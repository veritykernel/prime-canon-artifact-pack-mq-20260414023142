#!/usr/bin/env python3
"""Check a PR checkout with code from the protected base checkout only.

Enforcement surfaces are byte-identical to base. A deliberate change to these
surfaces needs a separately reviewed policy successor and ruleset transition.
"""
from __future__ import annotations

import stat
import sys
from pathlib import Path

from check_publish_guard_usage import check

FROZEN_PATHS = (
    ".github/CODEOWNERS",
    ".github/workflows/publish-guard-check.yml",
    ".github/workflows/publish-guard-trusted.yml",
    ".github/workflows/validate-prime-canon.yml",
    "scripts/check_immutable_history.py",
    "scripts/check_publish_guard_trusted.py",
    "scripts/check_publish_guard_usage.py",
    "scripts/check_export_prep.py",
    "scripts/check_render_drift.py",
    "scripts/promotion_preflight.py",
    "scripts/render_binding.py",
    "scripts/render_receipts.py",
    "scripts/secure_projection_path.py",
    "scripts/publish_guard.sh",
    "scripts/publish_guard_commit.sh",
    "scripts/publish_rendered_subject.sh",
    "scripts/publish_rendered_subject_commit.sh",
    "scripts/publish_verified_subject.py",
)
MAX_FROZEN_BYTES = 1024 * 1024


def bounded_regular_bytes(root: Path, relative: str) -> bytes:
    current = root
    parts = Path(relative).parts
    for part in parts[:-1]:
        current = current / part
        info = current.lstat()
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"unsafe parent for {relative}")
    path = current / parts[-1]
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FROZEN_BYTES:
        raise ValueError(f"unsafe enforcement file {relative}")
    return path.read_bytes()


def check_candidate(base: Path, candidate: Path) -> list[str]:
    issues = []
    for relative in FROZEN_PATHS:
        try:
            if bounded_regular_bytes(base, relative) != bounded_regular_bytes(candidate, relative):
                issues.append(f"{relative}: differs from protected base")
        except (OSError, ValueError) as exc:
            issues.append(f"{relative}: {exc}")
    base_receipts = base / "receipts" / "immutable"
    candidate_receipts = candidate / "receipts" / "immutable"
    if not base_receipts.is_dir() or base_receipts.is_symlink():
        issues.append("protected base has no safe immutable receipt directory")
    elif not candidate_receipts.is_dir() or candidate_receipts.is_symlink():
        issues.append("candidate has no safe immutable receipt directory")
    else:
        for path in sorted(base_receipts.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            relative = path.relative_to(base).as_posix()
            try:
                if bounded_regular_bytes(base, relative) != bounded_regular_bytes(candidate, relative):
                    issues.append(f"{relative}: prior immutable receipt changed")
            except (OSError, ValueError) as exc:
                issues.append(f"{relative}: prior immutable receipt unsafe or missing: {exc}")
        for path in sorted(candidate_receipts.rglob("*")):
            if path.is_dir() and not path.is_symlink():
                continue
            relative = path.relative_to(candidate).as_posix()
            try:
                bounded_regular_bytes(candidate, relative)
            except (OSError, ValueError) as exc:
                issues.append(f"{relative}: candidate immutable receipt unsafe: {exc}")
    if not issues:
        issues.extend(check(candidate))
    return issues


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: check_publish_guard_trusted.py BASE_CHECKOUT CANDIDATE_CHECKOUT")
    base, candidate = map(lambda arg: Path(arg).resolve(strict=True), sys.argv[1:])
    if base == candidate:
        raise SystemExit("base and candidate must be distinct checkouts")
    issues = check_candidate(base, candidate)
    if issues:
        print("trusted publish guard failed:", file=sys.stderr)
        for issue in issues:
            print(issue, file=sys.stderr)
        raise SystemExit(1)
    print("trusted publish guard passed")


if __name__ == "__main__":
    main()
