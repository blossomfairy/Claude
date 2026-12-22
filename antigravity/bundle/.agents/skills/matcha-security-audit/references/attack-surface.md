# Matcha attack surface map

A checklist by layer. For each item: enumerate it with a count, then answer the question with evidence (file:line, raw output or a production query result). Names marked "on record" come from the project status log as of 2026-12-15. "Confirm in code" means the item is not established; find it or rule it out, do not assume.

Answer from code, settings screens and read-only SQL. Live requests are sent only by `matcha-live-probe`, within the limits in its file. Nothing that would send an email, use a paid quota, write a row, submit a form or sign in is run by an agent; propose that test and wait for Amy's or Felipe's approval.

Repos: `matcha` (Expo SDK 54 iOS app plus `supabase/`), `matcha-vendor` (Next.js on Vercel), `matcha-website` (static getmatcha.ca plus `api/partner.js`).

## 1. iOS app (`matcha`)
- [ ] Every network call (Supabase client calls, `functions.invoke`, `rpc`, `fetch`). Count them. Q: does any call trust a value the device controls (user id, retailer id, price, points, install ID)?
- [ ] Device storage keys. On record: `@matcha_install_id` in AsyncStorage. Q: what other keys exist (confirm in code)? Where is the session token kept, SecureStore or AsyncStorage (confirm in code)? What survives sign-out (live 1.0.0 calls `AsyncStorage.clear()`; the fix is in 1.0.3 code)?
- [ ] Guest scan limit. Q: is it enforced on the server (`check_and_log_anon_scan`) or only by a count on the device? What stops a rotated install ID?
- [ ] Review account path. On record: the review address gets a password field in `AuthScreen.tsx`; other users get one-time codes. Q: what does the server check (function and table names: confirm in code)? Can a normal user reach that path or the Matcha Review Store?
- [ ] Bundled config: app config, EAS config, env files (file names: confirm in code). Q: is the public anon key the only key that ships? Anything under `EXPO_PUBLIC_*` or `extra` is readable in the bundle.
- [ ] Deep links and URL schemes (confirm in code). Q: are parameters validated? Can a link set a session or pre-fill a request?
- [ ] Permissions, purpose strings, privacy manifest. On record for build 39 (1.0.2): camera and when-in-use location keys only, and the privacy manifest declares precise location. Live build 41: confirm in code. Q: do they still match what the code sends?
- [ ] Logs (`console.*`). Q: any email, coordinates, token or install ID?

## 2. Supabase database
- [ ] Every table in `public`, with RLS on or off. On record: `retailers`, `match_requests`, `points_ledger`, `scan_history`, `waitlist`, `user_profiles_backup` (existence unverified). Confirm in Q1: the retailer membership table, review allow-list, sign-in code log, caches, guest rate-limit table, API usage table, any others.
- [ ] Every policy per table and command, with its roles. Q: can a shopper write points, ledger rows, request status or retailer data? Can a retailer read requests that are not theirs? Does any policy apply to `public` or read `user_metadata`? `match_requests` has no INSERT policy on record; is that still true live?
- [ ] Table and column grants to `anon`, `authenticated`, `PUBLIC`. Q: can a guest read `retailers.email`? Is any table readable by `anon` that should not be?
- [ ] Every function, with `prosecdef`, `proconfig` (search_path) and `proacl`. On record: `check_and_log_anon_scan` is service_role only; `increment_api_usage` is not executable by anon or authenticated; `submit_shopper_reply` is authenticated only with an `auth.uid()` owner check. Also named in the log, grants not shown: `award_scan_points`, `purge_user_personal_data`, `sweep_expired_match_requests`, `invoke_webhook_notify_waitlist`, `get_nearby_retailers`. Every other function name: confirm in Q10. Q: which functions are server-only, signed-in only and guest-callable, and does the live `proacl` agree? Does each signed-in function check ownership inside its body?
- [ ] Functions callable by anyone (Q11). Q: what columns do they return? Do they hide the Matcha Review Store (a repo README calls it inactive; live row unverified)? Does any let a stranger test whether an email had an account?
- [ ] Views (confirm in Q15). Q: any view without `security_invoker = true`? It runs with its owner's rights and skips RLS.
- [ ] Triggers. Q: which fire webhooks or emails, and can a guest cause one?
- [ ] Storage buckets and the policies on `storage.objects` (none named so far; confirm in Q22 and Q23).
- [ ] Realtime publications (Q27, Q40). Q: which tables are published, and does the app subscribe to them? Row changes are filtered by RLS per subscriber; DELETE events are not.
- [ ] Supabase Advisors output; backups and point-in-time recovery: retention period and who can restore (Felipe, dashboard).

## 3. Supabase Auth
- [ ] Settings screen (Felipe): providers on, "Confirm email", OTP length and expiry, rate limits, CAPTCHA, sign-ups allowed, leaked-password protection, Site URL and redirect allow-list. Q: is OTP expiry at or under 3600 s? Is email confirmation on while password sign-in is on?
- [ ] Direct `/auth/v1/otp` with the anon key. Q: does it bypass the `request-otp` limit of 3 per 15 min per email? Does a deleted account get blocked on this path? Answer from the Auth settings and code; a live call sends an email, so it needs approval.
- [ ] Password sign-in. On record: the vendor dashboard uses email and password, and the review account has a password. Q: are password sign-ups closed to everyone else? Any limit on failed attempts (read the setting, do not test by guessing)?
- [ ] MFA for retailer users (none on record). Q: enrolled, and where is `aal2` enforced?
- [ ] Roles. Shoppers and retailer users are both `authenticated`. Q: what, in every policy and function, tells them apart?

