# skill-distiller

An open-standard, cross-agent **meta-skill** that distills any completed workflow—session transcript, GitHub PR lifecycle, repository runbook, or external reference—into a clean, validated **Agent Skill** (`SKILL.md`).

Works out of the box with **Antigravity**, **Claude Code**, **OpenAI Codex**, **Cursor**, and any runtime supporting the open [Agent Skills specification](https://agentskills.io/specification).

## Why `skill-distiller`?

Most AI-generated skills fail because they produce generic advice ("handle errors appropriately") instead of encoding real commands, observed failure modes, and hard-won gates.

`skill-distiller` v2 supports **3 operational modes** backed by stdlib-only validation and audit tooling:
1. **Distill (Create New Skill):** Extracts real execution steps from a session/PR/repo, runs a branch-by-branch interview before writing files, scaffolds with `skill_cli.py init`, and enforces 3-level progressive disclosure.
2. **Audit & Refactor (Upgrade Existing Skill):** Scores any skill `0–100` (`skill_cli.py audit`) for conciseness, negative trigger boundaries, filler phrases, and eval coverage, then refactors cleanly.
3. **Evaluate (Trigger & Functional Evals):** Authors and validates `evals/evals.json` covering obvious, paraphrased, and negative triggers plus observable functional assertions.

## Installation (Linux)

### Option 1: Clone & run `install.sh` (Recommended)

```bash
git clone https://github.com/longqt321/skill-distiller.git
cd skill-distiller
./install.sh --symlink
./install.sh --doctor
```

Common flags:
- `--symlink` *(default)*: links `skills/*` into `~/.agents/skills/` so `git pull` updates installed skills automatically.
- `--copy`: installs a standalone copy instead of a symlink.
- `--target <agents|antigravity|claude|codex|cursor|all>`: choose the agent skills root (default: `agents` → `~/.agents/skills`).
- `--skill <name>`: install or uninstall a single skill.
- `--list`: list available skills and whether each is symlinked, copied, or not installed.
- `--update`: fast-forward pull latest changes and run `--doctor`.
- `--force`: replace an existing non-symlink directory at the destination.
- `--dry-run`: preview actions without modifying files.
- `--uninstall`: remove installed skill(s).
- `--doctor`: verify Python 3, symlinks, run `validate_skill.py`, and print the `audit` quality score.

### Option 2: `npx skills add`

```bash
npx skills add longqt321/skill-distiller
```

## Usage

Once installed, prompt your agent naturally:
- *"Turn the workflow we just completed into a reusable agent skill."*
- *"Use `skill-distiller` to audit and refactor `~/.agents/skills/my-skill`."*
- *"Add `evals/evals.json` trigger tests for this skill."*

### CLI Helpers (Python 3.10+, zero external dependencies)

```bash
CLI=~/.agents/skills/skill-distiller/scripts/skill_cli.py

python3 "$CLI" init ~/.agents/skills/my-new-skill --with-refs
python3 "$CLI" validate ~/.agents/skills --all
python3 "$CLI" audit ~/.agents/skills/my-new-skill
python3 "$CLI" list ~/.agents/skills
```

## Repository Layout

```text
.
├── install.sh                                  # Automated Linux installer, updater & doctor
├── greptile.json                               # Automated PR code review config
├── skills/
│   └── skill-distiller/
│       ├── SKILL.md                            # Core 3-mode meta-skill (v2.0.0)
│       ├── evals/evals.json                    # 3-axis trigger + functional eval suite
│       ├── references/
│       │   ├── community-standards.md          # agentskills.io spec, security & audit rubric
│       │   └── eval-schema.md                  # evals/evals.json specification
│       ├── scripts/
│       │   ├── validate_skill.py               # Stdlib-only spec & security validator
│       │   └── skill_cli.py                    # Unified CLI (init, validate, audit, list)
│       └── examples/pr-review-split-case-study.md
├── scripts/
│   ├── test-validate-skill.py                  # Unit tests for validate_skill.py & skill_cli.py
│   └── test-install.sh                         # Isolated HOME tests for install.sh
└── .github/                                    # CI workflow + Issue/PR templates
```

## Contributing

Contributions—bug fixes, validator improvements, and new community skills under `skills/<skill-name>/`—are welcome! See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines and validation gates.

Pull requests are checked automatically by GitHub Actions CI (`validate_skill.py`, unit tests, and `install.sh` tests) and reviewed by Greptile (configured via [`greptile.json`](./greptile.json)).

## License

[MIT](./LICENSE)
