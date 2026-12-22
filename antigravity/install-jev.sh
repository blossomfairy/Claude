#!/usr/bin/env bash
# Connect Jev (TypeSafe) to Antigravity on macOS as an MCP server.
# Usage: bash install-jev.sh [--dry-run] [--model jev-1.14.0] [--cap 0.01]
# - Installs the jev CLI with Homebrew only after you answer y.
# - Never reads, prints or stores the API key: you run `jev auth login` yourself.
# - Adds a "jev" entry to Antigravity's MCP config (backup first); never replaces an existing one.
set -euo pipefail

MODEL="jev-1.14.0"; CAP="0.01"; DRY=0
CFG_DIR="$HOME/.gemini/antigravity"; CFG="$CFG_DIR/mcp_config.json"
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --model) MODEL="$2"; shift ;;
    --cap) CAP="$2"; shift ;;
    --config) CFG="$2"; CFG_DIR="$(dirname "$2")"; shift ;;
    -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
  shift
done

say() { printf '%s\n' "$*"; }

# 1. jev CLI
if ! command -v jev >/dev/null 2>&1; then
  if [ "$DRY" -eq 1 ]; then say "DRY: jev not found; would offer: brew install shaharia-lab/tap/jev"; exit 0; fi
  if ! command -v brew >/dev/null 2>&1; then
    say "jev is not installed and Homebrew is missing. Install jev with:"
    say "  curl -fsSL https://raw.githubusercontent.com/shaharia-lab/jev-cli/main/install.sh | sh"
    say "then run this script again."; exit 1
  fi
  printf 'jev CLI not found. Install it with "brew install shaharia-lab/tap/jev"? [y/N] '
  read -r ans
  case "$ans" in y|Y|yes) brew install shaharia-lab/tap/jev ;; *) say "Not installed. Stopping."; exit 1 ;; esac
fi
JEV="$(command -v jev)"
say "jev: $JEV ($(jev version 2>/dev/null | head -1))"

# 2. API key (status only; the key is never printed)
if ! jev auth status --offline -o json 2>/dev/null | grep -q '"authenticated": *true'; then
  say "No TypeSafe API key configured for jev."
  say "Run this yourself and paste the key at its prompt (never in a chat):  jev auth login"
  say "Then run this script again."
  [ "$DRY" -eq 1 ] || exit 2
fi

# 3. Antigravity MCP config
if [ ! -d "$CFG_DIR" ]; then
  say "Antigravity config folder not found: $CFG_DIR"
  say "Open Antigravity once, or add the server by hand (README, 'Manual MCP setup')."; exit 1
fi
if [ "$DRY" -eq 0 ] && [ -f "$CFG" ]; then
  cp "$CFG" "$CFG.bak-$(date +%Y%m%d-%H%M%S)"
fi
python3 - "$CFG" "$JEV" "$MODEL" "$CAP" "$DRY" <<'PY'
import json, os, sys
cfg, jev, model, cap, dry = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] == "1"
data = {}
if os.path.exists(cfg) and os.path.getsize(cfg) > 0:
    with open(cfg, encoding="utf-8") as f:
        data = json.load(f)
servers = data.setdefault("mcpServers", {})
if "jev" in servers:
    print("SKIP: a 'jev' MCP server is already configured in", cfg); sys.exit(0)
servers["jev"] = {"command": jev, "args": ["mcp", "serve", "--model", model, "--max-cost-usd-per-call", cap]}
if dry:
    print("DRY: would add to", cfg); print(json.dumps({"jev": servers["jev"]}, indent=2)); sys.exit(0)
tmp = cfg + ".tmp"
with open(tmp, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2); f.write("\n")
os.replace(tmp, cfg)
print("ADDED 'jev' MCP server to", cfg)
PY

say "Next: restart Antigravity, open the MCP servers panel and check that 'jev' lists 6 tools (evaluate, noul, choice, score, validate, list_models)."
say "If the model is rejected, rerun with --model set to one name from the list_models tool (a pinned version, not jev-latest)."
