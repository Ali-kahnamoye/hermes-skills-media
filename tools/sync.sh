#!/usr/bin/env bash
# Refresh this repository from the live Hermes skills directory, then rebuild the docs.
#
# Only the categories already present in this repo are copied: the archive repo has all of
# them, a per-category repo has just its own.
#
#   ./tools/sync.sh
#   HERMES_SKILLS=/path/to/skills ./tools/sync.sh
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ -n "${HERMES_SKILLS:-}" ]; then
  src="$HERMES_SKILLS"
elif [ -n "${LOCALAPPDATA:-}" ] && [ -d "$HOME/AppData/Local/hermes/skills" ]; then
  src="$HOME/AppData/Local/hermes/skills"
else
  src="$HOME/.hermes/skills"
fi

[ -d "$src" ] || { echo "error: source skills dir not found: $src" >&2; exit 1; }

cats=()
if [ -d "$here/skills" ]; then
  for d in "$here"/skills/*/; do
    [ -d "$d" ] && cats+=("$(basename "$d")")
  done
fi

echo "source: $src"
echo "target: $here/skills"

mkdir -p "$here/skills"
if [ "${#cats[@]}" -eq 0 ]; then
  # fresh checkout with no skills yet: take everything
  find "$src" -mindepth 1 -maxdepth 1 ! -name '.hub' ! -name '.*' -exec cp -a {} "$here/skills/" \;
else
  for c in "${cats[@]}"; do
    if [ -d "$src/$c" ]; then
      rm -rf "$here/skills/$c"
      cp -a "$src/$c" "$here/skills/$c"
      echo "  synced $c"
    else
      echo "  warning: $c not found in $src" >&2
    fi
  done
fi

find "$here/skills" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
find "$here/skills" -type f \( -name '*.pyc' -o -name 'Thumbs.db' -o -name '.DS_Store' \) -delete

python3 "$here/tools/build_index.py" "$here"
echo "done. review with 'git status' and commit."
