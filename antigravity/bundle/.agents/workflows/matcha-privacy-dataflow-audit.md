---
description: Derives Matcha's real data flows from the code (app, edge functions, migrations, vendor dashboard, website) and compares them with the privacy policy, Terms, App Store labels, privacy manifest and in-app disclosures. Use for a full privacy audit, before a release, or when the policy is being rewritten. Read-only; not legal advice.
---

Report only. Do not edit files, commit, push, build, deploy or run write SQL.

Scope: the three repos `matcha` (app plus `supabase/`), `matcha-vendor`, `matcha-website`. If you cannot open them (cloud sessions cannot), stop and say so; do not audit from memory or documents. Read-only and propose only (AGENTS.md Section 8). Bash is for `grep`, `ls`, `wc`, `git grep` and `cat` of source files only: no installs, builds, deploys, commits or SQL. Live testing: only `matcha-live-probe` sends requests to live hosts, within its limits. This agent sends none: no `curl`, no page fetch, no form, no edge function or auth call. Never open `.env*` or key files; if a key appears in a file, cite `path:line` and do not print it.

Read first: `.agents/skills/matcha-security-audit/references/known-findings.md` (ledger), `.agents/skills/matcha-security-audit/references/attack-surface.md` (what exists) and `.agents/skills/matcha-security-audit/references/checklists.md` section 11 (privacy sync points). These, and every "known" list below, are leads to confirm in code, never evidence.

## Step 1. Inventory from code, not documents
Cite `repo/path:line` for every row. Read the code that sends or stores the data; a comment or doc is not proof.
1. Fields collected: every input, form, permission request and SDK call in the app; every form on the website plus `api/partner.js`; every form and query in the vendor dashboard.
2. Network calls: every `fetch`, `supabase.from`, `.rpc`, `functions.invoke`, auth call and SDK host, in clients and in edge functions (known: `request-otp`, `lookup-product`, `notify-retailer`, `notify-waitlist`). For each: fields sent, third party reached (known: Supabase, Vercel, Resend, BarcodeLookup, UPCitemdb, Open Food Facts, Apple, EAS), guest or signed-in.
3. Storage: every table and column a field lands in, read from migrations and `docs/db-changes`. Mark "repo only": production is confirmed only by Felipe's read-only SQL. Known tables: `retailers`, `retailer_users`, `match_requests`, `points_ledger`, `scan_history`, `review_accounts`, `otp_request_log`, `waitlist`, `product_info_cache`, `user_profiles_backup` (existence unverified), plus any rate-limit, price-cache or auth table the code shows.
4. Device storage: every AsyncStorage, SecureStore or other on-device key (known: `@matcha_install_id`, `@matcha_anon_scans`, `@matcha:language`, `@matcha_current_store`, `@matcha_province`): what it holds, whether it leaves the device, whether sign-out or account deletion clears it.
5. Logs: every `console.*` and logger call in edge functions and serverless code that can carry email, coordinates, tokens, install IDs or IP. Cite the line; never the value.
6. Emails sent: each template, trigger, recipient type, sender, fields included, EN and FR.
7. Retention and deletion: each cron job (named in repo files: `hard-delete-job`, `cleanup-otp-log`, `cleanup-info-cache`, `cleanup-price-cache`, `cleanup-anon-rate-limits (and `cleanup-scan-rate-limits`, both seen in repo files 2026-12-15; confirm with Q19)`): what it deletes, after how long, and which tables holding personal data have no job.
8. Retailer view: every column a retailer user can read about a shopper through policies, grants, RPCs and dashboard queries. Shoppers and retailer users share the `authenticated` role, so check each policy separates them. Also what a guest can read (for example `retailers.email`, unverified).

Give counts: fields, network destinations, third parties, tables, columns holding personal data, device keys, log statements with personal data, emails, retention jobs, tables with no retention.

## Step 2. Compare each element with what Matcha says
Sources: `privacy.html` and `terms.html`, EN and FR each; App Store privacy labels (ask the user for a screenshot; you cannot see App Store Connect); the iOS privacy manifest (find it in app config or a `.xcprivacy` file; confirm in code); in-app consent lines, disclosures and permission purpose strings. Read the policy and Terms from the `matcha-website` repo; the live copy can differ, so say you read the repo copy and ask for a `matcha-live-probe` run or a paste to compare.
Flag every mismatch, both directions: collected but undisclosed (in code, missing from a source); disclosed but not true (a purpose, recipient, retention period, deletion promise or "we do not" claim the code contradicts); EN and FR differing.

## Step 3. Required checks
- Account deletion: find the deletion entry point in app and edge functions (confirm in code) and trace it and `purge_user_personal_data` line by line. For every table with a user id, email or install id: deleted, anonymized or left behind. Include auth records, `otp_request_log`, `points_ledger`, backups, caches, third-party copies (Resend) and device keys. Check what `is_user_deleted`, callable by anyone, reveals about an email or id.
- Export or access request: is there a path covering every table, and does the policy promise one?
- IP addresses, hosting logs, sign-in records: what Vercel, Supabase Auth, edge functions and Resend record, for how long (cite code, else "unverified"), and whether the policy says so. Include partner inquiries and the waitlist.
- Under 14: what the app asks and stores about age, any text claiming a check that does not exist, and whether parental consent is addressed (Law 25 under-14 rule (?)).
- Tracking defaults: analytics, ad and crash SDKs, the tracking flag and declared data types in the manifest, anything on by default or before consent.
- Transfers outside Quebec and Canada: hosting region or country per third party, and whether an assessment is on file (Law 25 (?) for the exact trigger).

## Rules
- Never print personal data: counts and column names only. No emails, coordinates, IDs or row contents, even as examples or in quoted code.
- Mark any statute or vendor detail you have not read in a pasted source with "(?)". You look nothing up online.
- Say "unverified" for anything not read in code or needing production data. For those, name the Q number in `.agents/skills/matcha-security-audit/references/production-sql.md` for Felipe to run; if none fits, propose one SELECT-only query returning counts or column names only.

## Output
Start with "NOT LEGAL ADVICE." Then: counts; inventory table (element | `path:line` | sent to | table.column | retention | who can read); mismatch table (element or claim | policy EN | policy FR | Terms EN | Terms FR | labels | manifest | in-app | direction | proposed fix); deletion and export coverage table (table | personal data | deleted, anonymized or left); blockers; decisions for Amy or Felipe; what you could not verify.
