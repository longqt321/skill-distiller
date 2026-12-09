#!/usr/bin/env bash
# Isolated tests for install.sh using a temporary HOME directory.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_HOME="$(mktemp -d)"
trap 'rm -rf "$TMP_HOME"' EXIT

export HOME="$TMP_HOME"

echo "1. Dry-run does not create files"
"$REPO_DIR/install.sh" --dry-run --target agents >/dev/null
[[ ! -e "$HOME/.agents/skills/skill-distiller" ]]

echo "2. List reports not installed before install"
"$REPO_DIR/install.sh" --list --target agents | grep -q "not installed"

echo "3. Symlink install + list + doctor"
"$REPO_DIR/install.sh" --symlink --target agents
[[ -L "$HOME/.agents/skills/skill-distiller" ]]
"$REPO_DIR/install.sh" --list --target agents | grep -q "symlink ->"
"$REPO_DIR/install.sh" --doctor --target agents

echo "4. Copy install into antigravity target + doctor"
"$REPO_DIR/install.sh" --copy --target antigravity
[[ -d "$HOME/.gemini/skills/skill-distiller" && ! -L "$HOME/.gemini/skills/skill-distiller" ]]
"$REPO_DIR/install.sh" --doctor --target antigravity

echo "5. Refuses to overwrite non-symlink without --force"
if "$REPO_DIR/install.sh" --symlink --target antigravity 2>/dev/null; then
  echo "FAIL: expected overwrite refusal without --force" >&2
  exit 1
fi

echo "6. Overwrites with --force"
"$REPO_DIR/install.sh" --symlink --target antigravity --force
[[ -L "$HOME/.gemini/skills/skill-distiller" ]]

echo "7. Uninstall removes symlink cleanly"
"$REPO_DIR/install.sh" --uninstall --target agents
[[ ! -e "$HOME/.agents/skills/skill-distiller" ]]
"$REPO_DIR/install.sh" --uninstall --target antigravity
[[ ! -e "$HOME/.gemini/skills/skill-distiller" ]]

echo "All install.sh tests passed."
