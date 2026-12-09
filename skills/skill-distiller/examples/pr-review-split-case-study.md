# Worked Case Study: Distilling a GitHub PR Review & Split Session

This example shows how `skill-distiller` extracts reusable procedure, failure modes, and gates from a real engineering session rather than generic advice.

## 1. Observed Session Summary

- **Starting state:** One open PR (`#581`, 22 files across 5 subsystems) received `CHANGES_REQUESTED` from the repo maintainer plus 4 open Greptile bot findings (`3/5` score).
- **Hidden constraint discovered by inspecting GitHub:** A sibling PR (`#573`) touching `self_check.py` was still `OPEN`.
- **Actions executed:**
  1. Audited PR metadata, maintainer review, inline bot comments, and sibling PR overlap via `gh pr view` / `gh api`.
  2. Cloned fork, added `upstream` remote, fetched latest `upstream/main`.
  3. Partitioned the 22 files into 4 mutually exclusive branches (100% file coverage, 0 `plugin.json` version edits per ADR 0009):
     - 3 independent branches pushed & opened as focused PRs (`#611`, `#612`, `#613`).
     - 1 overlapping branch (`self_check.py`) scoped, fixed, and converted to **Draft** on `#581` waiting for `#573`.
  4. Fixed every verified defect at root cause + added regression tests, verifying locally before pushing.
  5. When Greptile scored the 3 new PRs (`4/5`, `4/5`, `5/5`) with 6 non-blocking P2s, fixed all 6 P2s, pushed normal commits, and commented `@greptileai` to trigger same-head re-review (ADR 0016).

## 2. Hard-Won Failure Modes Captured (High-Value Skill Material)

These are the exact details that make a distilled skill genuinely useful instead of generic prose:

| Observed Pitfall | Reusable Rule to Encode in a Distilled Skill |
|---|---|
| `HTMLParser(convert_charrefs=True)` crashed on a 5,003-digit numeric entity (`ValueError: Exceeds the limit (4300 digits)`) | Before adopting a new parser, run the existing adversarial test suite; prefer reusing the repo's existing tokenizer (`html_tokens` + `TAG_ATTR_RE`). |
| Pre-tool safety hook blocked `git push --force-with-lease` | Never bypass safety hooks. Offer two clean paths: (a) non-force new branch + close old PR, or (b) print exact command for the user to run manually. |
| Greptile did not auto-retrigger on follow-up pushes (`Last reviewed commit` stayed on commit 1) | Always verify `headRefOid` matches Greptile's `Last reviewed commit`; if stale, post `@greptileai` with commit SHA and summary of fixes. |
| Splitting docs accidentally left a `#612` behavior note inside `#613` | Cross-check every doc hunk against the code actually present in each split PR. |

## 3. Resulting Skill Blueprint (If Distilled Into Its Own Skill)

- **Name:** `oss-pr-review-split`
- **Trigger description:** *"Use when a GitHub PR receives maintainer `CHANGES_REQUESTED` or AI reviewer (Greptile/Copilot) feedback asking to split a large PR, fix review findings with regression tests, coordinate around open sibling PRs, or retrigger same-head review gates."*
- **Phases:** (1) Triage PR + sibling PRs + `CONTRIBUTING.md`/ADRs → (2) Partition files 1:1 on latest `upstream/main` → (3) Fix root cause + regression tests per branch → (4) Push non-destructive branches & open PRs (confirm before any force-push) → (5) Verify same-head bot re-review & CI.
