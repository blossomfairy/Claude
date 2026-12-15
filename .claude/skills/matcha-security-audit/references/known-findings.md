# Matcha known findings ledger

As of 2026-12-15. A dated log, not live truth. Every audit starts here: re-test each row, then update its status and date. Do not rediscover, and do not close a row without proof.

Status values:
- **open**: confirmed or credible, no fix in place.
- **fixed and verified**: fix is live and a production query or live request proved it.
- **fixed unverified**: fix exists (often a local commit) but is not deployed or not proven live.
- **decision pending**: waits on Amy or Felipe.
- **unverified**: a question nobody has answered with evidence yet.

Source: the `matcha-project-status` skill, timeline rows 37 to 53 and its Decisions table. "Row N" below means that timeline row. Severity is this ledger's working rating, not from the status skill; re-rate when the exploit is proven or ruled out. "Confirm in code" marks a detail the status skill does not record.

## Fixed and verified
| # | Finding | Proof | Left over |
|---|---|---|---|
| F1 | `public.waitlist` had a guest INSERT policy and grant, and a trigger that called `notify-waitlist` on each insert (rows 49, 51) | 2026-12-15, Felipe SQL after the disable SQL ran: 0 policies, 0 triggers, 0 grants to anon, authenticated or PUBLIC (row 52) | 4 rows remain; keeping or deleting them is Amy's decision (see D3) |

## Fixed, not yet deployed (fixed unverified)
| # | Finding | Severity | Fix state | To close |
|---|---|---|---|---|
| U1 | matcha-vendor on Next.js 16.2.6, flagged critical by `npm audit` on 2026-12-14 (row 44). Which advisories: confirm with `npm audit` | critical | upgrade to 16.5.1 committed locally (8f56820, audit 0 vulnerabilities, build passed), not pushed or deployed (row 46) | preview deploy, test, production deploy, then confirm the live version |
| U2 | No CSP, frame, nosniff or referrer headers on the vendor dashboard or getmatcha.ca (row 44); the live website sent HSTS only on 2026-12-14 (row 47) | medium | headers plus report-only CSP committed locally: vendor fedf374 (row 46), website 9be031d (row 48). Not deployed | deploy, then read live response headers |
| U3 | A CLI deploy uploads untracked files (rows 46, 47) | medium | website: allow-list `.vercelignore` committed locally (c0dfdb2), but the file was edited again after the commit and the edit is unexplained. Vendor: `.vercelignore` committed locally (c5be478). Both row 49 | show the website file and commit it, deploy each from a clean tree, re-probe |

## Open
| # | Finding | Severity | Notes |
|---|---|---|---|
| O1 | `getmatcha.ca/waitlist-setup.sql` is publicly downloadable (200 on 2026-12-14, row 48) | low | table setup only, no keys; stays public until the next website deploy (row 49, U3) |
| O2 | Partner form `api/partner.js` has no sending cap, and its timing check passes when the timing field is omitted (row 48). The check's threshold: confirm in code | high | flood of email to the fixed recipient mailbox; Turnstile plan accepted in principle (row 49, see D1) |
| O3 | Whether `/auth/v1/otp` can be called directly, bypassing `request-otp` and its per-email limit. Unproven either way (rows 46 to 48) | high until Auth settings are seen | Auth settings screenshots owed (A6). Also open: is a deleted account blocked on the direct path (row 50) |
| O4 | `request-otp` rate-limited and deleted-account replies carry a message the normal reply lacks (row 49) | medium | identical-reply diff accepted as a file, not applied; open: does the normal branch return an error when Auth fails (row 50) |
| O5 | `request-otp` limits per email only (3 per 15 minutes), no per-IP limit (rows 44, 49). What `lookup-product` counts on: confirm in code | medium | per-IP limit not approved: the first `x-forwarded-for` value is caller-controlled and a header that cannot be forged is unproven (rows 45 to 47) |
| O6 | Vendor dashboard has no MFA (row 44) | medium | needed before the first real retailer; the first MFA policy draft was rejected (row 46) |
| O7 | privacy.html does not mention IP addresses or hosting logs (row 46) or the partner form, and lists Resend only for sign-in codes (row 47) | medium | the IP and hosting-log gap goes to the lawyer packet (row 46); the partner form and Resend lines are not yet assigned |
| O8 | DMARC for getmatcha.ca is p=none, with reports going to an address that has no mailbox; no apex SPF; DKIM present (row 49) | low | moving reports to a kidvy.com mailbox, with its authorization record, is OK for Amy or Felipe to apply in DNS; not recorded as applied (row 50) |
| O9 | App dependency advisories. Two counts on record, both dated 2026-12-14: row 44 says 3 critical and 16 high, transitive; row 45, the later review, says 5 high in the shipped tree and 14 build-only. The status skill does not reconcile them, so re-run `npm audit` and report today's split | medium | row 45 plan: shipped-tree fix in 1.0.4 after 1.0.3 is live; build-only with the Expo upgrade |
| O10 | `notify-waitlist` accepts any one of three secrets (row 53). Which three, whether one is the service_role key, and whether `notify-retailer` does the same: confirm in code | medium if a broad key is accepted | one dedicated secret per function is the target |
| O11 | `submit_shopper_reply` hardening queued: reject blank reply, owner check inside the UPDATE (row 44) | low | current function is signed-in only with an owner check (H2) |

