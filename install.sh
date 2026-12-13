#!/usr/bin/env bash
# Install skills from this archive into a Hermes Agent skills directory.
#
#   ./install.sh                       # every skill
#   ./install.sh github persian-deck   # only the named skills
#   HERMES_SKILLS=/path/to/skills ./install.sh
#
# Existing folders with the same name are replaced.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
src="$here/skills"

if [ ! -d "$src" ]; then
  echo "error: $src not found — run this script from the repository root" >&2
  exit 1
fi

if [ -n "${HERMES_SKILLS:-}" ]; then
  dest="$HERMES_SKILLS"
elif [ -n "${LOCALAPPDATA:-}" ] && [ -d "$HOME/AppData/Local/hermes" ]; then
  dest="$HOME/AppData/Local/hermes/skills"
else
  dest="$HOME/.hermes/skills"
fi
mkdir -p "$dest"

want=("$@")
matches() {
  local name="$1" rel="$2"
  [ "${#want[@]}" -eq 0 ] && return 0
  local w
  for w in "${want[@]}"; do
    [ "$w" = "$name" ] && return 0
    [ "$w" = "$rel" ] && return 0
  done
  return 1
}

installed=0
missing=("$@")
while IFS= read -r -d '' skillmd; do
  dir="$(dirname "$skillmd")"
  name="$(basename "$dir")"
  rel="${dir#"$src"/}"
  matches "$name" "$rel" || continue
  mkdir -p "$dest/$(dirname "$rel")"
  rm -rf "$dest/$rel"
  cp -a "$dir" "$dest/$rel"
  echo "  + $rel"
  installed=$((installed + 1))
  # drop this name from the "not found" list
  newmissing=()
  for m in "${missing[@]+"${missing[@]}"}"; do
    [ "$m" = "$name" ] || [ "$m" = "$rel" ] || newmissing+=("$m")
  done
  missing=("${newmissing[@]+"${newmissing[@]}"}")
done < <(find "$src" -name SKILL.md -print0)

echo
echo "installed $installed skill(s) into $dest"
if [ "${#want[@]}" -gt 0 ] && [ "${#missing[@]}" -gt 0 ]; then
  echo "warning: no skill found for: ${missing[*]}" >&2
  exit 2
fi
echo "restart Hermes (or start a new session) to pick them up."
