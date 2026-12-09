---
name: skill-distiller
description: >-
  Distills, audits, refactors, and evaluates portable Agent Skills (`SKILL.md`)
  following the open agentskills.io specification. Use when the user asks to turn
  a completed workflow, session transcript, PR lifecycle, or repo runbook into an
  agent skill; audit or refactor an existing skill; or create trigger/functional
  evals (`evals/evals.json`). Do not use for one-off coding tasks or editing an
  unrelated codebase without creating, auditing, or refactoring a skill.
license: MIT
compatibility: Works with Antigravity, Claude Code, Codex, Cursor, and any agentskills.io runtime. Requires Python 3.10+ for bundled validator/CLI scripts.
metadata:
  author: longqt321
  version: "2.0.0"
---

# Skill Distiller

Turns real engineering workflows into high-signal, cross-agent skills under `~/.agents/skills/<name>/` or `.agents/skills/<name>/` — and audits or upgrades existing skills against the open `agentskills.io` specification.

- Spec, progressive disclosure, and security rules: [references/community-standards.md](./references/community-standards.md)
- Eval format (`evals/evals.json`): [references/eval-schema.md](./references/eval-schema.md)
- Worked example (GitHub PR review & split): [examples/pr-review-split-case-study.md](./examples/pr-review-split-case-study.md)

## Select Mode

Pick the mode matching the user's intent (or ask if ambiguous):

1. **Mode A — Distill (Create New Skill):** Extract a reusable skill from the current session, a GitHub PR, a repository, or a runbook.
2. **Mode B — Audit & Refactor (Upgrade Existing Skill):** Run `skill_cli.py audit`, identify bloat/filler/missing triggers/spec issues, and refactor into clean 3-level progressive disclosure.
3. **Mode C — Evaluate (Design Trigger & Functional Evals):** Author or expand `evals/evals.json` (obvious, paraphrased, negative triggers + functional assertions) and verify edge cases.

---

## Core Principles

1. **Ground every step in observed reality.** Record actual commands, exact error modes, and concrete verification gates — never vague, generic advice.
2. **3-Level Progressive Disclosure:**
   - **L1 (Frontmatter):** `name` (≤ 64 chars) + `description` (≤ 1,024 chars, user-intent triggers + explicit `Do not use for...`).
   - **L2 (`SKILL.md`):** Concise execution playbook, target ≤ 250 lines (hard cap: 500 lines).
   - **L3 (`references/`, `scripts/`, `examples/`, `evals/`):** Deep specs, deterministic stdlib helpers, case studies, and eval suites loaded only on demand.
3. **Zero personal leaks & safe defaults:** No hardcoded `/home/<user>/` paths, no raw secrets, no unsafe `curl ... | sh` pipes, and no HTML-comment prompt-injection patterns.
4. **Reuse before duplicating:** Check installed skills first and reference overlapping skills by name.

---

## Mode A: Distill (Create New Skill)

### Phase 1 — Silent Source Extraction
Before asking questions, inspect:
1. **Current session / external source:** Exact commands run, files changed, failures hit, and recovery paths taken.
2. **Existing skills:** Run `python3 ~/.agents/skills/skill-distiller/scripts/skill_cli.py list ~/.agents/skills` to avoid name collisions and spot reusable skills.
3. **External standards (if needed):** Verify current CLI flags or ecosystem specs rather than relying on memory.

### Phase 2 — Branch-by-Branch Interview (Mandatory)
Walk down the design tree **one decision at a time**, offering a `(Recommended)` default for each branch:
1. **Scope & I/O:** What is strictly in scope, out of scope, and expected input/output?
2. **Triggering:** Positive user phrasings (obvious + paraphrased) and negative boundaries.
3. **Rigidity & Safety Gates:** Which actions require explicit user confirmation (e.g., force-push, repo delete, remote publish)?
4. **Error Handling:** Stop and ask, fall back to a documented alternative, or fail closed?
5. **Code vs. Instruction-Only:** Pure `SKILL.md` + existing CLIs (YAGNI), or a stdlib helper under `scripts/`?
6. **Install Location & Name:** `~/.agents/skills/<name>/` vs `.agents/skills/<name>/`, final hyphenated name.

Present a compact **Design Summary** and confirm before creating files.

### Phase 3 — Scaffold & Author
Scaffold cleanly with the bundled CLI:

```bash
python3 ~/.agents/skills/skill-distiller/scripts/skill_cli.py init <target-dir> --with-refs
```

Then populate `SKILL.md`, `evals/evals.json`, and only the L3 directories actually needed (`references/`, `scripts/`, `examples/`).

### Phase 4 — Validate & Audit Gate
Run both hard validation and quality scoring before reporting completion:

```bash
python3 ~/.agents/skills/skill-distiller/scripts/validate_skill.py <target-dir>
python3 ~/.agents/skills/skill-distiller/scripts/skill_cli.py audit <target-dir>
```

Require `validate_skill.py` exit `0` and address any actionable `audit` findings (target score ≥ 90/100).

---

## Mode B: Audit & Refactor (Existing Skill)

1. Run `python3 ~/.agents/skills/skill-distiller/scripts/skill_cli.py audit <skill-dir>`.
2. Report the current score (`0–100`), hard errors, warnings, and refactor plan (trimming `SKILL.md` > 250 lines into `references/`, tightening `description` with negative triggers, removing filler, adding `evals/evals.json`).
3. Confirm scope with the user, apply edits, and re-run `validate_skill.py` + `audit` to prove improvement.

---

## Mode C: Evaluate (Trigger & Functional Evals)

1. Read [references/eval-schema.md](./references/eval-schema.md).
2. Draft `evals/evals.json` covering all 3 trigger axes (`obvious`, `paraphrased`, `negative`) plus 2–3 realistic `functional` prompts with observable assertions.
3. Validate with `validate_skill.py <skill-dir>` and walk through the trigger cases with the user to catch false positives or missed phrasings.