## Unverified (questions owed an answer)
| # | Question | Who can answer |
|---|---|---|
| A1 | Can guests read `retailers.email`? Column grants and policy (row 45) | Felipe, read-only SQL (`production-sql.md` Q8) |
| A2 | How is the Matcha Review Store hidden, live? Its row and the `get_nearby_retailers` definition (row 45). A repo README calls the store inactive; live row unverified (row 53) | Felipe, read-only SQL (`production-sql.md` Q33) |
| A3 | Full SQL sweep plus Supabase Advisors output (row 44) | Felipe, `production-sql.md` and dashboard |
| A4 | Does `user_profiles_backup` exist, and with what RLS? (rows 43, 44) | Felipe, read-only SQL (`production-sql.md` Q32 for existence, Q1 and Q3 for RLS) |
| A5 | 2-step login on every account (Apple, Supabase, Vercel, GitHub, Expo, BarcodeLookup, Resend). Not in the status skill; added by this audit kit | Amy and Felipe, each account |
| A6 | Supabase Auth settings screenshots (rows 47, 48); whether CAPTCHA breaks the server-side code send needs a test (rows 48, 49) | Felipe, dashboard screenshots with no secrets shown |

IDs here are A1 to A6 (renamed from Q1 to Q6 on 2026-12-15 so they do not clash with the SQL pack's Q numbers).

## Decisions
| # | Decision | Owner | State |
|---|---|---|---|
| D1 | Turnstile on the partner form, verified server-side; needs an Amy or Felipe account and a privacy policy line (row 49) | Amy | accepted in principle 2026-12-14, not built |
| D2 | Website French keeps "Scannez"; app French uses "numériser" | Amy and Felipe | decided 2026-12-14 (Decisions table); do not flag as a mismatch |
| D3 | Keep or delete the 4 stored waitlist rows; `notify-waitlist` and `invoke_webhook_notify_waitlist()` stay until then (rows 52, 53) | Amy | pending |

## Checked and held (re-test, do not assume)
| # | Check | Result on record |
|---|---|---|
| H1 | `increment_api_usage` not executable by anon or authenticated | held 2026-12-14 (row 44) |
| H2 | `submit_shopper_reply` signed-in only, with owner check | held 2026-12-14 (row 44) |
| H3 | Secrets sweep | WRONG. 0 hits recorded 2026-12-14 (row 44), scope never recorded. On 2026-12-15 a code audit reported a third-party client secret in the app repo and its git history, plus two keys in folders beside the repos (N1 to N3) |
| H4 | Vendor app-layer retailer isolation | held 2026-12-14 (row 44); database RLS proof still owed (A3) |
| H5 | `scan_history` has no DELETE or UPDATE policy | held 2026-12-08 (row 37) |
| H6 | `notify-waitlist` returns 401 without one of its three secrets | held 2026-12-15 (row 53) |
| H7 | 6 old website deployments are behind Vercel sign-in | held 2026-12-14 (row 49) |
| H8 | Vendor lockfile: all resolved URLs on the npm registry, signatures verified, 2 new packages traced to their parents | held 2026-12-14 (row 48) |

## How to update
- Change status only with proof: a production query result, a live response, or a commit hash plus the deploy that carried it.
- Add the date to every change. Keep closed rows; move them to "Fixed and verified".
- New findings get the next number in their section. Never reuse a number.
- No secrets and no personal data (people's emails, coordinates, tokens, install IDs) in this file. Counts only.

## Reported 2026-12-15 by the first code audit (Felipe's Claude), not yet proven
Source: one audit report with file and line references but no quoted code. A four-lens review rated every item plausible or unproven. No key was tested and no exploit was run. Do not repeat key values anywhere.

| # | Reported finding | Reported severity | State |
|---|---|---|---|
| N1 | Supabase service_role key in plain text in two local SQL files in a folder beside the repos; not in git history | critical | plausible. Per Supabase docs (checked 2026-12-15) the legacy admin key cannot be retired alone: retiring it turns off the legacy public key too, which the live app carries. Needs a publishable key in an app release first. Q43 checks whether the key is typed into production triggers. Presence confirmed by a second, independent scan (Antigravity, 2026-12-15, same files and lines); validity still untested |
| N2 | Resend key in 6 local HTML files beside the repos | high | plausible. Permission level (full or sending only), last use and every consumer unknown. Replace only after every consumer has the new key. Presence confirmed by a second, independent scan (Antigravity, 2026-12-15, same files and lines); validity still untested |
| N3 | Third-party (Kroger) client secret hardcoded in the app repo and git history | high | plausible. Reported unused; import search and repo visibility owed. Revoke at the provider. Antigravity's first scan (stopped early, git history not yet scanned) did not report it: its patterns may miss generic client secrets |
| N4 | Retailers can update any column of their own match requests | high before retailers | unproven: source is a schema dump dated 2026-10-17. Needs Q3, Q5, Q6, Q7, Q17 2026-12-15: both agents report the retailer UPDATE policy has no column limit (repo only); Felipe's Claude reproduced locally that a retailer can null `user_id`, so a later account deletion misses the row. Live policy and grants owed. |
| N5 | Unchecked redirect in the vendor auth confirm route | medium | plausible, local branch only |
| N6 | lookup-product limits can be outrun by parallel calls; barcode not validated | high | plausible, unproven; checker confidence 0.49 to 0.61. Needs quoted lines and Q14 for increment_api_usage |
| N7 | App sign-in link handler can sign a victim into an attacker's account | medium | plausible. Whether it is in the shipped build: owed |
| N8 | create_match_request limits can be outrun; NULL price may pass | medium | unproven: source is an old SQL file. Needs Q14 and Q2 |
| N9 | Direct inserts into scan_history earn points without limit | medium | unproven: stale dump. The live 1.0.0 app inserts from the device, so do not drop the INSERT policy before old builds retire |
| N10 | App session kept in unencrypted device storage | low | plausible. A move to secure storage needs a migration or every user is signed out |
| N11 | Privacy policy gaps: stores as recipients and the shopper id they see; "all identifiers removed" after deletion; under-14 consent promised with no step in the app; website data (partner form, hosting, IP, fonts); export misses feedback; guest scans kept up to about 48 hours against a stated 24 | n/a | first gap confirmed against the live EN and FR page on 2026-12-15; the rest plausible. Lawyer packet. Not legal advice |
| N12 | `delete-account` may reject every signed-in caller: it calls getUser() with no token on supabase-js 2.39.0, whose auth dependency is a caret range | high | CONFIRMED LIVE 2026-12-15: Amy tried Delete Account in the App Store build (v1.0) and got "Failed to delete account". Cause not yet proven (function log entry owed). Checked against npm sources 2026-12-15: auth library 2.63.1 and 2.64.1 or later return a missing-session error without contacting the server unless supabase-js is 2.43.0 or later. The version is frozen at the last deploy. `lookup-product` (2.42.0, exact pin to an unaffected version) is NOT counter-evidence. Settle with: `deno.lock` or import line, function deploy date, any 200 in the function logs since that deploy. Fix: pass the token to getUser(), a function deploy that needs no app release Fix proposed and reviewed 2026-12-15 (pin 2.103.0 + `getUser(token)`): library facts confirmed from npm; deploy waits for proof the function ran (not a platform 401), the full function, purge grants and the foreign keys to `auth.users`. Not deployed. Log read 2026-12-15: 11 POST calls, all 401, no 500, function booted. Deploy still waits for purge privileges, foreign keys and live-file hash. FIX DEPLOYED 2026-12-15 15:38 EST (commit 2c0efaf; run by Felipe's Claude, not Felipe). End-to-end proof (Stage A) still owed. 2026-12-15 16:24-16:28 EST: five in-app delete calls returned 200 for three accounts (reported, not shown); one was probably a real user's old account. Stage A script still NOT run: cross-account, direct purge and old-token checks owed; audit-log residue unchecked. App sends the delete call twice (later fix). |
| N13 | getmatcha.ca was deployed 2026-12-15 about 19:07 UTC outside the review flow; headers branch content not live | medium | deployer and source folder unknown. `Docs/Website` is an old copy linked to the same Vercel project |
| N14 | Barcode is put unencoded into three outside lookup URLs with no timeout; `delete-account` returns raw database error text; GitHub Actions pinned by tag; no CAA record | medium to low | reported by Antigravity with quoted lines; local code only |
| N15 | The Drive folder holding copies of the Resend and Kroger keys is editable by 4 accounts, no public link (checked 2026-12-15, sharing only) | n/a | Amy decides who keeps access; copies are removed after the keys are replaced |

Also reported: O1, O2, O4 to O8, O10 and O11 still open in local code; O10 applies to both email functions; O9's two counts describe the same 19 packages, with the shipped-app high count still not exact.
