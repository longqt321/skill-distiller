#!/usr/bin/env python3
"""Validate an Agent Skill directory against open SKILL.md standards.

Stdlib-only validator checking:
1. SKILL.md presence and valid YAML frontmatter (`name`, `description`).
2. Name format (lowercase a-z, 0-9, hyphens; <= 64 chars; matches folder name).
3. Description constraints (non-empty, <= 1,024 chars, no XML tags, trigger cues).
4. Line budget (<= 500 lines hard limit; warns above 300 lines).
5. Relative markdown links resolve to existing files within the skill directory.
6. No hardcoded personal home paths or obvious secret literals.
7. Description states when NOT to use the skill; `evals/evals.json` follows the
   agentskills.io layout (>= 2 cases); generic filler phrases in the body warn.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
XML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
HOME_PATH_RE = re.compile(r"(?:/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/|C:\\Users\\[^\\\s]+\\)")
FILLER_PHRASES = (
    "handle errors appropriately",
    "handle errors gracefully",
    "follow best practices",
    "ensure code quality",
    "use common sense",
)
NEGATIVE_CUES = ("do not use", "don't use", "not for")
QUOTED_RE = re.compile(
    r"\"[^\"\n]*\"|(?<!\w)'[^'\n]*'(?!\w)|\u201c[^\u201d\n]*\u201d|\u2018[^\u2019\n]*\u2019"
)
# Fences are removed by strip_fences() (handles longer closing fences).
ALLOWED_FRONTMATTER_KEYS = {
    "name", "description", "license", "compatibility", "metadata", "allowed-tools",
}
PIPE_SHELL_RE = re.compile(r"\b(?:curl|wget)\b[^\n|]{0,160}\|\s*(?:sudo\s+)?(?:ba)?sh\b", re.IGNORECASE)
HTML_INJECTION_RE = re.compile(
    r"<!--[^>]{0,400}\b(?:ignore\s+(?:all\s+)?previous\s+instructions|"
    r"disregard\s+system\s+prompt|override\s+safety|exfiltrate)\b[^>]{0,400}-->",
    re.IGNORECASE | re.DOTALL,
)
GENERIC_FILLER_PHRASES = (
    "handle errors appropriately", "follow best practices", "ensure high quality",
    "use your best judgment", "as appropriate",
)


def strip_fences(body: str) -> str:
    """Remove fenced Markdown blocks, including indented fences and longer closing fences."""
    lines = body.splitlines(keepends=True)
    out: list[str] = []
    fence: str | None = None
    for line in lines:
        stripped = line.lstrip(" \t")
        marker = re.match(r"(`{3,}|~{3,})", stripped)
        if fence is None and marker:
            fence = marker.group(1)
            continue
        if fence is not None:
            close = re.match(r"(`{3,}|~{3,})[ \t]*\r?\n?$", stripped)
            if close and close.group(1)[0] == fence[0] and len(close.group(1)) >= len(fence):
                fence = None
            continue
        out.append(line)
    return "".join(out)

def _strip_quotes(val: str) -> str:
    if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
        return val[1:-1]
    return val


SECRET_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,})"
)


def parse_frontmatter(text: str) -> tuple[dict, str] | None:
    """Parse standard SKILL.md YAML frontmatter using stdlib only."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    try:
        end_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None
    fields: dict = {}
    current_key: str | None = None
    block_mode: str | None = None  # folded | map | inline-map
    block_lines: list[str] = []
    map_data: dict[str, str] = {}

    def flush() -> None:
        nonlocal current_key, block_mode, block_lines, map_data
        if current_key is None:
            return
        if block_mode == "folded":
            fields[current_key] = " ".join(p.strip() for p in block_lines if p.strip()).strip()
        elif block_mode in {"map", "inline-map"}:
            fields[current_key] = dict(map_data)
        current_key = None; block_mode = None; block_lines = []; map_data = {}

    for line in lines[1:end_idx]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace() and ":" in line:
            flush()
            key, _, val = line.partition(":")
            key = key.strip(); val = val.strip()
            if val in {">", ">-", "|", "|-"}:
                current_key, block_mode, block_lines = key, "folded", []
            elif val == "" or val == "{}":
                current_key, block_mode, map_data = key, "map", {}
            elif val.startswith("{") and val.endswith("}"):
                current_key, block_mode, map_data = key, "inline-map", {}
                for item in val[1:-1].split(","):
                    if ":" in item:
                        k, _, v = item.partition(":")
                        map_data[k.strip()] = _strip_quotes(v.strip())
            else:
                fields[key] = _strip_quotes(val)
        elif current_key is not None and line[0].isspace():
            if block_mode == "folded":
                block_lines.append(line)
            elif block_mode == "map" and ":" in line:
                k, _, v = line.strip().partition(":")
                map_data[k.strip()] = _strip_quotes(v.strip())
    flush()
    return fields, "\n".join(lines[end_idx + 1:])


