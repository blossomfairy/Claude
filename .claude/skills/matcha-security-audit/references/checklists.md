# Audit checklists

Tick these off while reading code. One line per check: what to look for, then what a failure looks like.

How to use:
- Mark each line PASS, FAIL, or UNVERIFIED, with `file:line` or a query number from `production-sql.md` (Q-numbers) as evidence. No evidence means UNVERIFIED, not PASS.
- Repo files show intent. Only Felipe's read-only SQL and dashboard readings show production.
- Propose only. Nothing here authorises a change, a deploy or a write statement. Amy or Felipe approves and applies.
- Never ask for, print or store a key or password. Report a secret by file, line and type, with the value cut out.
- Checks are settled by reading code, Felipe's SQL results and dashboard readings. Do not test live services: no sign-in code requests, no form submissions, no code or password guessing, no repeated or parallel requests, no scanners. Lines that need a live reading (response headers, whether a public file returns 404) are marked from `matcha-live-probe` output, which sends one plain GET or HEAD per path. No other agent sends a request to a live host; without probe output the line is UNVERIFIED.
- "Confirm in code" marks a name or behaviour that earlier notes mention but nobody has proven; read it before relying on it.
- No system is unhackable. A full pass means "no finding in what was read", nothing more.

Known state on 2026-12-15 is tagged [OPEN], [FIXED], [QUEUED], [OWED] or [UNVERIFIED] where it applies, so a repeat audit does not report it as new.

Names: the project status log confirms these and no others. Tables `retailers`, `match_requests`, `points_ledger`, `scan_history`, `waitlist`, `user_profiles_backup` (existence unverified). Functions `award_scan_points`, `check_and_log_anon_scan`, `increment_api_usage`, `submit_shopper_reply`, `purge_user_personal_data`, `sweep_expired_match_requests`, `invoke_webhook_notify_waitlist`, `get_nearby_retailers`. Edge functions `request-otp`, `lookup-product`, `notify-retailer`, `notify-waitlist`. Every other table, function, storage key or job name below comes from earlier notes: confirm it in code or in a query result (Q1, Q10, Q19) before citing it.

## 1. Supabase RLS and grants

- [ ] RLS is on for every table in `public` (Q1). Fail: any `rls_on = false`.
- [ ] Every table in a migration has `enable row level security` in the same file. Fail: table created in one migration, RLS added later or never.
- [ ] Tables only the server uses (rate-limit, sign-in code log, review allow-list, caches) have RLS on and 0 policies (Q1, Q3). Fail: any policy for anon or authenticated on them. Note: service_role skips RLS, so 0 policies does not block the server.
- [ ] Shopper policies compare an owner column to `auth.uid()` (Q3). Fail: `using (true)`, a check on a client-supplied id, or a check on `auth.jwt() -> 'user_metadata'`, which the user can edit (Q4). Only `app_metadata` is server-set.
- [ ] No policy is written `to public` (roles `{public}` in Q3) unless guests are meant to pass it. Fail: a policy with no `to` clause whose expression does not depend on `auth.uid()`; it applies to anon too.
- [ ] Every INSERT policy has a `with check` that ties the row to `auth.uid()` (Q3). Fail: `with check (true)`.
- [ ] Every UPDATE or ALL policy has a `with check` at least as strict as its `using` (Q3). Fail: a `with check` looser than `using` (for example `true`), which lets a user rewrite a row to belong to someone else. A null `with_check` is not a failure by itself: Postgres then applies the `using` expression to the new row.
- [ ] `match_requests` has no INSERT policy; inserts go only through an RPC (Q3). Fail: an INSERT policy exists.
- [ ] Shoppers cannot change the status, retailer, retailer decision or expiry columns on `match_requests` (column names: confirm in Q2). Fail: a shopper UPDATE policy with no column-level UPDATE grant (Q7) and no trigger guarding those columns. RLS filters rows, never columns.
- [ ] No shopper INSERT, UPDATE or DELETE policy on `points_ledger` (Q3). Fail: any write policy; points can then be self-awarded.
- [ ] `scan_history` has no UPDATE or DELETE policy (Q3). Fail: a delete policy; delete-and-rescan could then earn points twice.
- [ ] Retailer users read only rows whose retailer id matches their own membership row (Q3). Fail: a policy that checks only `auth.role() = 'authenticated'` or `to authenticated using (true)`; every shopper is also `authenticated`.
- [ ] A shopper account cannot pass a retailer policy. Fail: the retailer check reads a value the user can set (`user_metadata`, a request header, a column they can update).
- [ ] The retailer membership table cannot be written by anon or authenticated (Q3, Q6). Fail: an INSERT or UPDATE policy; a shopper can add themselves to a store.
- [ ] Retailers have no read path to shopper profiles or emails (Q3, Q16). Fail: a join, view or function that returns shopper email or name to a retailer.
- [ ] Guests cannot read `retailers.email` (Q8, Q3, Q14) [UNVERIFIED]. Fail: `anon_can_select = true` plus a SELECT policy for anon, or a public function returning the column.
- [ ] Sensitive columns in a row the policy lets through are closed by a column grant, a view or an RPC (Q7). Fail: the row policy is correct but every column is selectable, so one REST call with `select=*` returns columns the app never shows.
- [ ] Public reads of `retailers` return only active stores (Q3, Q33) [UNVERIFIED for the Matcha Review Store]. Fail: no `is_active` condition, so the review store shows to real shoppers.
- [ ] No grant to `PUBLIC` on any table or view (Q5). Fail: any `PUBLIC` row.
- [ ] anon holds only the table privileges it needs (Q5). Fail (low): TRUNCATE, REFERENCES or TRIGGER for anon. These are Supabase defaults and the REST API cannot run TRUNCATE, but RLS does not cover TRUNCATE, so remove them where a table is server-only.
- [ ] `waitlist` has 0 policies, 0 triggers and no anon grant (Q34) [FIXED 2026-12-15]. Fail: any non-zero answer.
- [ ] Unknown or backup tables are explained (Q1, Q32) [UNVERIFIED: `user_profiles_backup`]. Fail: a copy of personal data with RLS off or a grant to anon.
- [ ] Default privileges are known (Q9). Fail: defaults grant to anon and a recent migration creates a table or function with no RLS or REVOKE in the same file.
- [ ] The Data API exposes only `public` (dashboard: API settings, exposed schemas; Q38). Fail: another schema with tables or functions exposed to anon or authenticated.
- [ ] Tables published to Realtime have RLS on and are tables the app listens to (Q27, Q40). Fail: a personal-data table published with no subscriber in the app code. Note: DELETE events are not filtered by RLS.
- [ ] Client queries name columns. Fail: `select('*')` on a table that has columns the screen does not need.
- [ ] Supabase Advisors Security tab shows 0 errors [OWED]. Fail: any error, or no output supplied.

