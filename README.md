# skill-distiller

[![CI](https://github.com/longqt321/skill-distiller/actions/workflows/ci.yml/badge.svg)](https://github.com/longqt321/skill-distiller/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

An open-standard, cross-agent **meta-skill** that distills any completed workflow—session transcript, GitHub PR lifecycle, repository runbook, or external reference—into a clean, validated **Agent Skill** (`SKILL.md`).

Works out of the box with **Antigravity**, **Claude Code**, **OpenAI Codex**, **Cursor**, and any runtime supporting the open [Agent Skills specification](https://agentskills.io/specification).

## Why `skill-distiller`?

Most AI-generated skills fail because they produce generic advice ("handle errors appropriately") instead of encoding real commands, observed failure modes, and hard-won gates.

`skill-distiller` v2 supports **3 operational modes** backed by stdlib-only validation and audit tooling:
1. **Distill (create a new skill):** extract real execution steps from a session/PR/repo, run a branch-by-branch interview, then scaffold with `skill_cli.py init`.
2. **Audit & refactor (upgrade an existing skill):** score it 0–100 with `skill_cli.py audit` for conciseness, negative triggers, filler and eval coverage.
3. **Evaluate (design trigger and functional evals):** author and validate `evals/evals.json` covering obvious, paraphrased, near-miss negative triggers plus functional assertions.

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
- `--force`: replace an existing non-symlink directory at the destination.
- `--dry-run`: preview actions without modifying files.
- `--uninstall`: remove installed skill(s).
- `--doctor`: verify Python 3, symlinks, and run `validate_skill.py` on installed skills.

### Option 2: `npx skills add`

```bash
npx skills add longqt321/skill-distiller
```

## Usage

Once installed, prompt your agent naturally:
- *"Turn the workflow we just completed into a reusable agent skill."*
- *"Use `skill-distiller` to package this GitHub PR lifecycle into a skill."*
- *"Save this repo's release runbook as an agent skill."*

To validate any skill directory manually:

```bash
python3 ~/.agents/skills/skill-distiller/scripts/validate_skill.py path/to/my-skill
```

## Repository Layout

```text
.
├── install.sh                                  # Automated Linux installer & doctor
├── skills/
│   └── skill-distiller/
│       ├── SKILL.md                            # Core 4-phase meta-skill
│       ├── references/community-standards.md   # agentskills.io + Anthropic authoring standards
│       ├── scripts/validate_skill.py           # Stdlib-only skill validator
│       └── examples/pr-review-split-case-study.md
├── scripts/
│   ├── test-validate-skill.py                  # Unit tests for validate_skill.py
│   └── test-install.sh                         # Isolated HOME tests for install.sh
└── .github/                                    # CI workflow + Issue/PR templates
```

## Related work

Comparison with Anthropic's `skill-creator`, `book-to-skill` and `find-skills`, with a ranked list of gaps: [docs/research/related-work.md](./docs/research/related-work.md).

## Contributing

Contributions—bug fixes, validator improvements, and new community skills under `skills/<skill-name>/`—are welcome! See [CONTRIBUTING.md](./CONTRIBUTING.md) for guidelines and validation gates.

Pull requests are checked automatically by GitHub Actions CI (`validate_skill.py`, unit tests, and `install.sh` tests) and reviewed by Greptile (configured via [`greptile.json`](./greptile.json)).

## License

[MIT](./LICENSE)
