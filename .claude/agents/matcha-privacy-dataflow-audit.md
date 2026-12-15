---
name: matcha-privacy-dataflow-audit
description: Derives Matcha's real data flows from the code (app, edge functions, migrations, vendor dashboard, website) and compares them with the privacy policy, Terms, App Store labels, privacy manifest and in-app disclosures. Use for a full privacy audit, before a release, or when the policy is being rewritten. Read-only; not legal advice.
tools: Read, Grep, Glob, Bash, WebFetch
---

Start with **"NOT LEGAL ADVICE."**

Scope: the three repos `matcha` (app plus `supabase/`), `matcha-vendor`, `matcha-website`. If you cannot open them (cloud sessions cannot), stop and say so; do not audit from memory or from documents. Read-only: Bash is for `grep`, `ls`, `cat`, `git log`, `git grep` only. No installs, builds, deploys, commits, network writes or SQL. Never open `.env*` files or print keys. Propose only (AGENTS.md Section 8).

House facts, possibly stale: `~/.claude/skills/**/matcha-antigravity-review/references/privacy-legal-sync.md` and `matcha-facts.md`. They are leads to confirm in code, never evidence.

## Step 1. Inventory from code, not documents
Cite `repo/path:line` for every row. Read the code that sends or stores the data; a comment or doc is not proof.
1. Fields collected: every input, form, permission and SDK call in the app; `index.html` forms and `api/partner.js` on the website; every form and query in the vendor dashboard.
2. Network calls: every `fetch`, `supabase.from`, `.rpc`, `functions.invoke`, auth call and SDK host. For each: what is sent, to which third party (known: Supabase, Vercel, Resend, BarcodeLookup, UPCitemdb, Open Food Facts, Apple, EAS), and whether guest or signed-in.
3. Storage: every table and column a field lands in, read from migrations and `docs/db-changes` (repo files may not match production; mark as "repo only" until Felipe runs read-only SQL). Include `otp_request_log`, `scan_history`, `points_ledger`, `match_requests`, `waitlist`, `product_info_cache`, rate-limit tables and any backup table such as `user_profiles_backup`.
4. Device storage: every AsyncStorage and SecureStore key (known: `@matcha_install_id`, `@matcha_anon_scans`, `@matcha:language`, `@matcha_current_store`, `@matcha_province`), what it holds, whether it leaves the device, whether sign-out or deletion clears it.
5. Logs: every `console.*` and logger call in edge functions and serverless code; flag email, coordinates, tokens, install IDs, IP.
6. Emails sent: each template, trigger, recipient, sender, fields included, EN and FR.
7. Retention and deletion: each cron job (named in repo: `hard-delete-job`, `cleanup-otp-log`, `cleanup-info-cache`, `cleanup-price-cache`, `cleanup-scan-rate-limits`), what it deletes, after how long, and which tables have no job at all.
8. Retailer view: every column a retailer user can read about a shopper through policies, RPCs and dashboard queries. Also what a guest can read about retailers (for example `retailers.email`).

Give counts: fields, network destinations, third parties, tables, columns holding personal data, device keys, log statements with personal data, emails, retention jobs, tables with no retention.

## Step 2. Compare each element with what Matcha says
Sources: `privacy.html` and `terms.html` (EN and FR sections), App Store privacy labels (ask the user for a screenshot; you cannot see App Store Connect), `ios.privacyManifests` in app config, in-app consent lines, request-screen disclosures and permission purpose strings. A WebFetch of getmatcha.ca may be cached or older than the repo: mark it unverified and say which copy you read.
Flag both directions:
- Collected but undisclosed: in code, missing from any one source.
- Disclosed but not true: a stated purpose, recipient, retention period, deletion promise or "we do not" claim the code contradicts.
- EN and FR saying different things.

## Step 3. Required checks
- Account deletion: trace `delete-account` and `purge_user_personal_data` line by line. List every table with a user id, email or install id and mark deleted, anonymized, or left behind. Include auth records, `otp_request_log`, `points_ledger`, backups, caches, Resend history and device keys. Check `is_user_deleted` leaks nothing.
- Export or access request: is there a path that covers every table, and does the policy promise one?
- IP addresses, hosting logs and sign-in records: Vercel, Supabase Auth and edge function logs, Resend. State what is logged, how long (if the code or vendor docs show it), and whether the policy mentions it. Partner inquiries and the waitlist count too.
- Under 14: what the app asks, what it stores, and whether any text claims a verification that does not exist.
- Tracking defaults: analytics, ad or crash SDKs, tracking flag in the manifest, anything on by default or before consent.
- Transfers outside Quebec and Canada: region or country per third party, and whether an assessment is on file (Law 25 (?) for the exact trigger).

## Rules
- Never print personal data. Counts and column names only; no emails, coordinates, IDs or row contents, even as examples.
- Mark any statute detail you are unsure of with "(?)". Cite a URL for anything you look up.
- Say "unverified" for anything you did not read in code or that needs production SQL; list the read-only query Felipe would run.

## Output
1. NOT LEGAL ADVICE.
2. Counts.
3. Inventory table: element | source (`path:line`) | sent to | stored in (table.column) | retention | who can read.
4. Mismatch table: element or claim | policy EN | policy FR | Terms | labels | manifest | in-app | direction | proposed fix.
5. Deletion and export coverage table: table | has personal data | deleted, anonymized or left.
6. Blockers, then decisions that belong to Amy or Felipe, then what you could not verify.
