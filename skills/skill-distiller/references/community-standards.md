# Agent Skills Community Standards & Authoring Reference

Distilled from the open Agent Skills specification (`agentskills.io`), Anthropic's Skill Authoring Best Practices, and Antigravity's customization system.

## 1. Specification & File Layout

Standard cross-agent roots:
- **Global (cross-agent):** `~/.agents/skills/<skill-name>/` (discovered by Antigravity, Claude Code, Codex, Cursor, `npx skills add`).
- **Workspace (team-shared in git):** `.agents/skills/<skill-name>/`.

Required and optional structure:
```text
<skill-name>/
├── SKILL.md          # Required: YAML frontmatter + core instructions
├── references/       # Optional: detailed specs, rubrics, API tables, checklists
├── scripts/          # Optional: deterministic CLI helpers / validators (stdlib-first)
└── examples/         # Optional: worked case studies, input/output samples
```

## 2. Frontmatter Contract

| Field | Rule | Why it matters |
|---|---|---|
| `name` | Lowercase `a-z`, `0-9`, `-`; ≤ 64 chars; matches folder name | Used as the canonical skill ID across runtimes |
| `description` | Non-empty; ≤ 1,024 chars; third-person; **no XML tags** | Always loaded in L1 context; drives automatic skill activation |

### Optimizing `description` (from `agentskills.io`)
- **Focus on user intent, not internal mechanics.** Describe what the user asks for ("when the user asks to split a PR or address review comments"), not how your script works internally.
- **Include both positive triggers and negative boundaries.** Add a crisp `Do not use for ...` clause to prevent false activation on adjacent tasks.
- **Be specific rather than polite.** Vague descriptions ("helps with git") either never trigger or trigger constantly.

## 3. Three-Level Progressive Disclosure

Context window tokens are a shared public good:
1. **Level 1 — Metadata (`name` + `description`):** Loaded at session startup for every installed skill. Keep crisp.
2. **Level 2 — `SKILL.md` body:** Loaded only when the skill activates. Keep under **500 lines** (ideally 120–250 lines). Put only the decision tree, mandatory gates, and pointers to L3 files here.
3. **Level 3 — Bundled files (`references/`, `scripts/`, `examples/`):** Loaded only when a specific phase needs them. Scripts can be executed without reading their entire source into context.

## 4. Three-Axis Skill Testing

Before declaring a skill production-ready, test across three axes:
1. **Triggering tests:**
   - Obvious prompt (uses keywords from `description`) → activates.
   - Paraphrased prompt (same intent, different wording/language) → activates.
   - Unrelated / adjacent prompt (covered by `Do not use for`) → does **not** activate.
   - Make at least one negative a **near-miss** (shares keywords but needs another skill); an obviously unrelated prompt tests nothing.
2. **Functional tests:** Run any bundled scripts on both a valid fixture and an adversarial/broken fixture; verify exact exit codes and messages.
3. **Failure-mode / safety tests:** Verify the skill stops for confirmation on destructive/remote actions and degrades cleanly when a tool, hook, or dependency is unavailable.

### Baseline protocol (with vs without the skill)

For each case in `evals/evals.json`, run the same prompt in two fresh sessions started in the same turn:
- **New skill:** one session with the skill installed, one with no skill.
- **Improving a skill:** one session with the new version, one with a snapshot of the old version (`cp -r <skill> <workspace>/skill-snapshot/` before editing).

Save outputs under `<skill>-workspace/iteration-<N>/<eval-id>/{with_skill,baseline}/`, grade each assertion PASS or FAIL with quoted evidence, and keep the skill only if it beats the baseline. Adapted from Anthropic's `skill-creator`; no runner is shipped, the agent performs the runs.

## 5. Common Anti-Patterns to Avoid

- **Generic LLM filler:** Writing "handle errors appropriately" or "follow best practices" instead of concrete, observed commands and failure branches.
- **Monolithic `SKILL.md`:** Dumping 1,200 lines of reference tables into `SKILL.md` instead of splitting into `references/`.
- **Hardcoded personal environment:** Embedding `/home/<user>/...`, machine-specific tokens, or private repo URLs in reusable instructions.
- **Reinventing installed skills:** Rewriting procedures already provided by an installed skill instead of referencing it by name.
- **Unverified claims:** Shipping a skill with broken relative links or untested helper scripts.

## Sources
- https://agentskills.io/specification
- https://agentskills.io/skill-creation/best-practices
- https://agentskills.io/skill-creation/optimizing-descriptions
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
