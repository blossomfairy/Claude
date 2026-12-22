#!/usr/bin/env bash
# Install Amy's Matcha review setup into an Antigravity workspace.
# Usage: bash install.sh [WORKSPACE_DIR] [--dry-run]
# Copies bundle/.agents/{skills,workflows,rules} into WORKSPACE_DIR/.agents.
# Never overwrites an existing file. Makes no commit and changes no app code.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/bundle/.agents"
TARGET=""
DRY=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
    *) TARGET="$a" ;;
  esac
done
TARGET="${TARGET:-$PWD}"

[ -d "$SRC" ] || { echo "Bundle not found: $SRC" >&2; exit 1; }
[ -d "$TARGET" ] || { echo "Workspace folder not found: $TARGET" >&2; exit 1; }
TARGET="$(cd "$TARGET" && pwd)"

copied=0; skipped=0
while IFS= read -r -d '' f; do
  rel="${f#"$SRC"/}"
  dest="$TARGET/.agents/$rel"
  if [ -e "$dest" ]; then
    echo "SKIP (exists)  .agents/$rel"; skipped=$((skipped+1))
  else
    if [ "$DRY" -eq 0 ]; then
      mkdir -p "$(dirname "$dest")"
      cp "$f" "$dest"
    fi
    echo "COPY           .agents/$rel"; copied=$((copied+1))
  fi
done < <(find "$SRC" -type f -print0)

[ "$DRY" -eq 1 ] && mode="Dry run: would copy" || mode="Copied"
echo "$mode $copied file(s), skipped $skipped existing, into $TARGET/.agents"
if [ "$DRY" -eq 0 ] && [ "$copied" -gt 0 ]; then
  echo "Next: open this folder as the workspace in Antigravity, then type /matcha-review."
fi
