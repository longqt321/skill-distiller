# Worked Case Study: Distilling "Harden a Skill Validator" (Interview-Driven, Repo Source)

A second example, complementing the PR split case study. Here the source is a **code repository** (this one), not a session transcript, and the interview drives a *design* decision rather than a procedure.

## 1. Observed Source

- **Starting state:** `validate_skill.py` (164 lines, stdlib-only) checked frontmatter, name, description length, line budget, links, secrets and home paths. `community-standards.md` recommended 3-axis testing (triggering, functional, failure-mode), but nothing in the repo supported or enforced it.
- **Facts found by reading, not asking:** the shipped skill had no `evals/`; the description of the shipped skill already contained `Do not use for ...`; the unit test `test_shipped_skill_distiller_passes` asserted `errors == []` and `warnings == []`, so any new rule had to be satisfied by the repo's own skill first.
- **Reference check:** the agentskills.io *evaluating-skills* page defines `evals/evals.json` as `{"skill_name", "evals": [{"id", "prompt", "expected_output", "files", "assertions"}]}`. That schema was fetched rather than recalled.

## 2. Interview (one decision at a time)

| Branch | Question | Options offered | User chose |
| --- | --- | --- | --- |
| Scope | Which direction first? | skill quality / platform coverage / onboarding / simplification | **Quality of generated skills** |
| Code vs instruction | How far should eval support go? | schema + validator only / LLM runner needing API keys / validator only | **Schema + validator only** (no API key, stays portable) |
| Safety gates | How strict should the new checks be? | all warnings / mixed / all errors | **Missing `Do not use` and missing `evals.json` are errors; generic filler is a warning** |

The recommended option was marked on each question; the user took all three recommendations, but the second branch was the real fork: a runner would have broken the stdlib-only, no-credentials guarantee.

## 3. Failure Modes Hit and How They Were Resolved

1. **Self-test hazard (anticipated, not observed).** Core Principle 1 *quotes* "handle errors gracefully" as an anti-example, so a naive substring scan would flag `SKILL.md` itself. The filler check was therefore written to strip inline code and quoted text first, with a test showing a quoted phrase does not warn and a bare one does.
2. **Existing tests assumed no evals.** By reading them beforehand: the earlier tests only assert that specific error messages appear (`any(...)`), so extra errors were harmless; only the "shipped skill passes" test needed the skill to gain an `evals.json`.
3. **Breaking change for existing skills.** Any skill distilled earlier now fails CI until it adds `evals.json` and a negative clause. This was recorded in the PR description and CHANGELOG instead of being hidden behind a flag.
4. **`gh pr create` failed on first attempt** ("must first push the current branch" even though the push had printed a remote hint). Fallback that worked: pass `--head <branch> --base main` explicitly.

## 4. Resulting Skill Changes

- `validate_evals()` plus a negative-clause error and filler warning in `validate_skill.py`.
- `evals/evals.json` for `skill-distiller` with four cases: a casual prompt, a precise prompt against a named file, a near-miss negative (asks what SKILL.md frontmatter is, so it shares keywords but must not start a distillation), and an unrelated negative.
- Phase 3 now requires writing evals; Phase 4 lists the new validator checks and an optional run-the-evals step.
- Validator and CLI tests grew from 10 to 18; all pass.

## 5. Takeaways for Future Distillations

- When the source is a repo, read its own tests first: they state the invariants a change must keep.
- Fetch external schemas instead of remembering them.
- Decide severity (error vs warning) in the interview; it is the choice users most often regret leaving implicit.
- A new gate must pass on the project's own shipped artifact before it is introduced.