def validate_evals(skill_dir: Path, name: str) -> list[str]:
    """Check evals/evals.json: the agentskills.io evals[] layout or v2 triggers/functional."""
    path = skill_dir / "evals" / "evals.json"
    if not path.is_file():
        return ["missing evals/evals.json (see https://agentskills.io/skill-creation/evaluating-skills)"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"invalid evals/evals.json: {exc}"]
    if isinstance(data, dict) and "triggers" in data and "evals" not in data:
        return validate_trigger_schema(path, name)
    errors: list[str] = []
    if not isinstance(data, dict) or data.get("skill_name") != name:
        errors.append(f"evals/evals.json `skill_name` must equal {name!r}")
    cases = data.get("evals") if isinstance(data, dict) else None
    if not isinstance(cases, list) or len(cases) < 2:
        return errors + ["evals/evals.json needs an `evals` list with at least 2 cases"]
    seen: set[object] = set()
    for idx, case in enumerate(cases, 1):
        label = f"evals[{idx}]"
        if not isinstance(case, dict):
            errors.append(f"{label} must be an object")
            continue
        case_id = case.get("id")
        if isinstance(case_id, bool) or not isinstance(case_id, (int, str)):
            errors.append(f"{label} needs an `id` that is an integer or string")
        elif case_id in seen:
            errors.append(f"{label} has duplicate `id` {case_id!r}")
        else:
            seen.add(case_id)
        for key in ("prompt", "expected_output"):
            if not isinstance(case.get(key), str) or not case[key].strip():
                errors.append(f"{label} needs a non-empty string `{key}`")
        files = case.get("files", [])
        if not isinstance(files, list) or not all(isinstance(f, str) and f for f in files):
            errors.append(f"{label} `files` must be a list of non-empty path strings")
        else:
            for rel in files:
                if not (skill_dir / rel).is_file():
                    errors.append(f"{label} references missing file {rel!r}")
        assertions = case.get("assertions", [])
        if not isinstance(assertions, list) or not all(isinstance(a, str) and a.strip() for a in assertions):
            errors.append(f"{label} `assertions` must be a list of non-empty strings")
    return errors


