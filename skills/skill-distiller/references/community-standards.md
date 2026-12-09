# Agent Skills Community Standards & Authoring Reference

Distilled from the open Agent Skills specification (`agentskills.io`), Anthropic's upgraded `skill-creator` eval guidance, and cross-agent runtime conventions (Antigravity, Claude Code, Codex, Cursor).

## 1. Specification & File Layout

Standard cross-agent roots:
- **Global (cross-agent):** `~/.agents/skills/<skill-name>/`
- **Workspace (team-shared in git):** `.agents/skills/<skill-name>/`

Directory layout:
```text
<skill-name>/
├── SKILL.md          # Required: YAML frontmatter + core procedure (<= 500 lines)
├── evals/            # Recommended: evals.json (3-axis trigger + functional tests)
├── references/       # Optional: detailed specs, rubrics, API tables, checklists
├── scripts/          # Optional: deterministic CLI helpers / validators (stdlib-first)
├── examples/         # Optional: worked case studies, input/output pairs
└── assets/           # Optional: static templates or schemas
```

## 2. Official Frontmatter Contract (`agentskills.io`)

| Field | Required | Rule |
|---|---|---|
| `name` | Yes | Lowercase `a-z`, `0-9`, single `-`; ≤ 64 chars; matches folder name |
| `description` | Yes | Non-empty; ≤ 1,024 chars; third-person; **no XML/HTML tags** |
| `license` | No | SPDX identifier (e.g., `MIT`, `Apache-2.0`) |
| `compatibility` | No | Environment/runtime notes; ≤ 500 chars |
| `metadata` | No | Flat key-value mapping (e.g., `author`, `version`) |
| `allowed-tools` | No | Space-delimited tool allowlist (experimental across some runtimes) |

### Optimizing `description`
- **Focus on user intent, not internal mechanics.** Describe what the user asks for, not how your script parses files.
- **Include both positive triggers and negative boundaries.** Always include a crisp `Do not use for ...` clause to prevent false activation on adjacent tasks.

## 3. Three-Level Progressive Disclosure

1. **Level 1 — Metadata (`name` + `description`):** Always loaded at session startup.
2. **Level 2 — `SKILL.md` body:** Loaded only when activated. Target **≤ 250 lines** (hard limit: **500 lines**).
3. **Level 3 — Bundled files (`references/`, `scripts/`, `examples/`, `evals/`):** Loaded or executed only when needed.

## 4. Security & Install-Scanner Hygiene

Every file inside a skill directory must pass these hard checks (enforced by `validate_skill.py`):
- **No hardcoded personal home paths** (absolute Linux/macOS/Windows user home directories). Use `~` or relative links.
- **No secret literals** (`ghp_`, `github_pat_`, `sk-`, `AIza`, `AKIA`).
- **No unsafe remote shell pipes** (`curl` or `wget` piped directly into a shell).
- **No HTML-comment prompt-injection directives** (hidden override or exfiltration instructions inside HTML comments).

## 5. Quality Audit Rubric (`skill_cli.py audit`, 0–100)

| Criterion | Penalty if Missing/Violated |
|---|---|
| Hard validation errors (`validate_skill.py`) | `-20` per error (capped at `-50`) |
| `SKILL.md` length > 300 lines / > 250 lines | `-15` / `-5` |
| Missing negative trigger (`Do not use for ...`) | `-10` |
| Missing `evals/evals.json` | `-15` |
| Generic LLM filler phrases ("handle errors appropriately", "follow best practices", ...) | `-5` each (capped at `-15`) |
| Long `SKILL.md` (> 150 lines) with no `references/` or `examples/` | `-10` |
| Missing `license` field | `-5` |

## Sources
- https://agentskills.io/specification
- https://agentskills.io/skill-creation/best-practices
- https://agentskills.io/skill-creation/optimizing-descriptions
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills
