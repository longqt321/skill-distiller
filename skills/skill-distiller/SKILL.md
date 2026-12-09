---
name: skill-distiller
description: >-
  Distills any completed workflow, session transcript, PR lifecycle, repo runbook,
  or external reference into a portable, community-standard Agent Skill (`SKILL.md`).
  Use when the user asks to turn a workflow into a skill, save lessons or a repeatable
  process as a skill, package what we just did into an agent skill, or build a reusable
  skill from a GitHub PR, repo, or document. Do not use for one-off task execution or
  editing an unrelated codebase without creating or refactoring a skill.
license: MIT
compatibility: Works with Antigravity, Claude Code, Codex, Cursor, and any agentskills.io runtime. Requires Python 3.10+ for the bundled validator and CLI.
metadata:
  version: "2.0.0"
---

# Skill Distiller

Converts a real workflow (from the current session or an external source such as a PR, repository, or document) into a clean, cross-agent skill under the open Agent Skills specification (`~/.agents/skills/<name>/` or `.agents/skills/<name>/`).

> Read [references/community-standards.md](./references/community-standards.md) before authoring the final files if you need the full specification, description-writing heuristics, or anti-pattern checklist.
> See [examples/pr-review-split-case-study.md](./examples/pr-review-split-case-study.md) for a worked example distilled from a real GitHub PR session, and [examples/validator-evals-case-study.md](./examples/validator-evals-case-study.md) for one where the source is a repository and the interview decides design severity.

## Select Mode

Pick the mode matching the user's intent (ask if ambiguous):

1. **Mode A — Distill (create a new skill):** Phases 1–4 below.
2. **Mode B — Audit & refactor (upgrade an existing skill):** see the last section.
3. **Mode C — Evaluate (design trigger and functional evals):** see the last section.

## Core Principles

1. **Extract from real execution, never generic advice.** Every step, gate, and failure mode must come from observed reality (actual commands, actual errors, actual review rules), not vague LLM filler ("handle errors gracefully").
2. **3-Level Progressive Disclosure:**
   - **L1 (Frontmatter):** `name` + `description` (always in context — optimize for user intent and clear triggers).
   - **L2 (`SKILL.md`):** Concise execution procedure, ≤ 500 lines (aim for 120–250 lines).
   - **L3 (`references/`, `scripts/`, `examples/`):** Deep specs, templates, helper scripts, and worked examples loaded only on demand.
3. **Cross-Agent Portability:** Follow the open Agent Skills layout (`SKILL.md` + optional `references/`, `scripts/`, `examples/`) with no hardcoded personal home paths (`/home/<user>/...`) or secrets.
4. **Reuse before reimplementing:** Check installed skills first; reference existing skills by name instead of duplicating their procedures.

---

## Phase 1: Source Extraction (Read Before Asking)

Gather concrete facts silently before interviewing the user:

1. **Current session / transcript:** List the exact sequence of actions taken, tools/CLIs used, gates passed or failed, unexpected pitfalls hit, and decisions made.
2. **External source (if provided):** Inspect the target PR, repository (`CONTRIBUTING.md`, ADRs, CI workflows), or document directly.
3. **Existing skills overlap:** Scan `~/.agents/skills/` and workspace `.agents/skills/` to avoid name collisions and identify skills to reference rather than duplicate. If the `find-skills` skill is installed or `npx skills` is available, also run `npx skills find <keywords>` and apply its quality bar before suggesting an existing skill instead: prefer 1K+ installs, treat under 100 with caution, check source reputation and repo stars. If nothing credible exists, say so and continue.
4. **Community grounding (when domain practices evolve):** Run a focused web search for current ecosystem standards or CLI flags rather than relying on stale memory.

---

## Phase 2: Deep Branch-by-Branch Interview (Mandatory)

**Always interview the user before writing any skill files.** Walk down the design tree **one decision at a time**, giving a `(Recommended)` option for each branch. Skip any question already answered by inspecting the codebase/session.

Resolve these branches in order:

1. **Scope & Boundaries:** What exact workflow is in scope, what is explicitly out of scope, and what are the concrete inputs and outputs?
2. **Input Sources & Triggering:** What user phrasings should activate the skill, and what look-alike requests must *not* trigger it?
3. **Step Rigidity & Safety Gates:** Which steps are strict/mandatory (e.g., validation gates, explicit confirmation before destructive/remote actions like `git push --force`, `gh pr create`, DB writes) vs flexible?
4. **Error Handling & Edge Cases:** When a tool, API, or check fails (e.g., hook blocks a command, rate limit, missing dependency, upstream conflict), should the agent stop and ask, fall back to a documented alternative, or fail closed?
5. **Code vs Instruction-Only:** Does any step need a deterministic helper script in `scripts/` (prefer stdlib Python or single-binary Go), or is pure `SKILL.md` + existing CLIs (`gh`, `git`, `rg`, etc.) sufficient (YAGNI)?
6. **Install Location & Portability:** Global cross-agent (`~/.agents/skills/<name>/`), workspace-shared (`.agents/skills/<name>/`), or custom path?
7. **Name & Validation Sample:** Confirm final hyphenated `name` and at least one concrete positive + negative trigger example.

