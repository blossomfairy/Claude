---
name: matcha-security-audit
description: "Runs a full security and privacy audit of Matcha (iOS app, Supabase, vendor dashboard, website). Use for 'how safe are we', 'can we get hacked', a security or privacy audit, before a release, and after any change to SQL, edge functions, auth, the vendor dashboard or the website. Orchestrates the four matcha audit agents, then a read-only production SQL pack that Felipe runs. Read-only; proposes only."
---

# Matcha security audit

Answers "how safe are we" with evidence, not reassurance. Start from `references/known-findings.md` (re-test, do not rediscover) and `references/attack-surface.md` (what must be covered).

## Rules
- Read-only. Propose only (AGENTS.md Section 8): nothing is applied, committed, pushed, deployed, built or run as write SQL without Amy's or Felipe's approval.
- Never ask for, type, print or store passwords or keys. Report a secret as file:line plus its type, value redacted.
- Counts, not personal data. No emails, coordinates, tokens or install IDs in a report.
- Local files are not production. A migration file proves intent only. Production database facts come only from Felipe running read-only SQL in the Supabase SQL Editor.
- Probe only Matcha's own surfaces, with single harmless GET or HEAD requests. No floods, no guessing passwords or codes, no test rows in production. Any request that would send an email or text, use a paid quota, submit a form or sign in needs Amy's or Felipe's approval first.
- A claim without file:line, raw output or a query result is "unverified".

## Order
| Step | Who | What it produces |
|---|---|---|
| 1. Surface map | this skill, `references/attack-surface.md` | every entry point listed with counts; gaps marked "confirm in code" |
| 2. Code | `matcha-code-security-audit` | line-by-line read of every entry point, input traced to storage, calls, logs, replies |
| 3. Privacy | `matcha-privacy-dataflow-audit` | real data flows vs privacy policy, Terms, App Store labels, manifest, in-app text |
| 4. Supply chain | `matcha-supply-chain-secrets` | secrets in tree and history, packages, what a CLI deploy uploads, 2-step login list |
| 5. Live probe | `matcha-live-probe` | what a stranger sees: exposed files, headers, /api paths, DNS email records |
| 6. Production SQL pack | Felipe, Supabase SQL Editor | read-only queries: RLS per table, `pg_policies`, grants, `pg_get_functiondef`, cron jobs, storage, plus Advisors output |

Steps 2 to 4 need the repos, so they run where the code is (Antigravity on Felipe's Mac). Step 5 needs no repo access, so it can run from a cloud session if that session's network allows the Matcha hosts. Step 6 is written from what steps 1 to 5 could not prove; every query is SELECT only and returns counts or definitions, not rows of personal data.

## When to run each agent alone
- New or changed edge function, SQL function, policy, server action or API route: `matcha-code-security-audit`.
- A change collects, sends, stores or shows data, or the policy is being edited: `matcha-privacy-dataflow-audit`.
- Before any deploy, build, dependency change or new third-party account: `matcha-supply-chain-secrets`.
- After a website or vendor deploy: `matcha-live-probe`.
- A single proposal from Antigravity: use `matcha-security-redteam` and `matcha-privacy-legal` instead of the full audit.

## Severity
- **Critical**: anyone on the internet can read or change other people's data, or spend Matcha's money. Fix before anything else ships.
- **High**: a signed-in shopper or retailer can reach data or actions that are not theirs, or a stranger can flood email, drain a quota or take a feature offline. Fix before the next release.
- **Medium**: a missing layer that needs another failure to matter (no MFA, no per-IP limit, weak headers, replies that tell accounts apart). Schedule it.
- **Low**: hygiene with no direct path to harm. Batch it.
Rate by what was proven. If the exploit is unproven, say so and give the severity it would have.

## Report format
1. One line: date, commits read per repo, what was and was not covered.
2. Findings table: # | severity | finding | file:line | exploit (one line) | cost (data, money, quota) | fix | proof to demand | status (new / still open / fixed and verified / fixed unverified / decision pending).
3. Coverage line: entry points read out of entry points listed, per layer of `attack-surface.md`. Name every item not read.
4. Re-test results for each open row in `known-findings.md`.
5. Production SQL pack for Felipe (step 6), numbered.
6. Decisions for Amy: each with options and the cost of waiting.
7. Could not verify.

After the audit, propose the updated `known-findings.md` rows and a timeline row for `matcha-project-status`.

## Honest limits
- Cloud sessions cannot open the Matcha repos. Code reading happens where the code is; a cloud session can only review what is pasted, with file:line and raw output.
- Nothing here proves the app cannot be hacked. It shows which doors were checked and which were not.
- Agents read code and make safe requests. They do not attack the live system.
- The next level is an outside penetration test. When to buy one is Amy's decision.
- Not legal advice. The privacy step finds mismatches; a lawyer decides what the law requires.
