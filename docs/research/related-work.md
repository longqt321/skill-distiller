# Related Work: What skill-distiller Can Learn

Compared on 2026-12-09 against three sources, read directly from their repositories or installed copies.

| Source | What it is | Size / signal |
| --- | --- | --- |
| [`anthropics/skills` → `skill-creator`](https://github.com/anthropics/skills/tree/main/skills/skill-creator) | Anthropic's skill for creating, evaluating and improving skills | `SKILL.md` 485 lines, 8 scripts, 3 grader/comparator/analyzer agent prompts, an HTML eval viewer |
| [`virgiliojr94/book-to-skill`](https://github.com/virgiliojr94/book-to-skill) | Converts books and document folders into structured skills | Python extractor + spec-driven generator; README cites 1,247 passing tests |
| `find-skills` (installed in Antigravity) | Helps users discover and install existing skills through the Skills CLI | `SKILL.md` 141 lines, instruction-only |

## 1. skill-creator

**What it does well**
- **Baseline comparison.** Each eval runs twice in the same turn: with the skill and without it (or with a snapshot of the old version when improving). A skill is only credited with what it adds over the baseline.
- **Iteration workspace.** Results live in `<skill>-workspace/iteration-N/eval-<name>/`, so rounds can be compared and a viewer can show previous feedback.
- **Description optimization loop.** 20 realistic queries, 8–10 should-trigger and 8–10 should-not-trigger. The valuable negatives are near-misses that share keywords, not obviously unrelated prompts.
- **Improvement heuristics.** Generalize from feedback instead of overfitting to three prompts; read transcripts, not just outputs; explain the *why* behind instructions; if every test run writes the same helper script, bundle it.
- **Pushy descriptions.** Counter under-triggering by naming contexts explicitly.

**Where skill-distiller differs**
- Distills from a real session (Phase 1), whereas skill-creator starts from intent and then tests.
- Ships a deterministic validator; skill-creator leans on running agents and graders.
- Has no baseline run, no trigger-query set, no iteration loop.

## 2. book-to-skill

**What it does well**
- **Deterministic half + generative half.** A Python extractor produces clean text and metadata; the agent follows `SKILL.md` to synthesize. The expensive structuring cost is paid once.
- **Fidelity gate (`tools/ground_check.py`).** Every claim the generated skill makes must be grounded in a declared span of the source, worked examples need provenance, and a number must match the list that follows it. This targets one-shot generation filling gaps from model memory.
- **Safety scan (`tools/scan_generated_skill.py`).** Advisory scan of generated skills for prompt injection and unsafe authority.
- **`provenance.json`.** Optional record of source hashes, mode, generator version and date.
- **On-demand chapter files.** Progressive disclosure applied to content, not only instructions.
- **Copyright posture.** Documents that confirmation before reading does not equal rights-holder authorization, and publishes private by default. Its remote search mode depends on an MCP book provider; judge the legal side of any provider yourself.

**Where skill-distiller differs**
- Its source is a workflow, not prose, so "claims grounded in source" becomes "steps grounded in observed commands". It currently states this as a principle but has no check for it.
- No security scan of the skill it writes.
- No provenance recording.

## 3. find-skills

**What it does well**
- **Discovery before creation.** Searches the Skills CLI (`npx skills find`) and the skills.sh leaderboard first.
- **Quality gate on recommendations.** Prefer 1K+ installs, be cautious under 100, weigh source reputation and repo stars, and never recommend on search results alone.
- **Graceful empty result.** Say nothing was found, offer to proceed directly, and suggest creating a skill.

**Where skill-distiller differs**
- Phase 1 only scans local `~/.agents/skills/` and workspace skills for overlap. It never checks whether a public skill already solves the problem.

## Gaps and candidate improvements

| # | Gap | Source | Cost | Suggested change |
| --- | --- | --- | --- | --- |
| 1 | Overlap check is local only (done in Phase 1) | find-skills | low | Add an optional `npx skills find <keywords>` step to Phase 1, with find-skills' quality thresholds |
| 2 | Near-miss negative trigger tests (done in Phase 3 and standards) | skill-creator | low | Extend the evals guidance: require at least one near-miss negative, not only an unrelated one |
| 3 | No with/without-skill baseline (protocol documented) | skill-creator | medium | Document a baseline run protocol in `community-standards.md`; do not build a runner |
| 4 | No check that steps come from observed reality | book-to-skill | medium | Optional `grounding.json` listing each step's evidence (command, transcript line, file); validator warns on steps with none |
| 5 | No scan of generated skill for injection | book-to-skill | medium | Advisory pattern scan in the validator, warning only |
| 6 | No provenance | book-to-skill | low | Optional `provenance.json` (source, date, distiller version) |
| 7 | No iteration loop | skill-creator | high | Out of scope until a runner exists |

Items 1, 2 and 3 are documentation-level and cheap. Items 4–6 are validator extensions and should follow the same severity policy as the evals check (errors only for structural problems, warnings for heuristics). Item 7 should wait.
