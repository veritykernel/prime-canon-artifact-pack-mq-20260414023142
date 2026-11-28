# Rendered publication

Use `scripts/publish_rendered_subject.sh <subject-slug>` for the configured
stage destination. The target directory must already exist. The guard accepts
only this verified publisher or its no-effect dry run.

The publisher checks the current view, render execution receipt, and drift
receipt against the expected subject and output path. It reads the rendered
source once, verifies the SHA-256 recorded by the execution receipt, and
publishes those same bytes with an atomic replacement inside an open target
directory. It rejects source and destination symlinks and leaves the existing
target untouched if verification fails. A green drift receipt alone cannot
authorize later changed bytes.

The current view binds its complete spec, the exact bytes of each active canon
node, and the four render policy files into `view_hash`. Export prep and the
publisher recompute that hash on every use. `check_render_drift.py` is read-only:
it reports stale inputs without changing an immutable receipt or the view.

An existing subject with a legacy view hash must receive a reviewed successor
render generation before it can publish under this binding. Run
`python3 scripts/build_rendered_projection.py . <subject-slug> v2` in a
review branch. This adds `render-execution-v2.yaml` and `render-drift-v2.yaml`,
and the current view names that pair while preserving the original receipts.
Use a new generation label for each later render. The validator and CI history
check reject updates or removal of previously committed immutable receipts.

## Protected pull request guard

`publish-guard-trusted` runs on `pull_request_target` with read-only repository
access. It checks out the protected base and exact PR head separately, verifies
both commit IDs, and runs only the base-owned checker. The checker rejects any
change to the publisher, guard, path verifier, checker, CODEOWNERS, or guard
workflows, then checks the candidate's scripts for unguarded stage copies. It
also compares every immutable receipt already present on protected base to the
candidate's bytes, independently of candidate-owned CI code.
It never executes candidate code. The pre-existing `publish-guard-check` remains
an additional check; its candidate-owned result alone is not an enforcement
proof. After this workflow is installed on the default branch, require the
`publish-guard-trusted` check in the branch ruleset. Changes to the frozen
enforcement files require a separately reviewed policy successor and a
controlled ruleset transition.

`prove_merge_queue.sh` accepts only a separately provisioned, empty, private
`veritykernel` fixture with its exact marker and explicit retention setting.
It generates a minimal synthetic workflow in a temporary local repository.
It never mirrors this canon pack or creates a public repository. A successful
local fixture test is not proof that a live merge queue is installed or working.

Source enrollment holds a per-subject `.enroll.lock` from corpus read through
exclusive unit creation and the atomic index update, so two local enrollments
cannot silently lose one another's lineage. The lock is local to this checkout;
independent clones still reconcile through normal protected Git review.