## 4. Edge functions (`matcha/supabase/functions`)
- [ ] List every function folder and its `verify_jwt` setting. On record: `request-otp`, `lookup-product`, `notify-retailer`, `notify-waitlist`. A `verify_jwt` value is on record only for `notify-waitlist` (false, with a bearer secret check in the code). Confirm in code: a delete-account function and any others.
- [ ] `request-otp` (sends the code server-side with the service_role key). Q: is the limit counted before the send? Do all replies look the same for normal, rate-limited and deleted accounts? Is a per-IP limit possible with a header the caller cannot set?
- [ ] `lookup-product`. Q: is the guest check done before any call to BarcodeLookup? Is the 4,950 a month cap counted before the paid call and safe under parallel requests? What does a guest get back? Is any URL from the request or a provider fetched by the server?
- [ ] `notify-retailer`, `notify-waitlist`. Q: which secrets are accepted (`notify-waitlist` takes one of three; is the service_role key one of them)? Is user text HTML-escaped in emails? Is the recipient fixed?
- [ ] Each function: method, body size limit, input validation, CORS, error text returned to the client, what is logged (provider keys sit in request URLs and can reach error logs), which keys it reads from the environment.

## 5. Cron jobs
- [ ] `cron.job` rows live (assumes pg_cron; confirm the extension first). On record: `cleanup-anon-rate-limits (and `cleanup-scan-rate-limits`, both seen in repo files 2026-12-15; confirm with Q19)`, hourly. Other job names (hard delete, sign-in code log cleanup, cache cleanups): confirm in Q19. Q: on what schedule, and did the last runs succeed (`cron.job_run_details`)?
- [ ] Q: does each retention promise in the privacy policy have a job that keeps it? Does any job call a URL with a key stored in the database?

## 6. Vendor dashboard (`matcha-vendor`)
- [ ] Every route, API route, server action and middleware file. Count them. Q: does each one check on the server that the signed-in user belongs to that retailer, or does it rely on middleware? Does any take a retailer or request id from the client?
- [ ] Database isolation. Q: if the app-layer check were skipped, would RLS still stop one retailer reading another's requests?
- [ ] Keys. Q: any service_role key or secret in `NEXT_PUBLIC_*` or client bundles?
- [ ] Next.js version and advisories. Q: is the deployed version the patched one (16.5.1 is committed locally, not deployed)?
- [ ] Login: email and password at `/login`, no MFA on record. Q: lockout, password rules, session length, sign-out, can a shopper account sign in?
- [ ] Headers and CSP (committed locally, report-only). Q: what does the live site send?
- [ ] `dangerouslySetInnerHTML`, redirects built from parameters, file uploads, public source maps (confirm in code).
- [ ] Shopper data shown to retailers. Q: which `match_requests` columns, and is any of it more than the privacy policy says?

## 7. Website and its api (`matcha-website`)
- [ ] Files a CLI deploy would upload (untracked files ship unless ignored). Q: does the allow-list `.vercelignore` cover everything, and is it committed as deployed?
- [ ] Public files live. Q: is `/waitlist-setup.sql` still downloadable? Any `.env`, `.git`, notes or status files reachable?
- [ ] `api/partner.js`. Q: method and body size limit, sending cap, bot check, the timing check when the field is missing, recipient and sender fixed, line breaks kept out of headers, escaping, what is logged, which keys it reads?
- [ ] `vercel.json`: headers, redirects, rewrites. Q: do live headers match?
- [ ] `index.html`, `privacy.html`, `terms.html`: third-party scripts, forms, trackers (confirm in code). Q: does the page send data anywhere the policy does not name?
- [ ] Old deployments. Q: are preview and old production URLs behind Vercel sign-in?

## 8. Email and DNS
- [ ] SPF, DKIM, DMARC for getmatcha.ca and every domain or subdomain that sends Matcha email (confirm in code and DNS). On record: DKIM present, no apex SPF, DMARC `p=none` with reports to a mailbox that does not exist.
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
- [ ] Incident plan. Q: who revokes keys at each provider, who notifies users and regulators, and how is each person reached?

## 11. Build and deploy
- [ ] EAS build: profiles, secrets, which commit was built. Q: do build secrets stay out of the bundle?
- [ ] Vercel deploys are manual CLI uploads from the working directory; a GitHub push does not deploy either site. Q: clean tree before deploy, `.vercelignore` present, preview tested before production, rollback known, live site equal to the repo?
- [ ] Supabase migrations and function deploys. On record: a push to `matcha` runs only the CI audit. Q: can any git push or CI job apply SQL or deploy a function on its own? Does production match the migration files?
- [ ] CI workflows (`matcha-audit` on record; others and count: confirm in code). Q: which secrets can it read, and can a pull request from a fork run it?
- [ ] Git history in all three repos. Q: any secret ever committed, even if later removed?
- [ ] Dependencies: `npm audit --omit=dev` per repo, lockfile sources. Q: any high or critical in what ships?