## 2. SECURITY DEFINER functions

What the status log records about function grants is in `attack-surface.md` section 2. Take the real list and counts from Q10 and Q11, not from notes.

- [ ] Every definer function has `set search_path = ''` (Q10, Q12). Fail: no setting at all (the caller's path is used). A fixed path that names `public` is a low finding: weaker than `''`, not open by itself.
- [ ] Inside each body, every table and function is schema-qualified. Fail: a bare `retailers` instead of `public.retailers`, or an extension function called without its schema.
- [ ] Server-only functions are not executable by anon or authenticated (Q10). Fail: `anon_exec` or `auth_exec` true on any of them.
- [ ] Signed-in functions are not executable by anon (Q10). Fail: `anon_exec = true`.
- [ ] The guest-callable list (Q11) holds only functions meant for guests. Fail: any row nobody can explain.
- [ ] Each migration that creates a function has `revoke execute ... from public, anon` (and `authenticated` where server-only) in the same file. Fail: REVOKE missing or in a later file. Postgres grants EXECUTE to PUBLIC on every new function (null `acl` in Q10), and Supabase default privileges add explicit grants to anon and authenticated, so revoking from PUBLIC alone is not enough.
- [ ] REVOKE names the exact argument list. Fail: an older overload with different arguments still executable (two rows with one name in Q10).
- [ ] Signed-in functions take the user from `auth.uid()` inside the body. Fail: a `p_user_id` argument that is trusted.
- [ ] The match-request RPC checks the retailer exists and is active, limits text length, and sets status and expiry itself. Fail: status, points or expiry accepted from arguments.
- [ ] `submit_shopper_reply` checks owner and the expected request state in the UPDATE's own WHERE clause and rejects a blank reply [QUEUED]. Fail: check in a separate SELECT before the UPDATE (race), or blank accepted.
- [ ] Guest-callable retailer functions (`get_nearby_retailers` and any by-province variant) return a fixed safe column list and filter on `is_active` (Q14). Fail: `select *`, email in the result, or no active filter.
- [ ] Radius and limit arguments on public functions are capped. Fail: a caller can pass a huge radius and dump the whole table in one call.
- [ ] No guest-callable function tells a stranger whether an account exists or existed (Q11, Q14). Fail: a guest passes an email or id and gets a yes or no.
- [ ] The review-account check reveals nothing about other accounts. Fail: takes an email argument instead of using `auth.uid()`.
- [ ] `check_and_log_anon_scan` counts and inserts atomically. Fail: SELECT count then INSERT with no lock; parallel calls all pass.
- [ ] `increment_api_usage` increments in one UPDATE or upsert and returns the new value. Fail: read, add in code, write back.
- [ ] Point-award functions cannot pay twice for one event [QUEUED: `award_scan_points` 24 h dedupe is a migration file only, to apply after 1.0.3 is released]. Fail: no unique key, lock or dedupe window.
- [ ] `purge_user_personal_data` covers every table with a user column (compare with Q2). Fail: a table added later (for example a new log) is not in the purge.
- [ ] The new-user trigger function copies no client-controlled metadata into a trusted column. Fail: a role or retailer id read from `raw_user_meta_data`.
- [ ] No dynamic SQL built from arguments. Fail: `execute` with `||` concatenation instead of `format(%I, %L)` or `using`.
- [ ] No key or token typed into a function body (Q13). Fail: flag true; the body must not be pasted and the key needs rotating once moved.
- [ ] A proposal with `create or replace function` includes the full production definition as backup. Fail: no backup, or backup taken from a repo file instead of `pg_get_functiondef`.
- [ ] Function owner is `postgres` or another expected role (Q10). Fail: an unexpected owner, since definer rights are the owner's rights.

## 3. Views

- [ ] Every view readable by anon or authenticated has `security_invoker = true` (Q15). Fail: option absent. The view then runs with its owner's rights and skips RLS on its base tables (Advisors calls this a "Security Definer View").
- [ ] No materialized view is readable by anon or authenticated (Q15). Fail: either flag true; materialized views never apply RLS.
- [ ] View column lists are explicit and hold no email, user id or coordinates of a person (Q16). Fail: `select *` or a personal column.
- [ ] A proposal with `create or replace view` includes the production definition from `pg_get_viewdef`. Fail: no backup.
- [ ] Every view the code queries exists in production, and every production view is used (Q15). Fail: code still queries a view that production does not have, or the reverse.

## 4. Storage buckets

- [ ] Bucket list is known (Q22). Fail: a bucket nobody can explain.
- [ ] No bucket is public unless it holds only public images (Q22). Fail: `public = true` on a bucket with user uploads; a public bucket serves any object by URL with no policy check.
- [ ] Each bucket has a size limit and mime list (Q22). Fail: nulls; any file type and size accepted.
- [ ] Policies on `storage.objects` name the bucket and tie the path to `auth.uid()`, with a `with check` on INSERT and UPDATE (Q23, Q37). Fail: a policy with no `bucket_id` condition, or a write policy for anon.
- [ ] No broad SELECT policy on a public bucket (Q23). Fail: `using (bucket_id = '...')` for anon, which lets anyone list every file name.
- [ ] Object paths carry no email or other personal text. Fail: file names built from an email address.
- [ ] Deleting an account removes that user's objects. Fail: purge covers tables only.
- [ ] The app ships no upload or photo library without a feature behind it (read `package.json`). Fail: photo or storage permissions requested with no feature using them.

## 5. Auth settings (dashboard readings from Felipe; none seen yet)

Settle every line from the setting's name and value as Felipe reads it. Do not call the live Auth endpoints to find out.

- [ ] "Confirm email" is on while password sign-in is enabled. Fail: off; anyone can create an account for an address they do not own.
- [ ] Direct `POST /auth/v1/otp` with the anon key is limited as tightly as `request-otp` [OPEN]. Fail: the direct call sends a code with no per-email limit beyond Auth's own; the edge function limit is then decoration.
- [ ] Direct `/auth/v1/signup` with the anon key cannot create password accounts freely. Fail: password sign-ups open with no CAPTCHA and no confirm step.
- [ ] Any block that `request-otp` applies (for example to deleted accounts; confirm in code) also holds when Auth is called directly [OPEN: same direct-call finding]. Fail: the block lives only in the edge function.
- [ ] Email OTP expiry is at or under 3600 s (the Supabase default; Advisors warns above it) and the code is at least 6 digits. Fail: longer expiry or a shorter code. 600 to 900 s is the better target.
- [ ] Guessing a code is slowed (read the token-verification rate limit; never try codes). Fail: limit raised or unknown. Supabase has no per-code lockout; the brakes are this per-IP limit, code length and expiry.
- [ ] Auth rate limits (emails per hour, OTP, verify, token refresh, sign-ups) are recorded with values. Fail: defaults assumed, values unseen.
- [ ] CAPTCHA decision is recorded, including the test of whether it breaks the server-side `signInWithOtp` call [UNVERIFIED]. That test sends a sign-in email, so it is proposed to Felipe, never run by an agent. Fail: enabled without that test, or dismissed without a reason.
- [ ] Only intended providers are on (Q30). Fail: phone, anonymous or a social provider enabled with no use in the app.
- [ ] Site URL and the redirect URL allow-list hold only the app scheme and real domains. Fail: wildcards, localhost, or a preview domain.
- [ ] Password accounts are only the ones meant to have a password (vendor dashboard users and the review account, per the status log) (Q29). Fail: `with_password` higher than that count.
- [ ] The review account credential is stored outside every repo and rotated after each review. Fail: found in a repo file, a doc or chat (report the location, never the value).
- [ ] Password rules: minimum length and leaked-password protection are set (the latter needs a paid Supabase plan; record the plan). Fail: minimum under 8 (aim for 12), or protection off with no reason recorded.
- [ ] Custom SMTP (Resend) uses a key limited to sending. Fail: a full-access key in Auth settings.
- [ ] MFA: retailer users have a verified factor (Q31) and policies or server code require `aal2` for them [OPEN]. Fail: 0 factors, or factors enrolled while `aal1` sessions still pass. An `aal2` rule must be scoped to retailer users, or it locks out shoppers.
- [ ] JWT expiry and refresh-token reuse detection are at sane values. Fail: access token lifetime of days, or reuse detection off.

## 6. Edge functions (`request-otp`, `lookup-product`, `notify-retailer`, `notify-waitlist`, any others in `supabase/functions`)

Run every line once per function. Count the functions first and state the count.

- [ ] Caller is identified by the function itself, from the bearer token checked with `auth.getUser()`. Fail: the function trusts a `user_id`, `email` or `install_id` in the body as proof of who is calling.
- [ ] `verify_jwt` value in `config.toml` matches the deployed setting, per function. Fail: unknown, or false with no check inside the code.
- [ ] Where `verify_jwt` is false, the code compares a secret before doing anything (`notify-waitlist` has a bearer check; confirm it runs first). Fail: any work or log line before the check.
- [ ] Secret comparison is exact and constant-time, and an empty or missing env var fails closed. Fail: `if (secret && header !== secret)` style, which passes when the env var is unset.
- [ ] Webhook functions accept one dedicated secret, not the service_role key [UNVERIFIED: `notify-waitlist` accepts one of three secrets; which three: confirm in code]. Fail: a branch that compares against `SUPABASE_SERVICE_ROLE_KEY`.
- [ ] `verify_jwt = true` is not counted as sign-in: the legacy anon key is itself a valid JWT and ships in the app. Fail: a function treated as "authenticated" because it requires a JWT.
- [ ] Method is checked. Fail: GET, PUT or DELETE reach the handler.
- [ ] Body size is bounded before parsing. Fail: `await req.json()` on an unlimited body.
- [ ] Every input has a type, length and format check (barcode digits and length, email shape and length, UUID for install id, province from a fixed list, lat and lng ranges). Fail: any field used unchecked.
- [ ] Limits are counted before any external call (BarcodeLookup, UPCitemdb, Open Food Facts, Resend, Auth). Fail: the provider is called, then the counter is written.
- [ ] Counters are atomic (one SQL statement or RPC that checks and increments). Fail: read in one query, write in another; parallel requests all pass.
- [ ] Guests cannot reach the paid provider past their cap, and the cap does not rest only on a client-supplied install id [OPEN: no per-IP limit]. Fail: a new random install id resets the cap and still reaches BarcodeLookup.
- [ ] The monthly BarcodeLookup breaker (4,950) is checked before the call and increments atomically. Fail: breaker read from a cached value, or a guest loop can drain the month for everyone with no alert.
- [ ] Cache is read before any paid call, and failed lookups are cached too. Fail: a made-up barcode costs one paid call every time it is sent.
- [ ] Each failure path is chosen on purpose: spend and send paths fail closed, read paths may fail open. Fail: a limiter error is caught and the request goes ahead to a paid call or an email.
- [ ] Any IP used for limits comes from a header the caller cannot set [OPEN]. Fail: first value of `x-forwarded-for`, or a fallback to it when the trusted header is missing.
- [ ] `request-otp` per-email limit (3 per 15 min) normalises the address first (trim, lowercase). Fail: `A@x.com` and `a@x.com` counted apart.
- [ ] `request-otp` replies are identical in status, body and rough timing for normal, rate-limited, deleted and unknown addresses, and when Auth itself errors [OPEN: identical reply proposed]. Fail: an extra `message` field, a different status or a passed-through Auth error tells accounts apart.
- [ ] Logs hold no email, token, code, coordinates, install id or full request body. Fail: `console.log(body)` or an error object that includes the request.
- [ ] No provider key reaches logs [OPEN: keys sit in request URLs; logs not checked]. Fail: `console.error(e)` on a failed `fetch`, since Deno fetch errors can carry the full URL.
- [ ] Client error bodies are generic. Fail: stack traces, SQL errors, provider error text or key names returned.
- [ ] CORS allows only what is needed and OPTIONS is answered. Fail: the request Origin reflected back together with `Access-Control-Allow-Credentials: true`. `*` is acceptable for a function a native app calls with a bearer token. CORS does not stop a script or curl; it is never a limit.
- [ ] Secrets come from `Deno.env`, never from the repo. Fail: a literal key, or a `.env` file tracked by git.
- [ ] The service_role client is created only where needed and never returned or logged. Fail: one shared admin client used for calls that should run as the user.
- [ ] No request-built URL is fetched (SSRF). Fail: a URL or host taken from the body and passed to `fetch`, or a provider-supplied image URL fetched by the server.
- [ ] Barcode is URL-encoded when placed in a provider URL. Fail: string concatenation that lets `&key=` or a path be injected.
- [ ] Provider responses are treated as untrusted (length caps, HTML-escaped before email or storage). Fail: provider text dropped straight into an email body.
- [ ] Email functions escape every user or third-party value, send to a fixed recipient or a looked-up address, and build the subject from fixed text with CR and LF stripped. Fail: a recipient, subject or header taken from the request.
- [ ] Email functions have their own sending cap that fails closed. Fail: one caller can send unlimited mail through Resend.
- [ ] `fetch` calls have a timeout. Fail: a slow provider holds the function open until the platform kills it.
- [ ] Functions deployed in production match the folders in the repo. Fail: a function with no folder in the repo (for example an old test function) still deployed. Evidence: Felipe's list of deployed function names.

## 7. The Expo app

- [ ] Session tokens are not in plain AsyncStorage. Fail (low to medium): the Supabase client uses AsyncStorage for auth storage; it is sandboxed but unencrypted and goes into device backups. SecureStore values over about 2048 bytes can fail, so the usual fix is an encrypted session in AsyncStorage with the key in SecureStore.
- [ ] Every AsyncStorage key is listed with a count (`@matcha_install_id` is on record; other names: confirm in code). Fail: a key holding email, token or coordinates in plain storage.
- [ ] The guest count on the device is display only; the server decides the cap. Fail: the app skips the server call when its local count looks fine, or the server trusts a count from the app.
- [ ] Sign-out removes user data but keeps install id, guest count and language [QUEUED: fixed in 1.0.3 code; live 1.0.0 calls `AsyncStorage.clear()`]. Fail: `AsyncStorage.clear()`, which resets the guest cap.
- [ ] Sign-out calls `supabase.auth.signOut()` and clears in-memory user state (history, points, requests). Fail: the previous user's data visible after a new sign-in.
- [ ] The bundle holds only the Supabase URL and anon key. Fail: service_role, Resend, BarcodeLookup or UPCitemdb keys in `app.json` (including `extra`), `eas.json`, any `EXPO_PUBLIC_*` variable, source or git history. Everything under `EXPO_PUBLIC_` is written into the JS bundle in plain text, and an EAS secret read by app code ships too.
- [ ] No paid provider is called from the device. Fail: a `fetch` to BarcodeLookup or UPCitemdb in app code.
- [ ] Deep-link scheme and handlers are listed; every parameter is validated. Fail: a link can set the session, navigate with an id that is then trusted, or pre-fill a request for another store.
- [ ] Auth redirect handling, if any, uses PKCE and the app's own scheme. Fail: tokens read from any incoming URL; another app can register the same custom scheme.
- [ ] The server decides who is a review account; the password field the app shows for the review address is only a routing choice (confirm in code). Fail: a client-side email comparison grants anything by itself.
- [ ] The review account password is not in the bundle. Fail: a literal in source or locale files.
- [ ] Guest screens fetch no data that needs sign-in (which data is gated: confirm in code). Fail: gated data fetched for guests and only hidden in the UI.
- [ ] Location is requested when used, sent only when choosing a store or sending a request, and not stored on the server beyond that. Fail: coordinates in logs, in `scan_history`, or sent on every scan.
- [ ] Export My Data returns only the caller's rows and covers every table with their data. Fail: a user id parameter, or a table missing from the export.
- [ ] Delete account runs server-side, needs a fresh session, and matches the policy's timing (which job does the hard delete: confirm in code and Q19 to Q21). Fail: client-side deletes, or the job is missing or failing.
- [ ] After deletion the same email cannot silently reuse old data. Fail: backups or `user_profiles_backup` keep the rows with no retention rule.
- [ ] No WebView loads remote content with injected JS or untrusted HTML. Fail: `source={{ html }}` built from provider text.
- [ ] Product text and images from providers are rendered as text and https images only. Fail: provider HTML rendered, or http image URLs allowed.
- [ ] `console.log` of tokens, emails or coordinates is absent in release code. Fail: present.
- [ ] iOS transport security allows no arbitrary loads. Fail: `NSAllowsArbitraryLoads` true in `app.json`.
- [ ] Privacy manifest and permission strings match what the code does. Fail: a declared type not collected, or a collected type not declared.
- [ ] No analytics, crash or OTA SDK was added. Fail: a new SDK in `package.json` with no privacy update.
- [ ] `npm audit --omit=dev` output is attached with counts [OPEN: 5 high in the shipped tree, fix planned after 1.0.3]. Fail: counts stated without output.
- [ ] Lockfile is committed and new packages resolve to npmjs with known parents. Fail: a new package with no explained origin.

## 8. The Next.js vendor dashboard (matcha-vendor)

- [ ] Installed Next.js version is read from the lockfile and from the live deployment [FIXED locally at 16.5.1, NOT DEPLOYED]. Fail: production still serves 16.2.6.
- [ ] Middleware is not the only gate. Every page, layout, route handler and server action re-checks the session on the server. Fail: one path that relies on middleware alone; past Next.js advisories have allowed middleware to be skipped.
- [ ] The middleware matcher covers every protected path. Fail: `/api`, a new route group or a static-looking path left out.
- [ ] The server reads the user with `getUser()` or `getClaims()` (token verified). Fail: `getSession()` or a decoded cookie trusted on the server.
- [ ] Every server action checks auth and retailer membership itself. Count them. Fail: any action without both; an action is a public POST endpoint even when no page links to it.
- [ ] The retailer id comes from the signed-in user's membership row. Fail: taken from a form field, URL parameter or cookie (IDOR).
- [ ] Every update to a match request (approve, decline) filters on the request id and the caller's own retailer. Fail: update by request id alone; another store's request can be closed.
- [ ] Retailer isolation holds in the database too (section 1), not only in app code [OWED: RLS sweep]. Fail: RLS would allow the read if the app check were skipped.
- [ ] A shopper account cannot sign in to the dashboard. Fail: any authenticated user gets a page; shoppers share the same Auth project.
- [ ] No service_role key in the project unless a server-only module needs it. Fail: under a `NEXT_PUBLIC_` name, or imported by a client component.
- [ ] `NEXT_PUBLIC_*` holds only the Supabase URL and anon key. Fail: anything else; these values are compiled into the browser bundle.
- [ ] Session cookies are Secure and SameSite Lax or Strict. Fail: SameSite None, no Secure flag, or a token in localStorage. With `@supabase/ssr` and a browser client the cookies are readable by page script by design, so the XSS lines below are what protect them.
- [ ] State changes are safe against cross-site posts. Fail: server action `allowedOrigins` widened, a GET route that changes state, or a POST route handler with no Origin check (only server actions get one from the framework).
- [ ] Login, reset and invite flows have attempt limits and uniform replies. Fail: "no such user" versus "wrong password".
- [ ] Redirects after login use a fixed path or an allow-list. Fail: `?next=` followed to any URL (open redirect).
- [ ] No `dangerouslySetInnerHTML` with shopper text (product name, reply, store name). Fail: present.
- [ ] Shopper fields shown to retailers are the agreed list only. Fail: email, user id shown raw, or coordinates.
- [ ] The dashboard requires `aal2` on the server once MFA exists (see section 5) [OPEN]. Fail: password only, or the MFA step enforced only in the browser.
- [ ] Sign-out ends the session server-side. Fail: only a client redirect.
- [ ] Security headers present on the live site: CSP, frame-ancestors or X-Frame-Options, nosniff, Referrer-Policy, HSTS [FIXED locally, NOT DEPLOYED]. Fail: the probe's header reading of the production home page lacks any of them. A `Content-Security-Policy-Report-Only` header blocks nothing; it is a stage, not the end.
- [ ] `.vercelignore` exists in matcha-vendor and keeps agent files, notes and docs out of the upload. Fail: missing, or differs from its committed version. A CLI deploy uploads the working directory, untracked files included; do not count on `.gitignore` to keep a file out.
- [ ] Preview deployments require Vercel sign-in and use separate env values. Fail: a public preview wired to the production database.
- [ ] `npm audit` output attached, with date. Fail: older than the last dependency change.
- [ ] Error pages and API errors show no stack trace or query text in production. Fail: raw error output.
- [ ] Browser source maps are not served. Fail: `productionBrowserSourceMaps` on, or a `.map` file reachable on production (probe: one GET of one chunk's `.map`).

## 9. Static website and serverless form handlers (matcha-website)

- [ ] Every file the deploy would upload is listed from the repo and `.vercelignore`; a few named paths are then confirmed from probe output, one GET each (no crawler, no wordlist). Fail: `.sql`, `.md`, `.env*`, `/.git/HEAD` or an agent file reachable.
- [ ] `https://getmatcha.ca/waitlist-setup.sql` returns 404 [OPEN until the website deploy]. Fail: 200.
- [ ] `.vercelignore` is an allow-list, committed, and matches the working copy at deploy time [OPEN: edited after its commit]. Fail: uncommitted edits, or a deny-list that misses new files.
- [ ] The working tree is clean before a CLI deploy (`git status --short` shown). Fail: untracked files present.
- [ ] `vercel.json` sets the headers and they appear on the live site [FIXED locally, NOT DEPLOYED]. Fail: the live response lacks a header that `vercel.json` sets.
- [ ] No inline key, token or internal URL in `index.html` or page scripts. Fail: found.
- [ ] Third-party scripts are few, pinned (version and SRI hash where the host allows) and listed in the privacy page. Fail: an analytics or font host loaded that the policy does not name.
- [ ] `api/partner.js` accepts POST only and bounds body size. Fail: large or non-JSON bodies parsed.
- [ ] Each form field has a type and length cap (list the fields from the code and state the count). Fail: any free-text field with no length limit.
- [ ] Recipient and From are fixed strings. Fail: any address taken from the request.
- [ ] Subject and headers contain no user text, or user text has CR and LF removed (email header injection). Fail: a name with a line break can add headers.
- [ ] Reply-To, if set from the form, is validated as one address. Fail: raw field used.
- [ ] Every value is HTML-escaped in the email body. Fail: unescaped field.
- [ ] The timing check fails when its field is missing or not a number [OPEN]. Fail: a request without the field passes.
- [ ] A bot check is verified server-side (Turnstile proposed; Amy to decide) [OPEN]. Fail: client-only check, none, or honeypot and timing as the only controls.
- [ ] A sending cap exists that an attacker cannot use to switch the form off for everyone [OPEN]. Fail: no cap, or only one global cap.
- [ ] The handler logs no personal data and returns generic errors. Fail: body logged, or provider error returned.
- [ ] The Resend key in the website project is send-only and is not the key used for sign-in codes [UNVERIFIED]. Fail: shared key; form abuse can exhaust or suspend sign-in email.
- [ ] No Supabase service_role key in the website project. Fail: present in Vercel env or code.
- [ ] The form shows the collection notice and privacy link in EN and FR. Fail: missing in either language.
- [ ] Old deployments stay behind Vercel sign-in. Fail: an old public URL still serving removed files.

## 10. Email, DNS and accounts

- [ ] SPF exists on the domain used as Return-Path (with Resend, a sending subdomain: confirm in DNS) and ends in `-all` or `~all`. Fail: missing there, or `+all`. SPF is checked on the Return-Path domain, not the visible From, so no apex record is expected for Resend mail [OPEN, low: an apex that sends nothing can publish `v=spf1 -all`].
- [ ] DKIM record matches the Resend selector, and a message already received shows DKIM pass with `d=` aligned to the From domain (read the headers Amy or Felipe supply, with addresses cut out; do not trigger an email to get one). Fail: no aligned pass in headers. DMARC passes when SPF or DKIM passes and aligns.
- [ ] DMARC reports go to a mailbox that exists, with the cross-domain authorisation record if it is on another domain [OPEN: reports to a dead mailbox]. Fail: `rua` to an address nobody reads.
- [ ] DMARC policy has a dated plan from `p=none` to `quarantine` [OPEN]. Fail: `p=none` with no plan; receivers are told to take no action on spoofed mail.
- [ ] No dangling DNS records pointing at released hosts (old Vercel, old tools). Fail: a CNAME to a target that no longer belongs to the project.
- [ ] Registrar lock and auto-renew are on. Fail: either unknown.
- [ ] A CAA record limits which certificate authorities may issue. Fail (low): none.
- [ ] Sign-in and notification emails escape all variable text and contain no link built from user input. Fail: product name or store name inserted raw.
- [ ] 2-step login confirmed per person on Apple, Supabase, Vercel, GitHub, Expo, BarcodeLookup, Resend, registrar and DNS host [OPEN]. Fail: any account unconfirmed. Confirmation is a yes or no from the owner; never a code or password.
- [ ] Each service has more than one owner or a recovery path. Fail: one person's phone is the only way in.
- [ ] API keys are scoped (Resend send-only, per project) and have a rotation date. Fail: one full-access key used everywhere.

## 11. Privacy sync points

Any FAIL above that changes what is collected, sent, stored or shown must be matched here. Not legal advice; these lines flag gaps for Amy and the lawyer packet.

- [ ] Privacy page names IP addresses and hosting logs (Vercel, Supabase) [OPEN]. Fail: 0 mentions.
- [ ] Privacy page covers the partner inquiry form: fields, purpose, recipient, retention [OPEN]. Fail: not mentioned.
- [ ] Resend is listed for every use found in code (sign-in codes, partner form, any notify function that sends email) [OPEN: listed for sign-in codes only]. Fail: a use missing.
- [ ] Every third party in code is in the policy (Supabase, Vercel, Resend, BarcodeLookup, UPCitemdb, Open Food Facts, Apple, EAS; Cloudflare if Turnstile is added). Fail: one missing, or one listed that is no longer used.
- [ ] What each third party receives is stated correctly (barcode only, or more). Fail: code sends a field the policy does not list.
- [ ] Device identifier (install id) and its purpose are described, and match the App Store label. Fail: mismatch.
- [ ] Location wording matches the code (when sent, whether stored). Fail: "not collected" while coordinates are sent.
- [ ] Each retention promise has a working job behind it (Q19 to Q21, Q36). Fail: the policy states a period and the job is missing, failing or set to another period.
- [ ] No policy line claims something the system does not do. Fail: "IP addresses are not stored" while hosts log them, or "encrypted" with no basis.
- [ ] Any new limit that stores IP or a hash of it has a policy line before it ships. Fail: per-IP limit deployed first.
- [ ] Waitlist rows (4 stored) have a retention decision from Amy. Fail: kept with no decision recorded.
- [ ] Deletion covers every store of the user's data, including logs and email provider records where possible, and the policy says what stays. Fail: silent leftovers.
- [ ] Backup retention is recorded (Supabase plan, daily backups or point-in-time recovery, who can restore) and the deletion wording allows for it. Fail: the policy promises deletion within a period while backups keep the rows longer.
- [ ] Log retention is recorded for Supabase (Auth, API, function logs) and Vercel. Fail: unknown, or longer than the policy implies.
- [ ] Export covers the same list. Fail: a table in the purge list that is not in the export.
- [ ] App Store privacy labels, privacy manifest and in-app disclosures match the policy. Fail: any one of the four differs.
- [ ] EN and FR versions of privacy and terms say the same thing. Fail: a section in one language only.
- [ ] Terms match guest and account limits as coded (read the numbers from `check_and_log_anon_scan` and `lookup-product`, not from notes). Fail: different numbers.
- [ ] Data leaving Canada or Quebec is named with the provider and country. Fail: a US provider not disclosed.
- [ ] Privacy officer contact is a working inbox [OPEN if it is on getmatcha.ca, which has no mailboxes]. Fail: an address with no mailbox.
- [ ] An incident plan names the people and how to reach them: who revokes keys at each provider, who decides on notice to users and the privacy regulators, and each provider's support or abuse contact. Fail: no plan written, or roles with no names.
- [ ] Wording decisions are respected: website French keeps "Scannez"; app French uses "numériser". Fail: reported as a defect again.

## Closing the audit

- [ ] State counts: functions read, tables covered, policies read, edge functions read, server actions read, public URLs tested.
- [ ] List what was not read or could not be verified, with the query or dashboard reading that would settle it.
- [ ] Every FAIL has: exploit in one line, what it costs or exposes, proposed fix, proof to ask for.
- [ ] Nothing was applied, committed, pushed, deployed or run as write SQL.
