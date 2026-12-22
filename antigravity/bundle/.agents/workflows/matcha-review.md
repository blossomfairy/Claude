---
description: Full Matcha self-review of a proposal or report before it goes to Amy (evidence, Apple, security, privacy/legal, EN/FR copy). Report only.
---

Report only. Do not edit files, commit, push, build, deploy or run write SQL.

1. Read the skill `matcha-antigravity-review`: its SKILL.md and every file in its `references/` folder. Read `matcha-project-status` for open items.
2. Enumerate everything in scope with counts: files, functions, SQL objects, string keys, config keys, data fields, claims.
3. Run each pass on the same material, in this order, and keep each pass's table:
   - `/matcha-evidence-audit`
   - `/matcha-apple-review` (only if the change touches anything user-facing, data, permissions, login, prices or metadata)
   - `/matcha-security-redteam` (only for SQL, edge functions, auth, config or the vendor dashboard)
   - `/matcha-privacy-legal` (only if data is collected, sent, stored, shown or exposed, or a claim changes)
   - `/matcha-copy-fr` (only if any user-facing string changes)
4. Run `node scripts/audit/run-all.mjs` and `npx tsc --noEmit` in each affected repo and paste the raw output.
5. Output, in this order:
   - Verdict table: # | claim | verdict (✅ / ⚠️ / ❌) | why | fix. Nothing is ✅ without evidence.
   - New risks not in the original request.
   - Coverage line: "Reviewed X of Y. Not reviewed: ..." with reasons.
   - Decisions that belong to Amy or Felipe, each with its trade-off.
