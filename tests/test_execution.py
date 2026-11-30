import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

version = load("check_version")
run = load("check_run")

class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "rules").mkdir()
        (self.root / "VERSION").write_text("0.4.0\n")
        (self.root / "SKILL.md").write_text('---\nmetadata:\n  version: "0.4.0"\n---\nالإصدار: v0.4.0\n', encoding="utf-8")
        self.ids = [f"MHR-C{i:03}" for i in range(1, 52)]
        (self.root / "rules/core.yml").write_text("version: 0.4.0\n" + "\n".join("- id: " + i for i in self.ids) + "\n")
    def check_version(self, remote=None, error=None):
        with patch.object(version, "ROOT", self.root), patch.object(version, "urlopen") as fetch, contextlib.redirect_stdout(io.StringIO()) as stdout:
            if error:
                fetch.side_effect = error
            else:
                fetch.return_value.__enter__.return_value.read.return_value = remote.encode()
            code = version.main()
            return code, json.loads(stdout.getvalue())["status"]
    def test_match(self):
        self.assertEqual(self.check_version("0.4.0"), (0, "matched"))
    def test_outdated(self):
        self.assertEqual(self.check_version("0.5.0"), (1, "outdated"))
    def test_ahead(self):
        self.assertEqual(self.check_version("0.3.0"), (1, "ahead"))
    def test_offline(self):
        self.assertEqual(self.check_version(error=OSError("offline")), (1, "unverified"))
    def test_invalid_remote(self):
        self.assertEqual(self.check_version("not a version"), (1, "unverified"))
    def test_mismatched_local(self):
        (self.root / "VERSION").write_text("0.3.0")
        self.assertEqual(self.check_version("0.4.0"), (1, "unverified"))
    def ledger(self):
        return {"version": "0.4.0", "published_version": "0.4.0", "version_verified": True, "mode": "review", "inventory": ["a"], "inaccessible": [], "units": [{"id": "a", "passed": self.ids[:], "not_applicable": [], "findings": [], "blocked": []}], "final_check": True}
    def check(self, data):
        with patch.object(run, "ROOT", self.root):
            return run.check(data)
    def test_complete(self):
        self.assertEqual(self.check(self.ledger()), [])
    def test_missing_rule(self):
        data = self.ledger()
        data["units"][0]["passed"].pop()
        self.assertTrue(self.check(data))
    def test_duplicate_rule(self):
        data = self.ledger()
        data["units"][0]["passed"].append(self.ids[0])
        self.assertTrue(self.check(data))
    def test_missing_unit(self):
        data = self.ledger()
        data["inventory"].append("b")
        self.assertTrue(self.check(data))
    def test_blocked(self):
        data = self.ledger()
        data["units"][0]["blocked"] = [{"rule": data["units"][0]["passed"].pop(), "reason": "missing context"}]
        self.assertTrue(self.check(data))
    def test_inaccessible(self):
        data = self.ledger()
        data["inaccessible"] = ["b"]
        self.assertTrue(self.check(data))
    def test_unverified(self):
        data = self.ledger()
        data["version_verified"] = False
        self.assertTrue(self.check(data))
    def test_final_check_missing(self):
        data = self.ledger()
        data["final_check"] = False
        self.assertTrue(self.check(data))

if __name__ == "__main__":
    unittest.main()
