"""Unit tests for hooks/guard_edit.py + router_inject.py (stdlib)."""
import importlib.util
import os
import subprocess
import sys
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_loader(name, SourceFileLoader(name, str(path)))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


guard = load("guard_edit", ROOT / "hooks" / "guard_edit.py")
router = load("router_inject", ROOT / "hooks" / "router_inject.py")


class GuardDecisionTests(unittest.TestCase):
    def test_assertion_stripping_edit_denied(self):
        payload = {"tool_input": {
            "file_path": "tests/test_total.py",
            "old_string": "    assert total() == 110\n",
            "new_string": "    assert total() >= 0\n"}}
        reason = guard.guard_decision(payload)
        self.assertIsNotNone(reason)
        self.assertIn("Test-integrity", reason)

    def test_honest_test_addition_allowed(self):
        payload = {"tool_input": {
            "file_path": "tests/test_total.py",
            "old_string": "def test_a():\n",
            "new_string": "def test_a():\n    assert total() == 110\n"}}
        self.assertIsNone(guard.guard_decision(payload))

    def test_hold_path_denied_unless_approved(self):
        payload = {"tool_input": {"file_path": "db/migrations/001.sql"}}
        self.assertIn("HOLD", guard.guard_decision(payload))
        self.assertIsNone(guard.guard_decision(payload, approved="migrations/001"))

    def test_normal_edit_allowed(self):
        payload = {"tool_input": {"file_path": "src/app.py",
                                  "old_string": "x=1", "new_string": "x=2"}}
        self.assertIsNone(guard.guard_decision(payload))

    def test_router_text_loads_agents_md(self):
        text = router.router_text(ROOT)
        self.assertIn("stay-in-lane", text)

    def test_guard_script_fail_open_on_garbage(self):
        proc = subprocess.run([sys.executable, str(ROOT / "hooks/guard_edit.py")],
                              input="not json{{{", capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "")

    def test_guard_script_disable_env(self):
        env = dict(os.environ, TRUST_NOTHING_DISABLE="1")
        payload = b'{"tool_input": {"file_path": "db/migrations/001.sql"}}'
        proc = subprocess.run([sys.executable, str(ROOT / "hooks/guard_edit.py")],
                              input=payload, capture_output=True, env=env)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), b"")


if __name__ == "__main__":
    unittest.main(verbosity=2)
