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
2. Bring the Daybreak verifier repair branch onto that protected base so the
   candidate retains both v2 policy files. Reverify the repaired preflight
   digest and obtain independent review on the **new exact head**. Keep the old
   trusted guard required, even though it rejects the repaired verifier.
3. Verify a genuine successful base-owned v2 workflow run for that exact repair
   head. Read its run ID, `pull_request_target` event, workflow path, protected
   base commit, GitHub Actions app, successful job, and job log lines
   `verified_base` and `verified_head`. A context name and app ID alone do not
   prove which workflow produced the check. The workflow checks both checked-out
   commits before printing those lines. A stale or unrelated run is insufficient.
4. Add the GitHub Actions app-bound `publish-guard-policy-v2` context to the
   active required-status-check ruleset **without removing any existing check**.
   Read back the exact ruleset and the same genuine v2 run on the unchanged PR
   head. If this write is uncertain, reconcile from GitHub before another write.
5. Immediately before removing `publish-guard-trusted` from the required list,
   recheck the exact repair head, independent review, v2 run provenance and
   success, and current ruleset. Keep v2, the usage check, validator, code-owner
   review, and all other ruleset controls required. Read back the new ruleset.
6. Immediately before merging the repaired PR, recheck that same genuine v2
   run and exact head against the current protected base and ruleset. Merge
   through normal protection, then confirm the main tree and postmerge checks.
   Once a new-base candidate proves the original trusted workflow passes,
   restore its required context while retaining v2. A later independently
   reviewed policy successor may retire either guard.

Each ruleset write needs a before snapshot, exact desired payload, durable
START/outcome/readback, and a rollback payload. An uncertain write must be
reconciled from GitHub before any retry. No step authorizes publication,
promotion, signer installation, a paid Daybreak scan, or finding closure.
