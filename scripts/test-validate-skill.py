#!/usr/bin/env python3
"""Unit tests for skills/skill-distiller/scripts/validate_skill.py."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VALIDATOR_PATH = REPO_ROOT / "skills" / "skill-distiller" / "scripts" / "validate_skill.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_skill", VALIDATOR_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ValidateSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = load_validator()

    def test_shipped_skill_distiller_passes(self) -> None:
        errors, warnings = self.mod.validate_skill(REPO_ROOT / "skills" / "skill-distiller")
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_rejects_missing_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "no-frontmatter"
            skill.mkdir()
            (skill / "SKILL.md").write_text("# Just a heading\n", encoding="utf-8")
            errors, _ = self.mod.validate_skill(skill)
            self.assertTrue(any("YAML frontmatter" in e for e in errors), errors)

    def test_rejects_bad_name_xml_and_broken_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "Bad_Name"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: Bad_Name\n"
                'description: "Use when <xml> appears"\n'
                "---\n\n"
                "See [missing](./references/missing.md)\n",
                encoding="utf-8",
            )
            errors, _ = self.mod.validate_skill(skill)
            self.assertTrue(any("lowercase alphanumeric" in e for e in errors), errors)
            self.assertTrue(any("XML/HTML tags" in e for e in errors), errors)
            self.assertTrue(any("broken relative link" in e for e in errors), errors)

    def test_rejects_folder_name_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "folder-a"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: folder-b\ndescription: Use when testing mismatch.\n---\nBody\n",
                encoding="utf-8",
            )
            errors, _ = self.mod.validate_skill(skill)
            self.assertTrue(any("does not match directory name" in e for e in errors), errors)

    def test_rejects_hardcoded_home_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "my-skill"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: my-skill\ndescription: Use when testing paths.\n---\n"
                "Open /home/alice/secret-project/file.md directly.\n",
                encoding="utf-8",
            )
            errors, _ = self.mod.validate_skill(skill)
            self.assertTrue(any("hardcoded personal home path" in e for e in errors), errors)

    def test_rejects_over_500_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "too-long"
            skill.mkdir()
            body = "\n".join(f"line {i}" for i in range(505))
            (skill / "SKILL.md").write_text(
                f"---\nname: too-long\ndescription: Use when testing line budget.\n---\n{body}\n",
                encoding="utf-8",
            )
            errors, _ = self.mod.validate_skill(skill)
            self.assertTrue(any("limit: 500" in e for e in errors), errors)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ValidateSkillTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
