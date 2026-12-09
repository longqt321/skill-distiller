#!/usr/bin/env python3
"""Validate and audit Agent Skill directories against the agentskills.io spec.

Stdlib-only validator and quality auditor.

Hard validation gates (exit 1 on failure):
1. SKILL.md presence and valid YAML frontmatter (`name`, `description`).
2. agentskills.io frontmatter rules:
   - `name`: lowercase a-z, 0-9, single hyphens; <= 64 chars; matches directory name.
   - `description`: non-empty; <= 1,024 chars; no XML/HTML tags.
   - `compatibility` (optional): <= 500 chars.
   - `license`, `metadata`, `allowed-tools` (optional).
3. Line budget: SKILL.md <= 500 lines (warns above 300).
4. Relative markdown links resolve to existing files within the skill directory.
5. Valid `evals/evals.json` schema when present.
6. Security hygiene: no hardcoded personal home paths, obvious secrets,
   remote `curl|sh` / `wget|bash` pipes, or HTML-comment prompt-injection patterns.

Quality audit (`audit_skill`, 0-100 score):
Evaluates conciseness, negative trigger boundaries, 3-axis eval coverage,
progressive disclosure, and absence of generic LLM filler phrases.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ALLOWED_FRONTMATTER_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
XML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
HOME_PATH_RE = re.compile(r"(?:/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/|C:\\Users\\[^\\\s]+\\)")
SECRET_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|"
    r"AIza[0-9A-Za-z\-_]{30,}|AKIA[0-9A-Z]{16})"
)
PIPE_SHELL_RE = re.compile(r"\b(?:curl|wget)\b[^\n|]{0,160}\|\s*(?:sudo\s+)?(?:ba)?sh\b", re.IGNORECASE)
HTML_INJECTION_RE = re.compile(
    r"<!--[^>]{0,400}\b(?:ignore\s+(?:all\s+)?previous\s+instructions|"
    r"disregard\s+system\s+prompt|override\s+safety|exfiltrate)\b[^>]{0,400}-->",
    re.IGNORECASE | re.DOTALL,
)

GENERIC_FILLER_PHRASES = (
    "handle errors appropriately",
    "follow best practices",
    "ensure high quality",
    "use your best judgment",
    "as appropriate",
)


def _strip_quotes(val: str) -> str:
    if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
        return val[1:-1]
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str] | None:
    """Parse standard SKILL.md YAML frontmatter using stdlib only."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None

    fields: dict[str, Any] = {}
    current_key: str | None = None
    block_mode: str | None = None  # "folded" | "map"
    block_lines: list[str] = []
    map_data: dict[str, str] = {}

    def flush() -> None:
        nonlocal current_key, block_mode, block_lines, map_data
        if current_key is None:
            return
        if block_mode == "folded":
            fields[current_key] = " ".join(part.strip() for part in block_lines if part.strip()).strip()
        elif block_mode == "map":
            fields[current_key] = dict(map_data)
        current_key = None
        block_mode = None
        block_lines = []
        map_data = {}

    for line in lines[1:end_idx]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace() and ":" in line:
            flush()
            key, _, val = line.partition(":")
            key = key.strip()
            val = val.strip()
            if val in {">", ">-", "|", "|-"}:
                current_key = key
                block_mode = "folded"
                block_lines = []
            elif val == "":
                current_key = key
                block_mode = "map"
                map_data = {}
            else:
                fields[key] = _strip_quotes(val)
        elif current_key is not None and line[0].isspace():
            if block_mode == "folded":
                block_lines.append(line)
            elif block_mode == "map" and ":" in line:
                sub_k, _, sub_v = line.strip().partition(":")
                map_data[sub_k.strip()] = _strip_quotes(sub_v.strip())
    flush()
    body = "\n".join(lines[end_idx + 1 :])
    return fields, body


