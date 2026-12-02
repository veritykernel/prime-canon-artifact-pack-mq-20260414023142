# Trusted publication policy successor v2

The protected `publish-guard-trusted` check correctly rejects changes to
`scripts/promotion_preflight.py`. The replacement verifier proposed in the
Daybreak repair has SHA-256
`c7f83625cb8e18f94e755ce668f9011baafa5b378d0b6f24646d31c63ccf0946`.
The base-owned v2 checker runs every original frozen-file and immutable-receipt
check. It requires that exact replacement byte sequence on every candidate,
reruns the original usage check after admission, and preserves its own checker
and workflow bytes. Unrelated PRs carrying the old verifier stay blocked after
the v2 context becomes required, until the repair reaches protected `main`.
It never executes code from the candidate checkout.

The controlled transition is ordered:

1. Independently review and merge this additive successor under the existing
   required trusted guard. Confirm the merged tree matches the reviewed head.
2. Add the GitHub Actions app-bound `publish-guard-policy-v2` context to the
   active required-status-check ruleset **without removing any existing check**.
   Trigger and verify the successor on an exact harmless candidate head and
   read back the required ruleset. If it fails, restore the prior ruleset.
3. Bring the Daybreak verifier repair branch onto that protected base so the
   candidate retains both v2 policy files. Reverify the repaired preflight
   digest, independent review, and all required checks on that exact head.
4. Only after the v2 check succeeds on the repair head, remove the obsolete
   `publish-guard-trusted` required context. Keep v2, the usage check,
   validator, independent code-owner review, and all other ruleset controls
   required. Confirm the ruleset and exact-head checks before merge.
5. Merge the repaired PR through normal protection. Confirm the main tree and
   postmerge checks. Restore `publish-guard-trusted` as a required context
   after its base-owned checker passes on new candidate heads. Retain v2 until
   a separately reviewed successor retires it.

Each ruleset write needs a before snapshot, exact desired payload, durable
START/outcome/readback, and a rollback payload. An uncertain write must be
reconciled from GitHub before any retry. No step authorizes publication,
promotion, signer installation, a paid Daybreak scan, or finding closure.
