---
name: matcha-security-audit
description: "Runs a full security and privacy audit of Matcha (iOS app, Supabase, vendor dashboard, website). Use for 'how safe are we', 'can we get hacked', a security or privacy audit, before a release, and after any change to SQL, edge functions, auth, the vendor dashboard or the website. Orchestrates the four matcha audit agents, then a read-only production SQL pack that Felipe runs. Read-only; proposes only."
---

# Matcha security audit

Answers "how safe are we" with evidence, not reassurance.

## Reference files
| File | Used when |
|---|---|
| [references/known-findings.md](references/known-findings.md) | First, every run. The dated ledger of findings and statuses: re-test each row, do not rediscover. |
| [references/attack-surface.md](references/attack-surface.md) | Step 1 and the coverage line. The list, by layer, of what must be covered. |
| [references/checklists.md](references/checklists.md) | Steps 2 to 4. The per-layer checks to mark PASS, FAIL or UNVERIFIED while reading code. |
| [references/production-sql.md](references/production-sql.md) | Step 6. The numbered read-only queries (Q1 to Q42) Felipe runs, and the dashboard readings SQL cannot show. |

Agents read these at `.claude/skills/matcha-security-audit/references/<file>`. All four are snapshots: where the code or production differs, report the difference.

## Rules
- Read-only. Propose only (AGENTS.md Section 8): nothing is applied, committed, pushed, deployed, built or run as write SQL without Amy's or Felipe's approval.
- Never ask for, type, print or store passwords or keys. Report a secret as file:line plus its type, value redacted.
- Counts, not personal data. No emails, coordinates, tokens or install IDs in a report.
- Local files are not production. A migration file proves intent only. Production database facts come only from Felipe running read-only SQL in the Supabase SQL Editor.
- Live testing: only `matcha-live-probe` sends requests to live hosts, and only within the limits in its file. Every other agent sends none. One exception: `matcha-supply-chain-secrets` runs npm registry lookups, which send package names and versions to the npm registry.
- No floods, no guessing passwords or codes, no sign-in attempts, no test rows in production. A test that would send an email or text, use a paid quota or submit a form is proposed to Amy or Felipe, not run by an agent.
- A claim without file:line, raw output or a query result is "unverified".

## Order
| Step | Who | What it produces |
|---|---|---|
| 1. Surface map | this skill, with `references/attack-surface.md` | every entry point listed with counts; gaps marked "confirm in code" |
| 2. Code | `matcha-code-security-audit` | line-by-line read of every entry point, input traced to storage, calls, logs, replies |
| 3. Privacy | `matcha-privacy-dataflow-audit` | real data flows vs privacy policy, Terms, App Store labels, manifest, in-app text |
| 4. Supply chain | `matcha-supply-chain-secrets` | secrets in tree and history, packages, what a CLI deploy uploads, 2-step login list |
| 5. Live probe | `matcha-live-probe` | what a stranger sees: exposed files, headers, /api paths, DNS email records |
| 6. Production SQL pack | Felipe, Supabase SQL Editor, with `references/production-sql.md` | results of the numbered queries (RLS, policies, grants, functions, triggers, cron jobs, storage), plus the dashboard readings listed at the end of that file |

Steps 2 to 4 need the repos, so they run where the code is (Antigravity on Felipe's Mac). Step 5 needs no repo access, so it can run from a cloud session if that session's network allows the Matcha hosts. For step 6, pick the Q numbers in `references/production-sql.md` that answer what steps 1 to 5 could not prove, and hand Felipe that list; he runs them and pastes the results. Do not write new SQL when a query in the pack covers the question. Every query is SELECT only and returns counts, names or definitions, not rows of personal data.

## How to run
- **Antigravity on Felipe's Mac** (the repos are there): run the workflows `/matcha-code-security-audit`, `/matcha-privacy-dataflow-audit`, `/matcha-supply-chain-secrets`, then `/matcha-live-probe`. Paste each report back, with file:line and raw output, for merging into the report format below.
- **Claude Code**: start the agents `matcha-code-security-audit`, `matcha-privacy-dataflow-audit`, `matcha-supply-chain-secrets` and `matcha-live-probe`. From a cloud session only `matcha-live-probe` can do real work; the other three report "repos not reachable" unless code is pasted.
- Either way, finish with step 6: Felipe runs the chosen queries in the Supabase SQL Editor.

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
5. Production SQL for Felipe (step 6): the Q numbers from `references/production-sql.md`, plus any extra SELECT-only query the pack lacks.
6. Decisions for Amy: each with options and the cost of waiting.
7. Could not verify.

After the audit, propose the updated `references/known-findings.md` rows and a timeline row for `matcha-project-status`.

## Honest limits
- Cloud sessions cannot open the Matcha repos. Code reading happens where the code is; a cloud session can only review what is pasted, with file:line and raw output.
- Nothing here proves the app cannot be hacked. It shows which doors were checked and which were not.
- Agents read code. Only `matcha-live-probe` sends requests to live hosts, and those are light (the npm registry lookups in `matcha-supply-chain-secrets` aside). Nobody attacks the live system.
- The next level is an outside penetration test. When to buy one is Amy's decision.
- Not legal advice. The privacy step finds mismatches; a lawyer decides what the law requires.
