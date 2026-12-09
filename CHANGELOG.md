# Changelog

All notable changes to this project will be documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **v2 tooling:** `skill_cli.py` (`init`, `validate`, `audit`, `list`); 3-mode `SKILL.md` (distill, audit/refactor, evaluate); `references/eval-schema.md`; `install.sh --list` and `--update`; frontmatter `license`, `compatibility`, `metadata`, `allowed-tools` checks; security checks for remote shell pipes and HTML-comment prompt injection.
- Validator now requires a `Do not use for ...` clause in `description` and a valid `evals/evals.json` (agentskills.io layout, >= 2 cases); warns on generic filler phrases. `skill-distiller` ships its own evals.
- `skills/skill-distiller/`: 4-phase meta-skill (`SKILL.md`), community authoring standards (`references/community-standards.md`), stdlib-only validator (`scripts/validate_skill.py`), and GitHub PR review-and-split worked case study (`examples/pr-review-split-case-study.md`).
- `install.sh`: automated Linux installer supporting `--symlink`, `--copy`, `--target` (`agents|antigravity|claude|codex|cursor|all`), `--skill`, `--force`, `--dry-run`, `--uninstall`, and `--doctor`.
- Automated test suites (`scripts/test-validate-skill.py`, `scripts/test-install.sh`) and GitHub Actions CI.
- `greptile.json`: automated PR code review configuration (`autoReview` on open and push).
