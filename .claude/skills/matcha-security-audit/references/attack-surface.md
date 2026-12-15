# Matcha attack surface map

A checklist by layer. For each item: enumerate it with a count, then answer the question with evidence (file:line, raw output or a production query result). Names below come from the project record as of 2026-12-15. "Confirm in code" means the item is not established; find it or rule it out, do not assume.

Answer from code, settings screens and read-only SQL. Do not answer a question by trying it live if the try would send an email, use a paid quota, write a row, submit a form or sign in; propose that test and wait for Amy's or Felipe's approval.

Repos: `matcha` (Expo SDK 54 iOS app plus `supabase/`), `matcha-vendor` (Next.js on Vercel), `matcha-website` (static getmatcha.ca plus `api/partner.js`). Supabase project ref `fulfqkirtownxnrtbayc`.

## 1. iOS app (`matcha`)
- [ ] Every network call (Supabase client calls, `functions.invoke`, `rpc`, `fetch`). Count them. Q: does any call trust a value the device controls (user id, retailer id, price, points, install ID)?
- [ ] Device storage keys: `@matcha_install_id`, `@matcha_anon_scans`, `@matcha:language`, `@matcha_current_store`, `@matcha_province`. Q: any other keys (confirm in code)? Where is the session token kept, SecureStore or AsyncStorage (confirm in code)? What survives sign-out?
- [ ] Guest scan limit. Q: is it enforced on the server (`check_and_log_anon_scan`) or only by `@matcha_anon_scans` on the device? What stops a rotated install ID?
- [ ] Review account path (`is_review_account`, `review_accounts`). Q: how does the review account sign in (a password step is not established, confirm in code)? Can a normal user reach that path or the Matcha Review Store?
- [ ] Bundled config: app config, EAS config, env files (file names: confirm in code). Q: is the public anon key the only key that ships?
- [ ] Deep links and URL schemes (confirm in code). Q: are parameters validated?
- [ ] Permissions, purpose strings, privacy manifest. Q: do they match what the code sends? Which permissions are requested, for example camera and location and at what precision (confirm in code)?
- [ ] Logs (`console.*`). Q: any email, coordinates, token or install ID?

## 2. Supabase database
- [ ] Every table in `public`, with RLS on or off. Named so far: `retailers`, `retailer_users`, `match_requests`, `points_ledger`, `scan_history`, `review_accounts`, `otp_request_log`, `waitlist`, `product_info_cache`, `user_profiles_backup` (existence unverified). Confirm in code: `user_profiles`, `product_price_cache`, the guest scan rate-limit table, the API usage table, any others.
- [ ] Every policy per table and command. Q: can a shopper write points, ledger rows, request status or retailer data? Can a retailer read requests that are not theirs? `match_requests` has no INSERT policy on record; is that still true live?
- [ ] Table and column grants to `anon`, `authenticated`, `PUBLIC`. Q: can a guest read `retailers.email`? Is any table readable by `anon` that should not be?
- [ ] Every function, with `prosecdef`, `proconfig` (search_path) and `proacl`. Server-only: `award_match_points`, `award_scan_points`, `check_and_log_anon_scan`, `handle_new_user`, `increment_api_usage`, `invoke_webhook_notify_retailer`, `invoke_webhook_notify_waitlist`, `purge_user_personal_data`, `sweep_expired_match_requests`. Signed-in only: `create_match_request`, `submit_shopper_reply`, `is_review_account`. Callable by anyone: `get_nearby_retailers`, `get_retailers_by_province`, `is_user_deleted`. Q: does the live `proacl` match these three groups? Does each signed-in function check `auth.uid()` ownership inside its body?
- [ ] Functions callable by anyone. Q: what columns do they return? Do they hide the Matcha Review Store? Does `is_user_deleted` let a stranger test whether an email had an account?
- [ ] Views (confirm in code, for example an active retailers view). Q: any `security_definer` view?
- [ ] Triggers. Q: which fire webhooks or emails, and can a guest cause one?
- [ ] Storage buckets and their policies (confirm in code; none named so far).
- [ ] Realtime publications (confirm in code). Q: does any table broadcast rows to clients that RLS would hide?
- [ ] Supabase Advisors output, backups and point-in-time recovery (Felipe, dashboard).

## 3. Supabase Auth
- [ ] Settings screen (Felipe): providers on, "Confirm email", OTP length and expiry, rate limits, CAPTCHA, sign-ups allowed. Q: is OTP expiry at or under 3600 s? Is email confirmation on while password sign-in is on?
- [ ] Direct `/auth/v1/otp` with the anon key. Q: does it bypass the `request-otp` limit of 3 per 15 min per email? Does a deleted account get blocked on this path? Answer from the Auth settings and code; a live call sends an email, so it needs approval.
- [ ] Password sign-in (whether it is on: confirm in settings and code). Q: which accounts can use it? Any limit on failed attempts (read the setting, do not test by guessing)?
- [ ] MFA for retailer users. Q: enrolled, and enforced where?
- [ ] Roles. Shoppers and retailer users are both `authenticated`. Q: what, in every policy and function, tells them apart?