def validate_evals_file(evals_path: Path, expected_skill: str) -> list[str]:
    """Validate optional evals/evals.json schema."""
    errors: list[str] = []
    try:
        data = json.loads(evals_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid evals/evals.json: {exc}"]

    if not isinstance(data, dict):
        return ["evals/evals.json root must be a JSON object"]

    skill_name = data.get("skill")
    if expected_skill and skill_name != expected_skill:
        errors.append(f"evals/evals.json `skill` ({skill_name!r}) does not match {expected_skill!r}")

    triggers = data.get("triggers")
    if not isinstance(triggers, dict):
        errors.append("evals/evals.json missing `triggers` object")
    else:
        for axis in ("obvious", "paraphrased", "negative"):
            items = triggers.get(axis)
            if not isinstance(items, list) or not items or not all(isinstance(x, str) and x.strip() for x in items):
                errors.append(f"evals/evals.json `triggers.{axis}` must be a non-empty list of strings")

    functional = data.get("functional")
    if functional is not None:
        if not isinstance(functional, list):
            errors.append("evals/evals.json `functional` must be a list")
        else:
            for idx, case in enumerate(functional):
                if not isinstance(case, dict):
                    errors.append(f"evals/evals.json `functional[{idx}]` must be an object")
                    continue
                if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
                    errors.append(f"evals/evals.json `functional[{idx}].prompt` must be a non-empty string")
                assertions = case.get("assertions")
                if (
                    not isinstance(assertions, list)
                    or not assertions
                    or not all(isinstance(a, str) and a.strip() for a in assertions)
                ):
                    errors.append(f"evals/evals.json `functional[{idx}].assertions` must be a non-empty list of strings")

    return errors


def validate_skill(skill_dir: Path) -> tuple[list[str], list[str]]:
    """Run hard spec, link, evals, and security checks on one skill directory."""
    errors: list[str] = []
    warnings: list[str] = []

    if not skill_dir.is_dir():
        return [f"skill directory does not exist: {skill_dir}"], warnings

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"missing required file: {skill_md}"], warnings

    try:
        content = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [f"SKILL.md is not valid UTF-8: {exc}"], warnings

    parsed = parse_frontmatter(content)
    if parsed is None:
        errors.append("SKILL.md must begin with valid YAML frontmatter delimited by `---`")
        return errors, warnings

    fields, body = parsed
    unknown_keys = sorted(set(fields.keys()) - ALLOWED_FRONTMATTER_KEYS)
    if unknown_keys:
        warnings.append(f"non-standard frontmatter key(s): {', '.join(unknown_keys)}")

    name = fields.get("name", "")
    description = fields.get("description", "")
    compatibility = fields.get("compatibility", "")

    if not isinstance(name, str) or not name:
        errors.append("frontmatter missing required `name`")
    else:
        if len(name) > 64:
            errors.append(f"`name` exceeds 64 chars ({len(name)})")
        if not NAME_RE.fullmatch(name):
            errors.append(f"`name` must be lowercase alphanumeric + single hyphens, got {name!r}")
        if name != skill_dir.name:
            errors.append(f"`name` ({name!r}) does not match directory name ({skill_dir.name!r})")

    if not isinstance(description, str) or not description:
        errors.append("frontmatter missing required `description`")
    else:
        if len(description) > 1024:
            errors.append(f"`description` exceeds 1,024 chars ({len(description)})")
        if XML_TAG_RE.search(description):
            errors.append("`description` must not contain XML/HTML tags")
        if not any(cue in description.casefold() for cue in ("use when", "use for", "trigger", "activate")):
            warnings.append("`description` has no explicit trigger cue (e.g., 'Use when ...')")

    if compatibility:
        if not isinstance(compatibility, str):
            errors.append("`compatibility` must be a string")
        elif len(compatibility) > 500:
            errors.append(f"`compatibility` exceeds 500 chars ({len(compatibility)})")

    if "metadata" in fields and not isinstance(fields["metadata"], dict):
        errors.append("`metadata` must be a key-value mapping")

    line_count = len(content.splitlines())
    if line_count > 500:
        errors.append(f"SKILL.md is {line_count} lines (limit: 500; move detail to references/)")
    elif line_count > 300:
        warnings.append(f"SKILL.md is {line_count} lines (consider moving detail to references/)")

    stripped_body = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
    for match in LINK_RE.finditer(stripped_body):
        target = match.group(1).strip().split("#", 1)[0]
        if not target or target.startswith(("http://", "https://", "mailto:", "file://")):
            continue
        resolved = (skill_dir / target).resolve()
        if not resolved.exists():
            errors.append(f"broken relative link in SKILL.md: {match.group(1)!r}")

    evals_file = skill_dir / "evals" / "evals.json"
    if evals_file.exists():
        errors.extend(validate_evals_file(evals_file, name if isinstance(name, str) else ""))

    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".py", ".sh", ".json", ".yaml", ".yml"}:
            continue
        if path.name == "validate_skill.py":
            continue
        file_text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(skill_dir)
        if SECRET_RE.search(file_text):
            errors.append(f"possible hardcoded secret in {rel}")
        if HTML_INJECTION_RE.search(file_text):
            errors.append(f"suspicious HTML comment prompt-injection pattern in {rel}")
        non_code = re.sub(r"`[^`]+`", "", file_text)
        if HOME_PATH_RE.search(non_code):
            errors.append(f"hardcoded personal home path found in {rel}; use `~` or relative paths")
        if path.suffix in {".md", ".sh"} and PIPE_SHELL_RE.search(non_code):
            errors.append(f"unsafe remote shell pipe (`curl|sh` or `wget|bash`) in {rel}")

    return errors, warnings


