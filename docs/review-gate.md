# Exact-HEAD Review Gate (SEC-002)

Security-sensitive changes require an explicit review tied to the **exact PR HEAD SHA** before merging into `main`.

## Security-Sensitive Scope

Changes touching any of the following paths require security review:
- `.github/workflows/`
- `scripts/isolation_probe.py`
- `scripts/audit_tree.py`
- `scripts/verify_bootstrap.py`
- `scripts/check_review_gate.py`
- `benchmark/contracts.py`
- `bootstrap.lock`, `requirements.lock`

## Required Review Evidence

Every qualifying review record must include:
- `reviewer`: non-empty reviewer identifier (independent of the PR author for security-sensitive changes when available)
- `scope`: reviewed scope (must include `"security"` for security-sensitive changes)
- `disposition`: `"approved"`
- `timestamp`: ISO-8601 UTC timestamp
- `head_sha`: exact 40-character commit SHA matching the PR HEAD at merge time

If any commit is pushed after review, the previous review becomes stale (`review.head_sha != pr_head_sha`) and the gate (`scripts/check_review_gate.py`) blocks the merge until a fresh exact-HEAD review is recorded.

## Exception Process

If an urgent merge must bypass the normal gate, record an explicit exception containing:
- `approver`: maintainer authorizing the exception
- `reason`: concise justification
- `head_sha`: exact 40-character PR HEAD SHA covered by the exception
- `timestamp`: ISO-8601 UTC timestamp
