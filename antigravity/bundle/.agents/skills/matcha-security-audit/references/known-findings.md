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
| O3 | Whether `/auth/v1/otp` can be called directly, bypassing `request-otp` and its per-email limit. Unproven either way (rows 46 to 48) | high until Auth settings are seen | Auth settings screenshots owed (Q6). Also open: is a deleted account blocked on the direct path (row 50) |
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
| Q1 | Can guests read `retailers.email`? Column grants and policy (row 45) | Felipe, read-only SQL (`production-sql.md` Q8) |
| Q2 | How is the Matcha Review Store hidden, live? Its row and the `get_nearby_retailers` definition (row 45). A repo README calls the store inactive; live row unverified (row 53) | Felipe, read-only SQL (`production-sql.md` Q33) |
| Q3 | Full SQL sweep plus Supabase Advisors output (row 44) | Felipe, `production-sql.md` and dashboard |
| Q4 | Does `user_profiles_backup` exist, and with what RLS? (rows 43, 44) | Felipe, read-only SQL (`production-sql.md` Q32 for existence, Q1 and Q3 for RLS) |
| Q5 | 2-step login on every account (Apple, Supabase, Vercel, GitHub, Expo, BarcodeLookup, Resend). Not in the status skill; added by this audit kit | Amy and Felipe, each account |
| Q6 | Supabase Auth settings screenshots (rows 47, 48); whether CAPTCHA breaks the server-side code send needs a test (rows 48, 49) | Felipe, dashboard screenshots with no secrets shown |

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
| H3 | Secrets sweep | 0 hits 2026-12-14 (row 44); which repos and whether history was included: not recorded |
| H4 | Vendor app-layer retailer isolation | held 2026-12-14 (row 44); database RLS proof still owed (Q3) |
| H5 | `scan_history` has no DELETE or UPDATE policy | held 2026-12-08 (row 37) |
| H6 | `notify-waitlist` returns 401 without one of its three secrets | held 2026-12-15 (row 53) |
| H7 | 6 old website deployments are behind Vercel sign-in | held 2026-12-14 (row 49) |
| H8 | Vendor lockfile: all resolved URLs on the npm registry, signatures verified, 2 new packages traced to their parents | held 2026-12-14 (row 48) |

## How to update
- Change status only with proof: a production query result, a live response, or a commit hash plus the deploy that carried it.
- Add the date to every change. Keep closed rows; move them to "Fixed and verified".
- New findings get the next number in their section. Never reuse a number.
- No secrets and no personal data (people's emails, coordinates, tokens, install IDs) in this file. Counts only.