def audit_skill(skill_dir: Path) -> dict[str, Any]:
    """Compute a 0-100 quality score and actionable refactor suggestions."""
    errors, warnings = validate_skill(skill_dir)
    score = 100
    suggestions: list[str] = []

    if errors:
        score -= min(50, 20 * len(errors))
        suggestions.append(f"Fix {len(errors)} hard validation error(s) first.")

    skill_md = skill_dir / "SKILL.md"
    line_count = 0
    if skill_md.is_file():
        content = skill_md.read_text(encoding="utf-8", errors="replace")
        line_count = len(content.splitlines())
        parsed = parse_frontmatter(content)
        fields, body = parsed if parsed else ({}, content)
        desc = str(fields.get("description", ""))

        if line_count > 300:
            score -= 15
            suggestions.append(f"SKILL.md is {line_count} lines; trim under 250 lines using references/.")
        elif line_count > 250:
            score -= 5
            suggestions.append(f"SKILL.md is {line_count} lines; consider trimming under 250 lines.")

        if not any(neg in desc.casefold() for neg in ("do not use", "don't use", "not for", "avoid for")):
            score -= 10
            suggestions.append("Add an explicit negative trigger boundary (`Do not use for ...`) to `description`.")

        if "license" not in fields:
            score -= 5
            suggestions.append("Add `license` (e.g. `MIT`) to frontmatter for open-source clarity.")

        body_lower = body.casefold()
        found_filler = [phrase for phrase in GENERIC_FILLER_PHRASES if phrase in body_lower]
        if found_filler:
            score -= min(15, 5 * len(found_filler))
            suggestions.append(f"Replace generic filler phrase(s) with concrete commands/gates: {', '.join(found_filler)}.")

        if line_count > 150 and not (skill_dir / "references").is_dir() and not (skill_dir / "examples").is_dir():
            score -= 10
            suggestions.append("Use Level-3 progressive disclosure (`references/` or `examples/`) for detailed material.")

    evals_file = skill_dir / "evals" / "evals.json"
    has_evals = evals_file.is_file()
    if not has_evals:
        score -= 15
        suggestions.append("Add `evals/evals.json` with obvious, paraphrased, and negative trigger test cases.")

    return {
        "skill": skill_dir.name,
        "path": str(skill_dir),
        "score": max(0, score),
        "lines": line_count,
        "has_evals": has_evals,
        "errors": errors,
        "warnings": warnings,
        "suggestions": suggestions,
    }


def discover_skill_dirs(root: Path) -> list[Path]:
    if (root / "SKILL.md").is_file():
        return [root]
    return sorted(
        child for child in root.iterdir() if child.is_dir() and (child / "SKILL.md").is_file()
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Validate Agent Skill directory(ies) against agentskills.io.")
    parser.add_argument("path", help="Skill directory (or parent directory when using --all)")
    parser.add_argument("--all", action="store_true", help="Validate all skill subdirectories under path")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    args = parser.parse_args(argv[1:])

    target = Path(args.path).expanduser().resolve()
    dirs = discover_skill_dirs(target) if args.all else [target]
    if not dirs:
        print(f"FAIL: no skill directories with SKILL.md found under {target}", file=sys.stderr)
        return 1

    results = []
    any_error = False
    for skill_dir in dirs:
        errors, warnings = validate_skill(skill_dir)
        if errors:
            any_error = True
        results.append({
            "skill": skill_dir.name,
            "path": str(skill_dir),
            "ok": not errors,
            "errors": errors,
            "warnings": warnings,
        })

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for item in results:
            for warning in item["warnings"]:
                print(f"WARN [{item['skill']}]: {warning}")
            if item["errors"]:
                for error in item["errors"]:
                    print(f"FAIL [{item['skill']}]: {error}", file=sys.stderr)
            else:
                print(f"OK: {item['skill']} passed all skill validation checks")

    return 1 if any_error else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
