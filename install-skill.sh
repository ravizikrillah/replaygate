#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/skills/replaygate/SKILL.md"

TARGETS=(
  "${HOME}/.agents/skills/replaygate"
  "${HOME}/.gemini/antigravity-cli/skills/replaygate"
  "${HOME}/.claude/skills/replaygate"
)

for dir in "${TARGETS[@]}"; do
  parent="$(dirname "$dir")"
  if [[ -d "$(dirname "$parent")" || "$dir" == "${HOME}/.agents/skills/replaygate" ]]; then
    mkdir -p "$dir"
    cp "$SKILL_SRC" "$dir/SKILL.md"
    echo "Installed replaygate skill -> $dir/SKILL.md"
  fi
done
