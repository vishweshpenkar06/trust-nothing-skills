"""Unit tests for scripts/validate_skills.py (stdlib unittest)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from validate_skills import pack_checks, parse_frontmatter, validate_skill  # noqa: E402,F401  # type: ignore[import-not-found]


def make_skill(root: Path, name="demo-skill", desc="Use when testing.",
               body="Scripts live in scripts/x.py.", folder=None):
    folder = folder or name
    d = root / ".agents" / "skills" / folder
    (d / "scripts").mkdir(parents=True)
    (d / "scripts" / "x.py").write_text("# x\n")
    (d / "scripts" / "demo.py").write_text("# demo\n")
    (d / "tests").mkdir()
    (d / "tests" / "test_x.py").write_text("# test\n")
    (d / "evals").mkdir()
    (d / "evals" / "README.md").write_text("# evals\n")
    (d / "references").mkdir()
    (d / "references" / "guide.md").write_text("# guide\n")
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: >-\n  {desc}\nlicense: MIT\n---\n\n# Demo\n\n{body}\n"
    )
    return d / "SKILL.md"


class ValidatorTests(unittest.TestCase):
    def test_valid_skill_passes(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td))
            self.assertEqual(validate_skill(md, Path(td)), [])

    def test_name_folder_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td), name="other-name", folder="demo-skill")
            errs = validate_skill(md, Path(td))
            self.assertTrue(any("!=" in e for e in errs))

    def test_bad_name_fails(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td), name="Bad_Name", folder="Bad_Name")
            errs = validate_skill(md, Path(td))
            self.assertTrue(any("fails" in e for e in errs))

    def test_missing_ref_fails(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td), body="See references/nope.md please.")
            errs = validate_skill(md, Path(td))
            self.assertTrue(any("references/nope.md" in e for e in errs))

    def test_long_description_fails(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td), desc="x" * 1100)
            errs = validate_skill(md, Path(td))
            self.assertTrue(any("description length" in e for e in errs))

    def test_frontmatter_block_scalar(self):
        fm = parse_frontmatter("---\nname: demo\ndescription: >-\n  Line one\n  line two\n---\nbody")
        self.assertEqual(fm["name"], "demo")
        self.assertEqual(fm["description"], "Line one line two")


    def test_prose_slashes_are_not_refs(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td),
                            body="Excluding bots/tests/nulls from denominators.")
            self.assertEqual(validate_skill(md, Path(td)), [])


    def test_broken_python_fails_validation(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td))
            (md.parent / "scripts" / "broken.py").write_text("def broken(:\n")
            errs = validate_skill(md, Path(td))
            self.assertTrue(any("syntax error" in e for e in errs), errs)


    def test_incomplete_skill_fails_completeness(self):
        with tempfile.TemporaryDirectory() as td:
            md = make_skill(Path(td))
            (md.parent / "scripts" / "demo.py").unlink()
            errs = validate_skill(md, Path(td))
            self.assertTrue(any("demo.py" in e for e in errs), errs)


    def test_pack_checks_catch_broken_json_and_dead_link(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".claude-plugin").mkdir()
            (root / ".claude-plugin" / "plugin.json").write_text("{not json")
            (root / "README.md").write_text("[x](missing-file.md)")
            errs = pack_checks(root)
            self.assertTrue(any("invalid JSON" in e for e in errs), errs)
            self.assertTrue(any("missing-file.md" in e for e in errs), errs)

    def test_pack_checks_clean_minimal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "README.md").write_text("[ok](CHANGELOG.md)")
            (root / "CHANGELOG.md").write_text("# x\n")
            self.assertEqual(pack_checks(root), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
