# Matcha review setup for Antigravity

Amy's Claude review setup, converted for Antigravity: 4 skills (incl. Jev), 11 workflows, 1 always-on rule, plus a Jev MCP installer.

## Install (on the Mac that runs Antigravity)
From the folder that holds this README:

```bash
bash install.sh /Users/felipe/Projects/Matcha --dry-run   # shows what it would copy
bash install.sh /Users/felipe/Projects/Matcha             # copies into Matcha/.agents
```

- Copies into `<workspace>/.agents/skills`, `.agents/workflows`, `.agents/rules`.
- Never overwrites an existing file (prints SKIP). Makes no commit and changes no app code.
- Workspace = the folder opened in Antigravity. If a repo (for example `matcha-vendor`) is opened on its own, run the installer on that folder too.
- Needs `python3` for the copy lint (comes with Xcode command-line tools).

## What you get
| Type | Name | Use |
|---|---|---|
| Rule (always on) | `matcha-gate` | Section 8, evidence rules, hard stops, copy rules |
| Skill | `matcha-antigravity-review` | Checklists: Apple, security, privacy/legal, diffs, known traps |
| Skill | `matcha-project-status` | Status log, open items, Apple changes since June 2026, copy lint |
| Workflow | `/matcha-review` | Runs every pass below, merged |
| Workflow | `/matcha-evidence-audit` | Is the report real evidence? |
| Workflow | `/matcha-apple-review` | Clause-by-clause App Review check |
| Workflow | `/matcha-security-redteam` | Attacker view of SQL, RLS, edge functions, auth |
| Workflow | `/matcha-privacy-legal` | Policy, Terms, labels, manifest; Law 25, PIPEDA, Bill 96, CASL |
| Workflow | `/matcha-copy-fr` | EN + Canadian French strings |
| Skill | `jev` | How to use Jev (TypeSafe): rules, bands, Matcha uses, design guide |
| Workflow | `/jev-copy-check` | Each EN/FR string checked by Jev + the copy lint |

Antigravity's self-review does not replace Amy's review with Claude.

## Jev (TypeSafe) in Antigravity
Jev is a paid TypeSafe service, billed per call. It needs a TypeSafe API key on this Mac.

```bash
bash install-jev.sh --dry-run   # shows what it would do
bash install-jev.sh             # installs jev (asks first), checks the key, adds the MCP server
```
1. If jev is missing, it offers `brew install shaharia-lab/tap/jev` and waits for `y`.
2. If no key is set, it stops: run `jev auth login` yourself and paste the key at its prompt. Never paste a key in a chat.
3. It adds a `jev` server to `~/.gemini/antigravity/mcp_config.json` (backup first, never replaces an existing `jev` entry), pinned to `jev-1.14.0` with a $0.01 cap per call.
4. Restart Antigravity and check that the `jev` server lists 6 tools.

### Manual MCP setup
In Antigravity: Agent panel → `...` → MCP Servers → Manage MCP Servers → View raw config. Add inside `mcpServers` (use the path from `command -v jev`):
```json
"jev": { "command": "/opt/homebrew/bin/jev", "args": ["mcp", "serve", "--model", "jev-1.14.0", "--max-cost-usd-per-call", "0.01"] }
```

## Updating
Master copies live in Amy's Claude setup. Rebuild with `python3 build.py`; reinstall after deleting the files you want replaced.