def validate_trigger_schema(evals_path: Path, expected_skill: str) -> list[str]:
    """Validate the v2 triggers/functional eval schema when used instead of the PR3 evals[] schema."""
    errors: list[str] = []
    try:
        data = json.loads(evals_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"invalid evals/evals.json: {exc}"]
    if not isinstance(data, dict):
        return ["evals/evals.json root must be a JSON object"]
    skill_name = data.get("skill", data.get("skill_name"))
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
                    errors.append(f"evals/evals.json `functional[{idx}]` must be an object"); continue
                if not isinstance(case.get("prompt"), str) or not case["prompt"].strip():
                    errors.append(f"evals/evals.json `functional[{idx}].prompt` must be a non-empty string")
                assertions = case.get("assertions")
                if not isinstance(assertions, list) or not assertions or not all(isinstance(a, str) and a.strip() for a in assertions):
                    errors.append(f"evals/evals.json `functional[{idx}].assertions` must be a non-empty list of strings")
    return errors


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
        if not any(cue in description.casefold() for cue in NEGATIVE_CUES):
            errors.append("`description` must state when NOT to use the skill (e.g., 'Do not use for ...')")

    unknown_keys = sorted(set(fields) - ALLOWED_FRONTMATTER_KEYS)
    if unknown_keys:
        warnings.append(f"non-standard frontmatter key(s): {', '.join(unknown_keys)}")
    compatibility = fields.get("compatibility", "")
    if compatibility:
        if not isinstance(compatibility, str):
            errors.append("`compatibility` must be a string")
        elif len(compatibility) > 500:
            errors.append(f"`compatibility` exceeds 500 chars ({len(compatibility)})")
    if "metadata" in fields and not isinstance(fields["metadata"], dict):
        errors.append("`metadata` must be a key-value mapping")

    if name:
        errors.extend(validate_evals(skill_dir, name))

    line_count = len(content.splitlines())
    if line_count > 500:
        errors.append(f"SKILL.md is {line_count} lines (limit: 500; move detail to references/)")
    elif line_count > 300:
        warnings.append(f"SKILL.md is {line_count} lines (consider moving detail to references/)")

    # Strip fenced code blocks (``` or ~~~) before checking markdown links and personal paths
    stripped_body = strip_fences(body)
    unquoted = QUOTED_RE.sub("", re.sub(r"`[^`]*`", "", stripped_body)).casefold()
    for phrase in FILLER_PHRASES:
        if phrase in unquoted:
            warnings.append(f"generic filler in SKILL.md: {phrase!r}; replace with a concrete command or failure mode")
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
        if HTML_INJECTION_RE.search(file_text):
            errors.append(f"suspicious HTML comment prompt-injection pattern in {rel}")
        # Strip fenced blocks and inline code for path/link checks, but inspect raw text for executable pipes.
        non_code = strip_fences(re.sub(r"`[^`]+`", "", file_text))
        if HOME_PATH_RE.search(non_code):
            errors.append(f"hardcoded personal home path found in {rel}; use `~` or relative paths")
        if path.suffix in {".md", ".sh"} and PIPE_SHELL_RE.search(file_text):
            errors.append(f"unsafe remote shell pipe (`curl|sh` or `wget|bash`) in {rel}")

    return errors, warnings


def audit_skill(skill_dir: Path) -> dict:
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
            score -= 15; suggestions.append(f"SKILL.md is {line_count} lines; trim under 250 lines using references/.")
        elif line_count > 250:
            score -= 5; suggestions.append(f"SKILL.md is {line_count} lines; consider trimming under 250 lines.")
        if not any(neg in desc.casefold() for neg in NEGATIVE_CUES):
            score -= 10; suggestions.append("Add an explicit negative trigger boundary (`Do not use for ...`) to `description`.")
        if "license" not in fields:
            score -= 5; suggestions.append("Add `license` (e.g. `MIT`) to frontmatter for open-source clarity.")
        found_filler = [phrase for phrase in GENERIC_FILLER_PHRASES if phrase in body.casefold()]
        if found_filler:
            score -= min(15, 5 * len(found_filler))
            suggestions.append(f"Replace generic filler phrase(s): {', '.join(found_filler)}.")
        if line_count > 150 and not (skill_dir / "references").is_dir() and not (skill_dir / "examples").is_dir():
            score -= 10; suggestions.append("Use Level-3 progressive disclosure (`references/` or `examples/`).")
    has_evals = (skill_dir / "evals" / "evals.json").is_file()
    if not has_evals:
        score -= 15; suggestions.append("Add `evals/evals.json` with trigger and functional test cases.")
    return {"skill": skill_dir.name, "path": str(skill_dir), "score": max(0, score),
            "lines": line_count, "has_evals": has_evals, "errors": errors,
            "warnings": warnings, "suggestions": suggestions}


def discover_skill_dirs(root: Path) -> list[Path]:
    if (root / "SKILL.md").is_file():
        return [root]
    return sorted(child for child in root.iterdir() if child.is_dir() and (child / "SKILL.md").is_file())


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Validate Agent Skill directories against agentskills.io.")
    parser.add_argument("path", help="Skill directory (or parent directory with --all)")
    parser.add_argument("--all", action="store_true", help="Validate all skill subdirectories under path")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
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
        any_error |= bool(errors)
        results.append({"skill": skill_dir.name, "path": str(skill_dir), "ok": not errors,
                        "errors": errors, "warnings": warnings})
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
