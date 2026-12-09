#!/usr/bin/env bash
# Automated Linux installer, updater, and doctor for skill-distiller skills.
# Supports symlink (dev/single-source-of-truth) or copy installs across
# open Agent Skills roots (~/.agents/skills, Antigravity, Claude Code, Codex, Cursor).

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$REPO_DIR/skills"
VALIDATOR="$SKILLS_SRC/skill-distiller/scripts/validate_skill.py"
CLI="$SKILLS_SRC/skill-distiller/scripts/skill_cli.py"

MODE="symlink"
TARGET="agents"
SKILL_FILTER=""
ACTION="install"
DRY_RUN=0
FORCE=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [OPTIONS]

Install, list, update, verify, or uninstall skills from this repository on Linux.

Options:
  --symlink               Install via symlink (default; edits in repo reflect immediately)
  --copy                  Install via standalone file copy
  --target <target>       Target agent root:
                            agents      ~/.agents/skills (default; cross-agent open standard)
                            antigravity ~/.gemini/skills
                            claude      ~/.claude/skills
                            codex       ~/.codex/skills
                            cursor      ~/.cursor/skills
                            all         all of the above
  --skill <name>          Install/uninstall only one skill (default: all under skills/)
  --force                 Overwrite existing non-symlink directory or file at destination
  --list                  List available skills and their install status for the selected target
  --update                Fast-forward pull latest repo changes and run --doctor
  --doctor                Verify installed skills, symlinks, Python 3, and run validate_skill.py
  --uninstall             Remove installed skill(s) from the selected target(s)
  --dry-run               Print planned actions without changing the filesystem
  -h, --help              Show this help message
EOF
}

die() {
  echo "ERROR: $*" >&2
  exit 1
}

resolve_target_dirs() {
  case "$1" in
    agents)      echo "$HOME/.agents/skills" ;;
    antigravity) echo "$HOME/.gemini/skills" ;;
    claude)      echo "$HOME/.claude/skills" ;;
    codex)       echo "$HOME/.codex/skills" ;;
    cursor)      echo "$HOME/.cursor/skills" ;;
    all)
      echo "$HOME/.agents/skills"
      echo "$HOME/.gemini/skills"
      echo "$HOME/.claude/skills"
      echo "$HOME/.codex/skills"
      echo "$HOME/.cursor/skills"
      ;;
    *)
      die "Unknown target '$1'. Expected: agents|antigravity|claude|codex|cursor|all"
      ;;
  esac
}

list_skills() {
  if [[ -n "$SKILL_FILTER" ]]; then
    [[ -d "$SKILLS_SRC/$SKILL_FILTER" ]] || die "Skill '$SKILL_FILTER' not found under $SKILLS_SRC"
    echo "$SKILL_FILTER"
    return
  fi
  local dir
  for dir in "$SKILLS_SRC"/*/; do
    [[ -d "$dir" ]] || continue
    [[ -f "$dir/SKILL.md" ]] || continue
    basename "$dir"
  done
}

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

do_install() {
  local target_dir skill src dest
  while IFS= read -r target_dir; do
    run_cmd mkdir -p "$target_dir"
    while IFS= read -r skill; do
      src="$SKILLS_SRC/$skill"
      dest="$target_dir/$skill"
      if [[ -L "$dest" ]]; then
        run_cmd rm "$dest"
      elif [[ -e "$dest" ]]; then
        if [[ "$FORCE" -eq 1 ]]; then
          run_cmd rm -rf "$dest"
        else
          die "Destination already exists (not a symlink): $dest (re-run with --force to replace)"
        fi
      fi
      if [[ "$MODE" == "symlink" ]]; then
        run_cmd ln -s "$src" "$dest"
        echo "OK: linked $dest -> $src"
      else
        run_cmd cp -r "$src" "$dest"
        echo "OK: copied $src -> $dest"
      fi
    done < <(list_skills)
  done < <(resolve_target_dirs "$TARGET")
}

do_uninstall() {
  local target_dir skill dest
  while IFS= read -r target_dir; do
    while IFS= read -r skill; do
      dest="$target_dir/$skill"
      if [[ -L "$dest" ]]; then
        run_cmd rm "$dest"
        echo "OK: removed symlink $dest"
      elif [[ -d "$dest" ]]; then
        run_cmd rm -rf "$dest"
        echo "OK: removed directory $dest"
      else
        echo "SKIP: not installed at $dest"
      fi
    done < <(list_skills)
  done < <(resolve_target_dirs "$TARGET")
}

do_list() {
  local target_dir skill dest state
  while IFS= read -r target_dir; do
    echo "Target: $target_dir"
    while IFS= read -r skill; do
      dest="$target_dir/$skill"
      if [[ -L "$dest" ]]; then
        state="symlink -> $(readlink "$dest")"
      elif [[ -d "$dest" ]]; then
        state="copy"
      else
        state="not installed"
      fi
      echo "  - $skill ($state)"
    done < <(list_skills)
  done < <(resolve_target_dirs "$TARGET")
}

do_doctor() {
  local failures=0
  if ! command -v python3 >/dev/null 2>&1; then
    echo "FAIL: python3 not found on PATH" >&2
    failures=$((failures + 1))
  else
    echo "OK: $(python3 --version)"
  fi

  local target_dir skill dest
  while IFS= read -r target_dir; do
    while IFS= read -r skill; do
      dest="$target_dir/$skill"
      if [[ ! -e "$dest" ]]; then
        echo "FAIL: $skill is not installed at $dest" >&2
        failures=$((failures + 1))
        continue
      fi
      if [[ -L "$dest" && ! -d "$dest" ]]; then
        echo "FAIL: broken symlink at $dest" >&2
        failures=$((failures + 1))
        continue
      fi
      if python3 "$VALIDATOR" "$dest"; then
        python3 "$CLI" audit "$dest" || true
      else
        failures=$((failures + 1))
      fi
    done < <(list_skills)
  done < <(resolve_target_dirs "$TARGET")

  if [[ "$failures" -gt 0 ]]; then
    echo "Doctor finished with $failures failure(s)." >&2
    exit 1
  fi
  echo "Doctor: all checks passed."
}

do_update() {
  run_cmd git -C "$REPO_DIR" pull --ff-only
  if [[ "$DRY_RUN" -eq 0 ]]; then
    do_doctor
  else
    echo "[dry-run] do_doctor"
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --symlink)   MODE="symlink"; shift ;;
    --copy)      MODE="copy"; shift ;;
    --target)
      [[ $# -ge 2 ]] || die "--target requires a value"
      TARGET="$2"; shift 2 ;;
    --skill)
      [[ $# -ge 2 ]] || die "--skill requires a value"
      SKILL_FILTER="$2"; shift 2 ;;
    --force)     FORCE=1; shift ;;
    --list)      ACTION="list"; shift ;;
    --update)    ACTION="update"; shift ;;
    --doctor)    ACTION="doctor"; shift ;;
    --uninstall) ACTION="uninstall"; shift ;;
    --dry-run)   DRY_RUN=1; shift ;;
    -h|--help)   usage; exit 0 ;;
    *)           die "Unknown option: $1 (run with --help)" ;;
  esac
done

case "$ACTION" in
  install)   do_install ;;
  uninstall) do_uninstall ;;
  list)      do_list ;;
  doctor)    do_doctor ;;
  update)    do_update ;;
esac
