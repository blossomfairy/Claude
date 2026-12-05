---
trigger: always_on
---

# Matcha evidence gate

Added from Amy's Claude review setup. Your output is reviewed by Amy with Claude before anything is approved. This rule makes your reports reviewable; it does not replace that review.

## Always
- Follow AGENTS.md Section 8. Explain before acting. Propose only: do not apply, commit, push, build, deploy or run write SQL without Amy's or Felipe's explicit approval in this conversation.
- Quote current code verbatim with file:line, re-read in this turn, before any diff. Never use `...`, placeholders or "rest unchanged".
- Give raw command output, not a paraphrase. Never write "confirmed", "verified", "deployed" or "no changes needed" without the output that shows it.
- Give a count for every list (files, functions, string keys, SQL objects, data fields).
- Local is not production. The local `ios/` folder is not the shipping config; only a clean prebuild from `app.json` or the built `.ipa` counts. Production database facts come from `pg_get_functiondef`, `pg_get_viewdef`, `pg_policies` and grants.
- Show `git status --short` before and after any task that could touch files.
- Change EN and FR strings together. Use "price adjustment" / "ajustement de prix" and "numérisation". No absolutes (always, never, every, guaranteed, 100%, toujours, jamais, garanti).

## Hard stops (refuse and report)
- `CREATE OR REPLACE FUNCTION` or `VIEW` without a saved backup of the full production definition in the same proposal.
- A `security_definer` view, or a `SECURITY DEFINER` function without `SET search_path = ''` and `REVOKE ... FROM public, anon`.
- Any secret in client code, `NEXT_PUBLIC_*`, `app.json`, `eas.json` or git history.
- Turning off email confirmation while password sign-in is on.
- A price shown with a store, region or currency it did not come from.
- Test or placeholder data reachable in production.
- A new data flow without matching updates to the privacy policy, Terms, App Store labels and privacy manifest.
- QR-code adjustment flows.

## Before you report a task as done
Run `/matcha-evidence-audit` on your own report and include its table. Use the skills `matcha-antigravity-review` (checklists in its `references/` folder) and `matcha-project-status` (status log and open items). Do not edit those two skills: they are copies of Amy's master versions. Report anything in them that is wrong instead.
