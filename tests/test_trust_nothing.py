"""Unit tests for scripts/trust_nothing.py + setup planner (stdlib)."""
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_loader(
        name, SourceFileLoader(name, str(path)))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tn = load("trust_nothing", ROOT / "scripts" / "trust_nothing.py")
setup_mod = load("tn_setup", ROOT / "setup")


class CliTests(unittest.TestCase):
    def test_summarise_worst_exit_wins(self):
        self.assertEqual(tn.summarise([{"exit_code": 0}, {"exit_code": 2}]), 2)
        self.assertEqual(tn.summarise([{"exit_code": 2}, {"exit_code": 3}]), 3)
        self.assertEqual(tn.summarise([]), 0)

    def test_skill_inventory_complete(self):
        names = setup_mod.skill_names()
        self.assertEqual(len(names), 10, names)
        self.assertIn("dont-touch-the-tests", names)

    def test_plan_conflict_skips_existing(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            dest = home / ".config/opencode/skills/dont-touch-the-tests"
            dest.mkdir(parents=True)
            plan = setup_mod.plan_installs(["opencode"], True, home, home=home)
            mine = [p for p in plan if p[2] == dest]
            self.assertEqual(mine[0][3], "conflict-skip")

    def test_plan_links_for_fresh_targets(self):
        with tempfile.TemporaryDirectory() as td:
            plan = setup_mod.plan_installs(["opencode"], True, Path(td), home=Path(td))
            actions = {p[3] for p in plan}
            self.assertEqual(actions, {"link"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
