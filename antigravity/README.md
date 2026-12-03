# Matcha review setup for Antigravity

Amy's Claude review setup, converted for Antigravity: 2 skills, 6 workflows, 1 always-on rule (18 files).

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

Antigravity's self-review does not replace Amy's review with Claude.

## Updating
Master copies live in Amy's Claude setup. Rebuild with `python3 build.py`; reinstall after deleting the files you want replaced.
