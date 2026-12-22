"""Enforce exact-HEAD review evidence before merging security-sensitive changes."""

import re


SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
SECURITY_PREFIXES = (
    ".github/workflows/",
    "scripts/isolation_probe.py",
    "scripts/audit_tree.py",
    "scripts/verify_bootstrap.py",
    "scripts/check_review_gate.py",
    "benchmark/contracts.py",
    "bootstrap.lock",
    "requirements.lock",
)


class ReviewGateError(ValueError):
    """Raised when exact-HEAD review evidence is missing, stale, or invalid."""


def touches_security_scope(changed_paths):
    return any(
        path == prefix or path.startswith(prefix)
        for path in changed_paths
        for prefix in SECURITY_PREFIXES
    )


def verify_review_gate(pr_head_sha, changed_paths, review_record=None, exception_record=None):
    if not isinstance(pr_head_sha, str) or not SHA_RE.fullmatch(pr_head_sha):
        raise ReviewGateError("pr_head_sha must be a 40-character lowercase hex SHA")

    if exception_record is not None:
        required = ("approver", "reason", "head_sha", "timestamp")
        for key in required:
            if not isinstance(exception_record.get(key), str) or not exception_record[key].strip():
                raise ReviewGateError(f"exception record missing required field: {key}")
        if exception_record["head_sha"] != pr_head_sha:
            raise ReviewGateError("exception head_sha does not match current PR HEAD")
        return "EXCEPTION_APPROVED"

    if review_record is None:
        raise ReviewGateError("missing exact-HEAD review record")

    for key in ("reviewer", "scope", "disposition", "timestamp", "head_sha"):
        if not isinstance(review_record.get(key), str) or not review_record[key].strip():
            raise ReviewGateError(f"review record missing required field: {key}")

    if review_record["head_sha"] != pr_head_sha:
        raise ReviewGateError("stale review: head_sha does not match current PR HEAD")

    if review_record["disposition"].lower() != "approved":
        raise ReviewGateError("review disposition is not approved")

    if touches_security_scope(changed_paths) and "security" not in review_record["scope"].lower():
        raise ReviewGateError("security-sensitive change requires security review scope")

    return "REVIEW_APPROVED"
