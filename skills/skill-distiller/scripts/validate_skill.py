#!/usr/bin/env python3
"""Validate an Agent Skill directory against open SKILL.md standards.

Stdlib-only validator checking:
1. SKILL.md presence and valid YAML frontmatter (`name`, `description`).
2. Name format (lowercase a-z, 0-9, hyphens; <= 64 chars; matches folder name).
3. Description constraints (non-empty, <= 1,024 chars, no XML tags, trigger cues).
4. Line budget (<= 500 lines hard limit; warns above 300 lines).
5. Relative markdown links resolve to existing files within the skill directory.
6. No hardcoded personal home paths or obvious secret literals.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
XML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
HOME_PATH_RE = re.compile(r"(?:/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/|C:\\Users\\[^\\\s]+\\)")
SECRET_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,})"
)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str] | None:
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

    fields: dict[str, str] = {}
    current_key: str | None = None
    block_lines: list[str] = []

    def flush() -> None:
        nonlocal current_key, block_lines
        if current_key is not None:
            fields[current_key] = " ".join(part.strip() for part in block_lines if part.strip()).strip()
            current_key = None
            block_lines = []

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
                block_lines = []
            else:
                if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                    val = val[1:-1]
                fields[key] = val
        elif current_key is not None and line[0].isspace():
            block_lines.append(line)
    flush()
    body = "\n".join(lines[end_idx + 1 :])
    return fields, body


def validate_skill(skill_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not skill_dir.is_dir():
        return [f"skill directory does not exist: {skill_dir}"], warnings

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"missing required file: {skill_md}"], warnings

    content = skill_md.read_text(encoding="utf-8")
    parsed = parse_frontmatter(content)
    if parsed is None:
        errors.append("SKILL.md must begin with valid YAML frontmatter delimited by `---`")
        return errors, warnings

    fields, body = parsed
    name = fields.get("name", "")
    description = fields.get("description", "")

    if not name:
        errors.append("frontmatter missing required `name`")
    else:
        if len(name) > 64:
            errors.append(f"`name` exceeds 64 chars ({len(name)})")
        if not NAME_RE.fullmatch(name):
            errors.append(f"`name` must be lowercase alphanumeric + hyphens, got {name!r}")
        if name != skill_dir.name:
            errors.append(f"`name` ({name!r}) does not match directory name ({skill_dir.name!r})")

    if not description:
        errors.append("frontmatter missing required `description`")
    else:
        if len(description) > 1024:
            errors.append(f"`description` exceeds 1,024 chars ({len(description)})")
        if XML_TAG_RE.search(description):
            errors.append("`description` must not contain XML/HTML tags")
        if not any(cue in description.casefold() for cue in ("use when", "use for", "trigger", "activate")):
            warnings.append("`description` has no explicit trigger cue (e.g., 'Use when ...')")

    line_count = len(content.splitlines())
    if line_count > 500:
        errors.append(f"SKILL.md is {line_count} lines (limit: 500; move detail to references/)")
    elif line_count > 300:
        warnings.append(f"SKILL.md is {line_count} lines (consider moving detail to references/)")

    # Strip fenced code blocks before checking markdown links and personal paths
    stripped_body = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
    for match in LINK_RE.finditer(stripped_body):
        target = match.group(1).strip().split("#", 1)[0]
        if not target or target.startswith(("http://", "https://", "mailto:", "file://")):
            continue
        resolved = (skill_dir / target).resolve()
        if not resolved.exists():
            errors.append(f"broken relative link in SKILL.md: {match.group(1)!r}")

    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".py", ".sh", ".json", ".yaml", ".yml"}:
            continue
        if path.name == "validate_skill.py":
            continue
        file_text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(skill_dir)
        if SECRET_RE.search(file_text):
            errors.append(f"possible hardcoded secret in {rel}")
        # Check for hardcoded home paths outside code comments/examples explaining the rule
        non_code = re.sub(r"`[^`]+`", "", file_text)
        if HOME_PATH_RE.search(non_code):
            errors.append(f"hardcoded personal home path found in {rel}; use `~` or relative paths")

    return errors, warnings


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: validate_skill.py <path-to-skill-dir>", file=sys.stderr)
        return 2
    target = Path(argv[1]).expanduser().resolve()
    errors, warnings = validate_skill(target)
    for warning in warnings:
        print(f"WARN: {warning}")
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"OK: {target.name} passed all skill validation checks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