After resolving all branches, present a brief **Design Summary** (directory tree, frontmatter draft, referenced skills, scripts if any) and confirm before writing.

---

## Phase 3: Authoring the Skill

Create the skill directory with only the folders actually needed:

```text
<root>/<skill-name>/
├── SKILL.md            # Required: YAML frontmatter + crisp procedure (<=500 lines)
├── references/         # Optional: bulky specs, checklists, rubrics, templates
├── scripts/            # Optional: deterministic validators or CLI helpers
├── evals/evals.json    # Required: 2-3+ realistic test prompts with expected_output (+ optional assertions)
└── examples/           # Optional: worked case studies / input-output pairs
```

Authoring rules:
- **YAML Frontmatter:**
  - `name`: lowercase alphanumeric + hyphens, ≤ 64 chars, must match directory name.
  - `description`: ≤ 1,024 chars, third-person, no XML tags. State **what it does**, **when to use it** (user intent/phrases), and **when NOT to use it**.
- **Procedure Body:**
  - Use imperative, numbered phases with explicit stop/verification gates.
  - Document concrete failure modes observed in practice (e.g., "If X hook blocks Y, offer non-destructive fallback Z").
  - Link `references/`, `scripts/`, and `examples/` using relative markdown links (`./references/...`).
  - Write `evals/evals.json` (`skill_name`, `evals[]` with `id`, `prompt`, `expected_output`, optional `files`/`assertions`). Include one casual prompt, one precise prompt, and at least one **near-miss negative** prompt: it shares keywords with the skill but needs something different, so the skill must stay dormant. An obviously unrelated prompt does not count.
  - Keep `SKILL.md` free of personal machine paths, raw tokens, or project-specific noise (put project-specific examples in `examples/`).

---

## Phase 4: Validation & Handoff

Run the bundled validator on the newly created skill directory:

```bash
python3 ~/.agents/skills/skill-distiller/scripts/validate_skill.py <path-to-skill-dir>
python3 ~/.agents/skills/skill-distiller/scripts/skill_cli.py audit <path-to-skill-dir>
```

`validate_skill.py` exits `0` (`OK`) and `audit` reports a score; aim for >= 90/100 and address its suggestions.

The validator must exit `0` (`OK`). It checks:
1. Valid YAML frontmatter (`name`, `description`), length limits, character rules, and folder-name match.
2. `description` contains trigger guidance and no XML tags.
3. `SKILL.md` line budget (≤ 500 lines; warns above 300).
4. All relative markdown links resolve to existing files inside the skill directory.
5. No hardcoded personal home paths (`/home/<user>/`, `/Users/<user>/`) or obvious secret patterns.
6. `description` has a `Do not use for ...` clause and `evals/evals.json` is valid (>= 2 cases, unique ids, existing `files`). Generic filler phrases in the body only warn.

Finally, verify **3-axis triggering** mentally with the user:
- **Obvious trigger:** Should activate on direct phrasing.
- **Paraphrased trigger:** Should activate on indirect phrasing of the same intent.
- **Negative trigger:** Must stay dormant on unrelated tasks.

Then, when the user wants proof, run each eval prompt twice in fresh sessions (with the skill, and with no skill or the previous version) and compare both against `expected_output` and `assertions`; the skill is credited only with what it adds over the baseline (see [references/community-standards.md](./references/community-standards.md) section 4). Report the created file paths, validator output, and how to invoke or test the new skill.

---

## Mode B: Audit & Refactor (Existing Skill)

1. Run `python3 ~/.agents/skills/skill-distiller/scripts/skill_cli.py audit <skill-dir>` (add `--all` for a tree, `--json` for machine output).
2. Report the score (`0–100`), hard errors, warnings, and a refactor plan: trim `SKILL.md` above 250 lines into `references/`, tighten `description` with negative triggers, remove filler, add `evals/evals.json`.
3. Confirm scope with the user, apply the edits, then re-run `validate_skill.py` and `audit` to prove the improvement.

## Mode C: Evaluate (Trigger & Functional Evals)

1. Read [references/eval-schema.md](./references/eval-schema.md) for the alternative `triggers` / `functional` layout; both that layout and the `evals[]` layout in Phase 3 validate.
2. Draft or expand `evals/evals.json` covering all three trigger axes (`obvious`, `paraphrased`, `negative`, with at least one near-miss negative) plus 2–3 realistic functional prompts with observable assertions.
3. Validate with `validate_skill.py <skill-dir>` and walk through the trigger cases with the user to catch false positives or missed phrasings.
