# Contributing to skill-distiller

Thanks for considering a contribution! This repository is designed as an extensible, zero-build-step home for `skill-distiller` and community-contributed Agent Skills.

## Pull Request Guidelines

- **One PR = one concern.** Keep each PR focused on a single skill addition, validator improvement, or installer fix.
- **No external runtime dependencies.** Keep `install.sh` POSIX/Bash-compatible on Linux and Python scripts strictly stdlib-only (Python 3.10+).
- **No personal paths or secrets.** Never commit `/home/<user>/`, `/Users/<user>/`, API keys, or private repository credentials.
- **Progressive disclosure.** Keep every `SKILL.md` ≤ 500 lines (ideally 120–250 lines) and move reference tables or worked examples into `references/` and `examples/`.

## Adding a New Skill

1. Create `skills/<skill-name>/SKILL.md` with lowercase-hyphen naming matching the directory name.
2. Add optional `references/`, `scripts/`, or `examples/` only when needed.
3. Run all validation gates locally before opening a PR:

```bash
bash -n install.sh
for d in skills/*/; do python3 skills/skill-distiller/scripts/validate_skill.py "$d"; done
python3 scripts/test-validate-skill.py
bash scripts/test-install.sh
```

4. Update `CHANGELOG.md` under `[Unreleased]`.
