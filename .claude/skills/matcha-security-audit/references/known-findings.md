# Matcha known findings ledger

As of 2026-12-15. A dated log, not live truth. Every audit starts here: re-test each row, then update its status and date. Do not rediscover, and do not close a row without proof.

Status values:
- **open**: confirmed or credible, no fix in place.
- **fixed and verified**: fix is live and a production query or live request proved it.
- **fixed unverified**: fix exists (often a local commit) but is not deployed or not proven live.
- **decision pending**: waits on Amy or Felipe.
- **unverified**: a question nobody has answered with evidence yet.

Source: `matcha-project-status` timeline, rows up to 53. Severity is a working rating; re-rate when the exploit is proven or ruled out.

## Fixed and verified
| # | Finding | Proof | Left over |
|---|---|---|---|
| F1 | `public.waitlist` accepted guest inserts, and each insert emailed info@kidvy.com | 2026-12-15, Felipe SQL: 0 policies, 0 triggers, 0 grants to anon, authenticated or PUBLIC | 4 rows remain; retention is Amy's decision (see D3) |

## Fixed, not yet deployed (fixed unverified)
| # | Finding | Severity | Fix state | To close |
|---|---|---|---|---|
| U1 | matcha-vendor on Next.js 16.2.6 with critical advisories, including a middleware bypass | critical | upgrade to 16.5.1 committed locally | preview deploy, test, production deploy, then confirm the live version |
| U2 | No security headers on the vendor dashboard or getmatcha.ca (live website sent HSTS only) | medium | headers plus report-only CSP committed locally for both | deploy, then read live response headers |
| U3 | Website CLI deploy would upload untracked files | medium | allow-list `.vercelignore` committed locally | show the file as committed, deploy from a clean tree, re-probe |

## Open
| # | Finding | Severity | Notes |
|---|---|---|---|
| O1 | `getmatcha.ca/waitlist-setup.sql` is publicly downloadable | low | table setup only, no keys; goes away with the website deploy (U3) |
| O2 | Partner form `api/partner.js` has no sending cap, and its 3-second timing check passes when the field is missing | high | flood of email to Matcha's inbox; Turnstile proposed (see D1) |
| O3 | `/auth/v1/otp` can be called directly with the anon key, bypassing `request-otp` and its per-email limit | high until Auth settings are seen | Auth settings screen not yet seen |
| O4 | `request-otp` replies differ by case (normal, rate-limited, deleted account) | medium | identical reply proposed as a file, not applied |
| O5 | No per-IP limits (`request-otp` limits per email, `lookup-product` per install) | medium | the first `x-forwarded-for` value is caller-controlled; a trusted header is unproven |
| O6 | Vendor dashboard has no MFA | medium | needed before the first real retailer |
| O7 | privacy.html does not mention IP addresses, hosting logs or partner inquiries, and lists Resend only for sign-in codes | medium | goes to the lawyer packet |
| O8 | DMARC for getmatcha.ca is p=none, with reports going to a dead mailbox | low | DNS change proposed, not applied |
| O9 | App has 5 high advisories in the shipped dependency tree | medium | fix planned after 1.0.3 |
| O10 | Webhook functions accept the service_role key as a fallback secret | medium | a dedicated secret only is the target |
| O11 | `submit_shopper_reply` hardening queued (reject blank reply, owner check inside the UPDATE) | low | current function is signed-in only with an owner check |

## Unverified (questions owed an answer)
| # | Question | Who can answer |
|---|---|---|
| Q1 | Can guests read `retailers.email`? (column grants and policy) | Felipe, read-only SQL |
| Q2 | How is the Matcha Review Store hidden, live? (its row and the `get_nearby_retailers` definition) | Felipe, read-only SQL |
| Q3 | Full RLS, policy, grant and storage sweep, plus Supabase Advisors output | Felipe, read-only SQL and dashboard |
| Q4 | Does `user_profiles_backup` exist, and with what RLS? | Felipe, read-only SQL |
| Q5 | 2-step login on every account: Apple, Supabase, Vercel, GitHub, Expo, BarcodeLookup, Resend | Amy and Felipe, each account |
| Q6 | Supabase Auth settings: confirm email, OTP expiry, rate limits, CAPTCHA | Felipe, dashboard screenshots with no secrets shown |

## Decisions
| # | Decision | Owner | State |
|---|---|---|---|
| D1 | Turnstile on the partner form (needs an account and a privacy policy line) | Amy | pending |
| D2 | Website French keeps "Scannez"; app French uses "numeriser" | Amy | decided, on purpose; do not flag as a mismatch |
| D3 | Keep or delete the 4 stored waitlist rows; `notify-waitlist` and `invoke_webhook_notify_waitlist` stay until then | Amy | pending |

## Checked and held (re-test, do not assume)
| # | Check | Result on record |
|---|---|---|
| H1 | `increment_api_usage` not executable by anon or authenticated | held 2026-12-14 |
| H2 | `submit_shopper_reply` signed-in only, with owner check | held 2026-12-14 |
| H3 | Secrets sweep of the repos | 0 hits 2026-12-14 |
| H4 | Vendor app-layer retailer isolation | held 2026-12-14; database RLS proof still owed (Q3) |
| H5 | `scan_history` has no DELETE or UPDATE policy | held 2026-12-08 |
| H6 | `notify-waitlist` returns 401 without a secret | held 2026-12-15 |
| H7 | Old website deployments are behind Vercel sign-in | held 2026-12-14 |

## How to update
- Change status only with proof: a production query result, a live response, or a commit hash plus the deploy that carried it.
- Add the date to every change. Keep closed rows; move them to "Fixed and verified".
- New findings get the next number in their section. Never reuse a number.
- No secrets and no personal data (people's emails, coordinates, tokens, install IDs) in this file. Counts only.