## 4. Edge functions (`matcha/supabase/functions`)
- [ ] List every function folder and its `verify_jwt` setting (folder path and config file: confirm in code). Named: `request-otp`, `lookup-product`, `notify-retailer`, `notify-waitlist` (verify_jwt false, bearer secret check). Confirm in code: `delete-account` and any others.
- [ ] `request-otp`. Q: is the limit counted before the send? Do all replies look the same for normal, rate-limited and deleted accounts? Is a per-IP limit possible with a header the caller cannot set?
- [ ] `lookup-product`. Q: is the guest check done before any call to BarcodeLookup? Is the 4,950 a month cap counted before the paid call and safe under parallel requests? What does a guest get back?
- [ ] `notify-retailer`, `notify-waitlist`. Q: which secrets are accepted (service_role key as fallback is on record)? Is user text HTML-escaped in emails? Is the recipient fixed?
- [ ] Each function: input validation, CORS, error text returned to the client, what is logged, which keys it reads from the environment.

## 5. Cron jobs
- [ ] `cron.job` rows live (assumes pg_cron; confirm the extension first). Named in repo files: `hard-delete-job`, `cleanup-otp-log`, `cleanup-info-cache`, `cleanup-price-cache`, `cleanup-scan-rate-limits`. Q: do they exist in production, on what schedule, and did the last runs succeed (`cron.job_run_details`)?
- [ ] Q: does each retention promise in the privacy policy have a job that keeps it? Does any job call a URL with a key stored in the database?

## 6. Vendor dashboard (`matcha-vendor`)
- [ ] Every route, API route, server action and middleware file. Count them. Q: does each one check the signed-in user belongs to that retailer, on the server?
- [ ] Database isolation. Q: if the app-layer check were skipped, would RLS still stop one retailer reading another's requests?
- [ ] Keys. Q: any service_role key or secret in `NEXT_PUBLIC_*` or client bundles?
- [ ] Next.js version and advisories. Q: is the deployed version the patched one (16.5.1 is committed locally, not deployed)?
- [ ] Login: no MFA on record; the sign-in method is not established (confirm in code). Q: lockout, password rules, session length, sign-out?
- [ ] Headers and CSP (committed locally, report-only). Q: what does the live site send?
- [ ] `dangerouslySetInnerHTML`, redirects built from parameters, file uploads (confirm in code).
- [ ] Shopper data shown to retailers. Q: which `match_requests` columns, and is any of it more than the privacy policy says?

## 7. Website and its api (`matcha-website`)
- [ ] Files a CLI deploy would upload (untracked files ship unless ignored). Q: does the allow-list `.vercelignore` cover everything, and is it committed as deployed?
- [ ] Public files live. Q: is `/waitlist-setup.sql` still downloadable? Any `.env`, `.git`, notes or status files reachable?
- [ ] `api/partner.js`. Q: sending cap, bot check, the timing check when the field is missing, recipient and sender fixed, escaping, what is logged, which keys it reads?
- [ ] `vercel.json`: headers, redirects, rewrites. Q: do live headers match?
- [ ] `index.html`, `privacy.html`, `terms.html`: third-party scripts, forms, trackers (confirm in code). Q: does the page send data anywhere the policy does not name?
- [ ] Old deployments. Q: are preview and old production URLs behind Vercel sign-in?

## 8. Email and DNS
- [ ] SPF, DKIM, DMARC for getmatcha.ca and every domain that sends Matcha email (confirm in code and DNS). Q: DMARC policy (p=none on record) and where reports go (a dead mailbox on record)?
- [ ] Resend. Q: one account for sign-in codes and the partner form, or two? Can a flood of one block the other? Sending limits?
- [ ] Every email the system sends: trigger, recipient, content source. Q: can a stranger cause an email to anyone other than Matcha's own inbox?
- [ ] Registrar and DNS host. Q: registrar lock, 2-step login, who has access?

## 9. Third parties
- [ ] Supabase, Vercel, Resend, BarcodeLookup, UPCitemdb, Open Food Facts, Apple, EAS. For each: what data it receives, which key reaches it, where that key lives, what a stolen key could do, spend cap.
- [ ] Q: can a guest path reach a paid or quota-limited provider? Is each provider named in the privacy policy for the data it really gets, with country?
- [ ] Any other outbound host in the code (confirm in code).

## 10. Accounts and people
- [ ] 2-step login on Apple, Supabase, Vercel, GitHub, Expo, BarcodeLookup, Resend, registrar and DNS, for every person with access (all unconfirmed).
- [ ] Who has owner or admin on each. Q: is there a second owner for recovery? Any ex-collaborator or unused token?
- [ ] Review account and any test accounts. Q: strong password stored outside the repo, zero open requests left behind?
- [ ] AI agents with repo or machine access (Antigravity). Q: what can it run without approval, and what files does it leave in deploy folders?
- [ ] Incident plan. Q: who revokes keys, who notifies users and regulators?

## 11. Build and deploy
- [ ] EAS build: profiles, secrets, which commit was built. Q: do build secrets stay out of the bundle?
- [ ] Vercel CLI deploys from the working directory. Q: clean tree before deploy, `.vercelignore` present, preview tested before production, rollback known?
- [ ] Supabase migrations and function deploys. Q: can a git push or CI job apply SQL or deploy a function on its own? Does production match the migration files?
- [ ] CI workflows (names and count: confirm in code). Q: which secrets can it read, and can a pull request from a fork run it?
- [ ] Git history in all three repos. Q: any secret ever committed, even if later removed?
- [ ] Dependencies: `npm audit --omit=dev` per repo, lockfile sources. Q: any high or critical in what ships?
