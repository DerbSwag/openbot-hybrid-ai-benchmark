"""Regressions use invented sensitive-looking strings only."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from benchmark.contracts import ContractError, scan_publishable_text
from scripts.audit_tree import EXPECTED_PUBLISHABLE_TOP_LEVEL, audit_tree, check_inventory
from scripts.check_review_gate import ReviewGateError, verify_review_gate
from scripts.isolation_probe import verify_tmp_noexec_from_mounts
from scripts.verify_bootstrap import verified_wheel


class HardeningTest(unittest.TestCase):
    def test_bootstrap_uses_lock_version_and_hash(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            lock = root / "bootstrap.lock"
            for version in ("25.2", "99.1.3"):
                with self.subTest(version=version):
                    content = ("invented wheel " + version).encode()
                    wheel = root / f"pip-{version}-py3-none-any.whl"
                    wheel.write_bytes(content)
                    lock.write_text(f"pip=={version} --hash=sha256:{hashlib.sha256(content).hexdigest()}\n")
                    self.assertEqual(verified_wheel(lock, root), wheel)
            wheel.write_bytes(b"changed")
            with self.assertRaisesRegex(SystemExit, "hash differs"):
                verified_wheel(lock, root)

    def test_bootstrap_rejects_invalid_ambiguous_or_missing_lock(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            lock = root / "bootstrap.lock"
            with self.assertRaisesRegex(SystemExit, "unreadable"):
                verified_wheel(lock, root)
            for line in ("pip>=25.2", "pip==../bad", "pip==25.2 --hash=sha256:abc",
                         "pip==25.2\npip==25.3"):
                with self.subTest(line=line):
                    lock.write_text(line)
                    with self.assertRaisesRegex(SystemExit, "one pinned pip hash"):
                        verified_wheel(lock, root)

    def test_scans_code_docs_and_fixtures_without_file_exemptions(self):
        samples = (
            "person" + "@" + "example.invalid",
            "555" + "-010" + "-1000",
            "C:" + "/" + "Users" + "/" + "invented" + "/notes",
            "/" + "home" + "/" + "invented" + "/notes",
            "10." + "22.33.44",
            "fd00:" + ":55",
            "sk-" + "z" * 24,
            "LS0tLS1CRUdJTi" + "BQUklWQVRFIEtFWS0tLS0t",
            "password=" + "invented-secret",
            "https:" + "//" + "synthetic:secret" + "@" + "example.invalid",
            "https:" + "//" + "example.invalid?token=" + "invented-secret",
        )
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            for name in ("README.md", "main.py", "notes.txt", ".github/check.yml", "fixtures/case.json"):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                for sample in samples:
                    with self.subTest(name=name, sample_kind=samples.index(sample)):
                        if name.endswith(".json"):
                            import json
                            target.write_text(json.dumps({"note": sample}))
                        else:
                            target.write_text(sample)
                        with self.assertRaises(ContractError) as failure:
                            audit_tree(root)
                        self.assertNotIn(sample, str(failure.exception))
                target.unlink()

    def test_inventory_rejects_unclassified_top_level_path(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            (root / "README.md").write_text("# Benign\n")
            (root / "untracked_extra").mkdir()
            with self.assertRaisesRegex(ContractError, "unclassified path"):
                audit_tree(root, enforce_inventory=True)

    def test_workflow_mount_list_matches_inventory(self):
        repo_root = Path(__file__).resolve().parents[1]
        workflow = (repo_root / ".github" / "workflows" / "offline-validation.yml").read_text()
        for entry in EXPECTED_PUBLISHABLE_TOP_LEVEL:
            self.assertIn(entry, workflow)
        check_inventory(repo_root, EXPECTED_PUBLISHABLE_TOP_LEVEL | {".git"})
        for subdir in ("docs", "fixtures", "schemas"):
            audit_tree(repo_root / subdir)

    def test_agent_tmp_noexec_verification(self):
        verify_tmp_noexec_from_mounts("tmpfs /tmp tmpfs rw,nosuid,nodev,noexec 0 0\n")
        with self.assertRaisesRegex(SystemExit, "noexec"):
            verify_tmp_noexec_from_mounts("tmpfs /tmp tmpfs rw,nosuid,nodev,exec 0 0\n")

    def test_exact_head_review_gate(self):
        sha_a = "a" * 40
        sha_b = "b" * 40
        valid_review = {
            "reviewer": "sec-reviewer",
            "scope": "security, ci",
            "disposition": "approved",
            "timestamp": "2026-12-22T06:00:00Z",
            "head_sha": sha_a,
        }
        self.assertEqual(
            verify_review_gate(sha_a, [".github/workflows/offline-validation.yml"], valid_review),
            "REVIEW_APPROVED",
        )
        with self.assertRaisesRegex(ReviewGateError, "missing"):
            verify_review_gate(sha_a, ["README.md"], None)
        with self.assertRaisesRegex(ReviewGateError, "stale"):
            verify_review_gate(sha_b, ["README.md"], valid_review)
        non_sec_review = {**valid_review, "scope": "docs"}
        with self.assertRaisesRegex(ReviewGateError, "security review scope"):
            verify_review_gate(sha_a, ["benchmark/contracts.py"], non_sec_review)
        exception = {
            "approver": "maintainer",
            "reason": "emergency hotfix",
            "head_sha": sha_b,
            "timestamp": "2026-12-22T06:05:00Z",
        }
        self.assertEqual(
            verify_review_gate(sha_b, ["benchmark/contracts.py"], None, exception),
            "EXCEPTION_APPROVED",
        )

    def test_documentation_reference_does_not_exempt_nearby_pii(self):
        safe = "Public " + "https:" + "//pypi.org/simple " + "192.0." + "2.1"
        scan_publishable_text(safe)
        for extra in ("person" + "@" + "example.invalid", "10." + "22.33.44"):
            with self.assertRaises(ContractError):
                scan_publishable_text(safe + " " + extra)

    def test_scanner_source_can_scan_itself(self):
        import benchmark.contracts as contracts
        scan_publishable_text(Path(contracts.__file__).read_text())

    def test_scanner_diagnostics_hide_input(self):
        sample = "person" + "@" + "example.invalid"
        with self.assertRaises(ContractError) as failure:
            scan_publishable_text(sample)
        self.assertNotIn(sample, str(failure.exception))


if __name__ == "__main__":
    unittest.main()
