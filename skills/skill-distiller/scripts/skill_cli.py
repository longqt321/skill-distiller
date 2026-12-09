#!/usr/bin/env python3
"""Unified stdlib-only CLI for scaffolding, validating, auditing, and listing Agent Skills.

Subcommands:
  init <dir>       Scaffold a new agentskills.io-compliant skill with evals/evals.json
  validate <path>  Run hard validation checks (--all, --json)
  audit <path>     Score skill quality 0-100 with actionable refactor suggestions (--all, --json)
  list <root>      List discovered skills with line counts, evals, and audit scores
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import validate_skill as validator  # noqa: E402


SKILL_TEMPLATE = """---
name: {name}
description: >-
  Describe what this skill does in third-person and when to activate it.
  Use when the user asks to [primary intent]. Do not use for [non-trigger boundary].
license: {license}
compatibility: Works with Antigravity, Claude Code, Codex, and Cursor.
metadata:
  version: "0.1.0"
---

# {title}

Concise overview of the workflow this skill codifies.

## When to Use

- Trigger condition 1
- Trigger condition 2

## Procedure

1. **Inspect first:** Gather concrete facts before editing.
2. **Execute:** Run the minimal, verifiable steps.
3. **Verify:** Confirm outputs with a runnable check before reporting done.
"""

EVALS_TEMPLATE = """{{
  "skill": "{name}",
  "triggers": {{
    "obvious": [
      "Use {name} to complete this task"
    ],
    "paraphrased": [
      "Help me run the {title_lower} workflow on this project"
    ],
    "negative": [
      "Answer a general knowledge question unrelated to {name}"
    ]
  }},
  "functional": [
    {{
      "prompt": "Run the {name} workflow on a sample input",
      "assertions": [
        "Follows the documented procedure steps",
        "Verifies output before reporting completion"
      ]
    }}
  ]
}}
"""


def cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.dir).expanduser().resolve()
    name = target.name
    if not validator.NAME_RE.fullmatch(name) or len(name) > 64:
        print(
            f"FAIL: directory name {name!r} must be lowercase alphanumeric + single hyphens (<= 64 chars)",
            file=sys.stderr,
        )
        return 1
    existing = [target / "SKILL.md"] if (target / "SKILL.md").exists() and not args.force else []
    if existing:
        print(f"FAIL: {existing[0]} already exists (pass --force to overwrite)", file=sys.stderr)
        return 1

    target.mkdir(parents=True, exist_ok=True)
    (target / "evals").mkdir(exist_ok=True)
    if args.with_refs:
        (target / "references").mkdir(exist_ok=True)
    if args.with_scripts:
        (target / "scripts").mkdir(exist_ok=True)

    title = " ".join(part.capitalize() for part in name.split("-"))
    (target / "SKILL.md").write_text(
        SKILL_TEMPLATE.format(name=name, title=title, license=args.license),
        encoding="utf-8",
    )
    if not (target / "evals" / "evals.json").exists() or args.force:
        (target / "evals" / "evals.json").write_text(
            EVALS_TEMPLATE.format(name=name, title_lower=title.lower()),
            encoding="utf-8",
        )

    errors, _ = validator.validate_skill(target)
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print(f"OK: initialized spec-compliant skill at {target}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    argv = ["validate_skill.py", args.path]
    if args.all:
        argv.append("--all")
    if args.json:
        argv.append("--json")
    return validator.main(argv)


def cmd_audit(args: argparse.Namespace) -> int:
    target = Path(args.path).expanduser().resolve()
    dirs = validator.discover_skill_dirs(target) if args.all else [target]
    if not dirs:
        print(f"FAIL: no skill directories found under {target}", file=sys.stderr)
        return 1

    reports = [validator.audit_skill(d) for d in dirs]
    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        for rep in reports:
            status = "PASS" if not rep["errors"] else "FAIL"
            evals_tag = "yes" if rep["has_evals"] else "no"
            print(f"{rep['skill']}: {rep['score']}/100 [{status}] (lines={rep['lines']}, evals={evals_tag})")
            for err in rep["errors"]:
                print(f"  ERROR: {err}")
            for warn in rep["warnings"]:
                print(f"  WARN:  {warn}")
            for tip in rep["suggestions"]:
                print(f"  TIP:   {tip}")

    return 1 if any(rep["errors"] for rep in reports) else 0


def cmd_list(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"FAIL: directory does not exist: {root}", file=sys.stderr)
        return 1
    dirs = validator.discover_skill_dirs(root)
    if not dirs:
        print(f"No skills found under {root}")
        return 0
    for d in dirs:
        rep = validator.audit_skill(d)
        status = "OK" if not rep["errors"] else "FAIL"
        evals_tag = "evals" if rep["has_evals"] else "no-evals"
        print(f"- {rep['skill']:<28} {status:<4} score={rep['score']:>3}/100  lines={rep['lines']:<3}  ({evals_tag})")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="CLI helper for creating, validating, and auditing Agent Skills.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold a new spec-compliant skill directory")
    p_init.add_argument("dir", help="Target directory path (folder name becomes skill name)")
    p_init.add_argument("--license", default="MIT", help="SPDX license identifier (default: MIT)")
    p_init.add_argument("--with-refs", action="store_true", help="Create empty references/ directory")
    p_init.add_argument("--with-scripts", action="store_true", help="Create empty scripts/ directory")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing SKILL.md and evals/evals.json")
    p_init.set_defaults(func=cmd_init)

    p_val = sub.add_parser("validate", help="Run hard spec and security checks")
    p_val.add_argument("path", help="Skill directory (or root directory with --all)")
    p_val.add_argument("--all", action="store_true", help="Validate all skill subdirectories")
    p_val.add_argument("--json", action="store_true", help="Output JSON")
    p_val.set_defaults(func=cmd_validate)

    p_audit = sub.add_parser("audit", help="Compute 0-100 quality score and refactor suggestions")
    p_audit.add_argument("path", help="Skill directory (or root directory with --all)")
    p_audit.add_argument("--all", action="store_true", help="Audit all skill subdirectories")
    p_audit.add_argument("--json", action="store_true", help="Output JSON")
    p_audit.set_defaults(func=cmd_audit)

    p_list = sub.add_parser("list", help="List skills under a root directory with status")
    p_list.add_argument("root", nargs="?", default="~/.agents/skills", help="Skills root directory")
    p_list.set_defaults(func=cmd_list)

    args = parser.parse_args(argv[1:])
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
