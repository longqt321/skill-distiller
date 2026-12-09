# Changelog

All notable changes to this project will be documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **3-mode `SKILL.md` (v2.0.0):** Distill (create new skill), Audit & Refactor (upgrade existing skill), and Evaluate (design 3-axis trigger + functional evals).
- **Full `agentskills.io` frontmatter & security validation (`validate_skill.py`):** supports `license`, `compatibility` (≤ 500 chars), `metadata`, `allowed-tools`, `--all`, `--json`, `evals/evals.json` schema validation, unsafe remote shell-pipe detection, and HTML-comment prompt-injection detection.
- **Unified stdlib CLI (`skills/skill-distiller/scripts/skill_cli.py`):** `init`, `validate`, `audit` (0–100 quality score + refactor suggestions), and `list`.
- **Eval suite & schema:** dogfooded `skills/skill-distiller/evals/evals.json` and `references/eval-schema.md`.
- **`install.sh` extensions:** `--list` (shows installed state) and `--update` (`git pull --ff-only` + `--doctor`), plus audit output inside `--doctor`.
- `skills/skill-distiller/`: 4-phase meta-skill (`SKILL.md`), community authoring standards (`references/community-standards.md`), stdlib-only validator (`scripts/validate_skill.py`), and GitHub PR review-and-split worked case study (`examples/pr-review-split-case-study.md`).
- `install.sh`: automated Linux installer supporting `--symlink`, `--copy`, `--target` (`agents|antigravity|claude|codex|cursor|all`), `--skill`, `--force`, `--dry-run`, `--uninstall`, and `--doctor`.
- Automated test suites (`scripts/test-validate-skill.py`, `scripts/test-install.sh`) and GitHub Actions CI.
- `greptile.json`: automated PR code review configuration (`autoReview` on open and push).
