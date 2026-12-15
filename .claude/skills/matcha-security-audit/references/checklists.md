# Audit checklists

Tick these off while reading code. One line per check: what to look for, then what a failure looks like.

How to use:
- Mark each line PASS, FAIL, or UNVERIFIED, with `file:line` or a query number from `production-sql.md` (Q1 to Q36) as evidence. No evidence means UNVERIFIED, not PASS.
- Repo files show intent. Only Felipe's read-only SQL and dashboard readings show production.
- Propose only. Nothing here authorises a change, a deploy or a write statement (AGENTS.md Section 8).
- Never ask for, print or store a key or password. Report a secret by file, line and type, with the value cut out.
- Checks are settled by reading code, Felipe's SQL results and dashboard readings. Do not test live services: no sign-in code requests, no form submissions, no code or password guessing, no repeated or parallel requests, no scanners. The only live check allowed is one plain GET or HEAD of a public page or file, where a line says so.
- "Confirm in code" marks a name or behaviour that earlier notes mention but nobody has proven; read it before relying on it.
- No system is unhackable. A full pass means "no finding in what was read", nothing more.

Known state on 2026-12-15 is tagged [OPEN], [FIXED], [QUEUED], [OWED] or [UNVERIFIED] where it applies, so a repeat audit does not report it as new.

## 1. Supabase RLS and grants

- [ ] RLS is on for every table in `public` (Q1). Fail: any `rls_on = false`.
- [ ] Every table in a migration has `enable row level security` in the same file. Fail: table created in one migration, RLS added later or never.
- [ ] Tables only the server uses (`otp_request_log`, `review_accounts`, scan rate-limit table, caches) have RLS on and 0 policies (Q1, Q3). Fail: any policy for anon or authenticated on them.
- [ ] Shopper policies compare an owner column to `auth.uid()` (Q3). Fail: `using (true)`, a check on a client-supplied id, or a check on `user_metadata` (Q4).
- [ ] Every UPDATE policy has both `using` and `with check` (Q3). Fail: null `with_check`, which lets a user rewrite a row to belong to someone else.
- [ ] `match_requests` has no INSERT policy; inserts go only through `create_match_request` (Q3). Fail: an INSERT policy exists.
- [ ] Shoppers cannot change the status, retailer, retailer decision or expiry columns on `match_requests` (column names: confirm in Q2). Fail: a shopper UPDATE policy with no column limit and no trigger guarding those columns.
- [ ] No shopper INSERT, UPDATE or DELETE policy on `points_ledger` (Q3). Fail: any write policy; points can then be self-awarded.
- [ ] `scan_history` has no UPDATE or DELETE policy (Q3). Fail: a delete policy; if points depend on scan history (confirm in code), delete-and-rescan could earn them twice.
- [ ] Retailer users read only rows where `retailer_id` matches their row in `retailer_users` (Q3). Fail: a policy that checks only `auth.role() = 'authenticated'`; every shopper is also `authenticated`.
- [ ] A shopper account cannot pass a retailer policy. Fail: the retailer check reads a value the user can set (metadata, a request header, a column they can update).
- [ ] `retailer_users` cannot be written by anon or authenticated (Q3, Q6). Fail: an INSERT or UPDATE policy; a shopper can add themselves to a store.
- [ ] Retailers have no read path to shopper profiles or emails (Q3, Q16). Fail: a join, view or function that returns shopper email or name to a retailer.
- [ ] Guests cannot read `retailers.email` (Q8, Q3, Q14) [UNVERIFIED]. Fail: `anon_can_select = true` plus a SELECT policy for anon, or a public function returning the column.
- [ ] Public reads of `retailers` return only active stores (Q3, Q33) [UNVERIFIED for the Matcha Review Store]. Fail: no `is_active` condition, so the review store shows to real shoppers.
- [ ] No grant to `PUBLIC` on any table or view (Q5). Fail: any `PUBLIC` row.
- [ ] anon has no TRUNCATE, REFERENCES or TRIGGER on any table (Q5). Fail: those privileges present.
- [ ] `waitlist` has 0 policies, 0 triggers and no anon grant (Q34) [FIXED 2026-12-15]. Fail: any non-zero answer.
- [ ] Unknown or backup tables are explained (Q1, Q32) [UNVERIFIED: `user_profiles_backup`]. Fail: a copy of personal data with RLS off or a grant to anon.
- [ ] Default privileges are known (Q9). Fail: defaults grant to anon and a recent migration creates a table or function with no RLS or REVOKE in the same file.
- [ ] Tables published to Realtime have RLS on and are tables the app listens to (Q27). Fail: a personal-data table published with no subscriber in the app code.
- [ ] Client queries name columns. Fail: `select('*')` on a table that has columns the screen does not need.
- [ ] Supabase Advisors Security tab shows 0 errors [OWED]. Fail: any error, or no output supplied.

## 2. SECURITY DEFINER functions

- [ ] Every definer function has `set search_path = ''` (Q10, Q12). Fail: null settings or a path that lists `public`.
- [ ] Inside each body, every table and function is schema-qualified. Fail: a bare `retailers` instead of `public.retailers`, or an extension function called without its schema.
- [ ] The 9 server-only functions are not executable by anon or authenticated (Q10). Fail: `anon_exec` or `auth_exec` true on any of them.
- [ ] The 3 signed-in functions are not executable by anon (Q10). Fail: `anon_exec = true`.
- [ ] Only 3 functions are callable by guests (Q11). Fail: a fourth row.
- [ ] Each migration that creates a function has `revoke ... from public, anon` (and `authenticated` where server-only) in the same file. Fail: REVOKE missing or in a later file; null `acl` in Q10 means PUBLIC can execute.
- [ ] REVOKE names the exact argument list. Fail: an older overload with different arguments still executable (two rows with one name in Q10).
- [ ] Signed-in functions take the user from `auth.uid()` inside the body. Fail: a `p_user_id` argument that is trusted.
- [ ] `create_match_request` checks retailer exists and is active, limits text length, and sets status and expiry itself. Fail: status, points or expiry accepted from arguments.
- [ ] `submit_shopper_reply` checks owner and the expected request state in the UPDATE's own WHERE clause and rejects a blank reply [QUEUED: hardening; exact scope confirm in code]. Fail: check in a separate SELECT before the UPDATE (race), or blank accepted.
- [ ] `get_nearby_retailers` and `get_retailers_by_province` return a fixed safe column list and filter on `is_active` (Q14). Fail: `select *`, email in the result, or no active filter.
- [ ] Radius and limit arguments on public functions are capped. Fail: a caller can pass a huge radius and dump the whole table in one call.
- [ ] `is_user_deleted` cannot be used to test other people (Q11, Q14). Fail: a guest passes an email or id and learns whether that account existed.
- [ ] `is_review_account` reveals nothing about other accounts. Fail: takes an email argument instead of using `auth.uid()`.
- [ ] `check_and_log_anon_scan` counts and inserts atomically. Fail: SELECT count then INSERT with no lock; parallel calls all pass.
- [ ] `increment_api_usage` increments in one UPDATE or upsert and returns the new value. Fail: read, add in code, write back.
- [ ] `award_scan_points` and `award_match_points` cannot pay twice for one event. Fail: no unique key, lock or dedupe window.
- [ ] `purge_user_personal_data` covers every table with a user column (compare with Q2). Fail: a table added later (for example a new log) is not in the purge.
- [ ] `handle_new_user` copies no client-controlled metadata into a trusted column. Fail: a role or retailer id read from `raw_user_meta_data`.
- [ ] No dynamic SQL built from arguments. Fail: `execute` with `||` concatenation instead of `format(%I, %L)` or `using`.
- [ ] No key or token typed into a function body (Q13). Fail: flag true; the body must not be pasted and the key needs rotating once moved.
- [ ] A proposal with `create or replace function` includes the full production definition as backup. Fail: no backup, or backup taken from a repo file instead of `pg_get_functiondef`.
- [ ] Function owner is `postgres` or another expected role (Q10). Fail: an unexpected owner, since definer rights are the owner's rights.

## 3. Views

- [ ] Every view readable by anon or authenticated has `security_invoker` on (Q15). Fail: null options; the view skips RLS on its base tables.
- [ ] No materialized view is readable by anon or authenticated (Q15). Fail: either flag true; materialized views never apply RLS.
- [ ] View column lists are explicit and hold no email, user id or coordinates of a person (Q16). Fail: `select *` or a personal column.
- [ ] A proposal with `create or replace view` includes the production definition from `pg_get_viewdef`. Fail: no backup.
- [ ] Every view the code queries exists in production, and every production view is used (Q15). Fail: code still queries a view that production does not have, or the reverse.

## 4. Storage buckets

- [ ] Bucket list is known (Q22). Fail: a bucket nobody can explain.
- [ ] No bucket is public unless it holds only public images (Q22). Fail: `public = true` on a bucket with user uploads.
- [ ] Each bucket has a size limit and mime list (Q22). Fail: nulls; any file type and size accepted.
- [ ] Storage policies name the bucket and tie the path to `auth.uid()` (Q23). Fail: a policy with no bucket condition, or an INSERT policy for anon.
- [ ] Object paths carry no email or other personal text. Fail: file names built from an email address.
- [ ] Deleting an account removes that user's objects. Fail: purge covers tables only.
- [ ] The app ships no upload or photo library without a feature behind it (read `package.json`). Fail: photo or storage permissions requested with no feature using them.

## 5. Auth settings (dashboard readings from Felipe; none seen yet)

Settle every line from the setting's name and value as Felipe reads it. Do not call the live Auth endpoints to find out.

- [ ] "Confirm email" is on while password sign-in is enabled. Fail: off; anyone can create an account for an address they do not own.
- [ ] Direct `POST /auth/v1/otp` with the anon key is limited as tightly as `request-otp` [OPEN]. Fail: the direct call sends a code with no per-email limit; the edge function limit is then decoration.
- [ ] Direct `/auth/v1/signup` with the anon key cannot create accounts freely. Fail: sign-ups open with no CAPTCHA and no confirm step.
- [ ] Any block that `request-otp` applies (for example to deleted accounts; confirm in code) also holds when Auth is called directly [OPEN: same direct-call finding]. Fail: the block lives only in the edge function.
- [ ] OTP expiry is 600 to 900 s, never above 3600. Fail: longer.
- [ ] Verify attempts are limited per code (read the rate-limit setting; never try codes). Fail: no limit set, so a short code can be guessed without lockout.
- [ ] Auth rate limits (emails per hour, OTP, verify, token refresh) are recorded with values. Fail: defaults assumed, values unseen.
- [ ] CAPTCHA decision is recorded, including the test of whether it breaks the server-side `signInWithOtp` call [UNVERIFIED]. Fail: enabled without that test, or dismissed without a reason.
- [ ] Only intended providers are on (Q30). Fail: phone, anonymous or a social provider enabled with no use in the app.
- [ ] Redirect URL allow-list holds only the app scheme and real domains. Fail: wildcards, localhost, or a preview domain.
- [ ] Password accounts are only the ones meant to have a password (retailer users and review accounts; confirm in code how each signs in) (Q29). Fail: `with_password` higher than that count.
- [ ] The review account credential is stored outside every repo and rotated after each review. Fail: found in a repo file, a doc or chat (report the location, never the value).
- [ ] Leaked-password protection and minimum length are set for dashboard users. Fail: off or below 12 characters.
- [ ] Custom SMTP (Resend) uses a key limited to sending. Fail: a full-access key in Auth settings.
- [ ] MFA: retailer users have a verified factor and the dashboard enforces it (Q31) [OPEN]. Fail: 0 factors.
- [ ] JWT expiry and refresh-token reuse detection are at sane values. Fail: access token lifetime of days, or reuse detection off.

## 6. Edge functions (request-otp, lookup-product, notify-retailer, notify-waitlist, any others in `supabase/functions`)

Run every line once per function. Count the functions first and state the count.

- [ ] Caller is identified by the function itself. Fail: the function trusts a `user_id`, `email` or `install_id` in the body as proof of who is calling.
- [ ] `verify_jwt` value in `config.toml` matches the deployed setting, per function. Fail: unknown, or false with no check inside the code.
- [ ] Where `verify_jwt` is false, the code compares a secret before doing anything (notify-waitlist has a bearer secret check; confirm it runs first). Fail: any work or log line before the check.
- [ ] Secret comparison is exact and constant-time, and an empty or missing env var fails closed. Fail: `if (secret && header !== secret)` style, which passes when the env var is unset.
- [ ] Webhook functions do not accept the service_role key as an alternative secret [OPEN]. Fail: a fallback branch that compares against `SUPABASE_SERVICE_ROLE_KEY`.
- [ ] `verify_jwt = true` is not counted as sign-in: it accepts the anon key, which ships in the app. Fail: a function treated as "authenticated" because it requires a JWT.
- [ ] Method is checked. Fail: GET, PUT or DELETE reach the handler.
- [ ] Body size is bounded before parsing. Fail: `await req.json()` on an unlimited body.
- [ ] Every input has a type, length and format check (barcode digits and length, email shape and length, UUID v4 for install id, province from a fixed list, lat and lng ranges). Fail: any field used unchecked.
- [ ] Limits are counted before any external call (BarcodeLookup, UPCitemdb, Open Food Facts, Resend, Auth). Fail: the provider is called, then the counter is written.
- [ ] Counters are atomic (one SQL statement or RPC that checks and increments). Fail: read in one query, write in another; parallel requests all pass.
- [ ] Guests cannot reach the paid provider past their cap, and the cap does not rest only on a client-supplied install id [OPEN: no per-IP limit]. Fail: a new random install id resets the cap and still reaches BarcodeLookup.
- [ ] The monthly BarcodeLookup breaker (4,950) is checked before the call and increments atomically. Fail: breaker read from a cached value, or a guest loop can drain the month for everyone with no alert.
- [ ] Cache is read before any paid call, and failed lookups are cached too. Fail: a made-up barcode costs one paid call every time it is sent.
- [ ] Each failure path is chosen on purpose: spend and send paths fail closed, read paths may fail open. Fail: a limiter error is caught and the request goes ahead to a paid call or an email.
- [ ] Any IP used for limits comes from a header the caller cannot set [OPEN]. Fail: first value of `x-forwarded-for`, or a fallback to it when the trusted header is missing.
- [ ] `request-otp` per-email limit (3 per 15 min) normalises the address first (trim, lowercase). Fail: `A@x.com` and `a@x.com` counted apart.
- [ ] `request-otp` replies are identical in status, body and rough timing for normal, rate-limited, deleted and unknown addresses [OPEN: identical reply proposed]. Fail: an extra `message` field or a different status tells accounts apart.
- [ ] `request-otp` returns the same reply when Auth itself errors. Fail: the Auth error is passed through.
- [ ] Logs hold no email, token, code, coordinates, install id or full request body. Fail: `console.log(body)` or an error object that includes the request.
- [ ] Client error bodies are generic. Fail: stack traces, SQL errors, provider error text or key names returned.
- [ ] CORS allows only what is needed. Fail: `*` together with credentials, or the request Origin reflected back. Note: CORS does not stop a script or curl; it is never a limit.
- [ ] Secrets come from `Deno.env`, never from the repo. Fail: a literal key, or a `.env` file tracked by git.
- [ ] The service_role client is created only where needed and never returned or logged. Fail: one shared admin client used for calls that should run as the user.
- [ ] No request-built URL is fetched. Fail: a URL or host taken from the body and passed to `fetch`.
- [ ] Barcode is URL-encoded when placed in a provider URL. Fail: string concatenation that lets `&key=` or a path be injected.
- [ ] Provider responses are treated as untrusted (length caps, HTML-escaped before email or storage). Fail: provider text dropped straight into an email body.
- [ ] Email functions escape every user or third-party value, send to a fixed recipient or a looked-up address, and build the subject from fixed text. Fail: a recipient, subject or header taken from the request.
- [ ] Email functions have their own sending cap. Fail: one caller can send unlimited mail through Resend.
- [ ] `fetch` calls have a timeout. Fail: a slow provider holds the function open until the platform kills it.
- [ ] Functions deployed in production match the folders in the repo. Fail: a function with no folder in the repo (for example an old test function) still deployed. Evidence: Felipe's list of deployed function names.

## 7. The Expo app

- [ ] Session tokens live in SecureStore (Keychain). Fail: Supabase client configured with AsyncStorage for auth storage.
- [ ] Every AsyncStorage key is listed (expect `@matcha_install_id`, `@matcha_anon_scans`, `@matcha:language`, `@matcha_current_store`, `@matcha_province`; state the count found). Fail: a key holding email, token or coordinates in plain storage.
- [ ] Where the install id is stored is stated with `file:line`. Fail: stated from notes without reading the code.
- [ ] `@matcha_anon_scans` is display only; the server decides the cap. Fail: the app skips the server call when its local count looks fine, or the server trusts a count from the app.
- [ ] Sign-out removes user data but keeps install id, guest count and language (confirm in code). Fail: `AsyncStorage.clear()`, which resets the guest cap.
- [ ] Sign-out calls `supabase.auth.signOut()` and clears in-memory user state (history, points, requests). Fail: the previous user's data visible after a new sign-in.
- [ ] The bundle holds only the Supabase URL and anon key. Fail: service_role, Resend, BarcodeLookup or UPCitemdb keys in `app.json`, `eas.json`, `EXPO_PUBLIC_*`, source or git history.
- [ ] `eas.json` and EAS secrets hold no server key as a build-time public variable. Fail: a server key under an `EXPO_PUBLIC_` name.
- [ ] No paid provider is called from the device. Fail: a `fetch` to BarcodeLookup or UPCitemdb in app code.
- [ ] Deep-link scheme and handlers are listed; every parameter is validated. Fail: a link can set the session, navigate with an id that is then trusted, or pre-fill a request for another store.
- [ ] Auth redirect handling accepts only the app's own scheme. Fail: tokens read from any incoming URL.
- [ ] The server decides who is a review account (`is_review_account`); anything the app does for review sign-in is only a routing choice (confirm in code). Fail: a client-side email comparison grants anything by itself.
- [ ] The review account email or password is not in the bundle. Fail: a literal in source or locale files.
- [ ] Guest screens fetch no data that needs sign-in (which data is gated: confirm in code). Fail: gated data fetched for guests and only hidden in the UI.
- [ ] Location is requested when used, sent only when choosing a store or sending a request, and not stored on the server beyond that. Fail: coordinates in logs, in `scan_history`, or sent on every scan.
- [ ] Export My Data returns only the caller's rows and covers every table with their data. Fail: a user id parameter, or a table missing from the export.
- [ ] Delete account runs server-side, needs a fresh session, and matches the policy's timing (hard-delete-job, Q19 to Q21). Fail: client-side deletes, or the cron job is missing or failing.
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
- [ ] Middleware is not the only gate. Every page, layout, route handler and server action re-checks the session on the server. Fail: one path that relies on middleware alone (the known advisory was a middleware bypass).
- [ ] The middleware matcher covers every protected path. Fail: `/api`, a new route group or a static-looking path left out.
- [ ] The server reads the user with `getUser()` (verified by Auth). Fail: `getSession()` or a decoded cookie trusted on the server.
- [ ] Every server action checks auth and retailer membership itself. Count them. Fail: any action without both; actions are public POST endpoints.
- [ ] `retailer_id` comes from the signed-in user's `retailer_users` row. Fail: taken from a form field, URL parameter or cookie.
- [ ] Every update to a match request (approve, decline or similar; confirm in code) filters on the request id and the caller's own retailer. Fail: update by request id alone; another store's request can be closed.
- [ ] Retailer isolation holds in the database too (section 1), not only in app code [OWED: RLS sweep]. Fail: RLS would allow the read if the app check were skipped.
- [ ] A shopper account cannot sign in to the dashboard. Fail: any authenticated user gets a page; shoppers share the same Auth project.
- [ ] No service_role key in the project unless a server-only module needs it. Fail: under a `NEXT_PUBLIC_` name, or imported by a client component.
- [ ] `NEXT_PUBLIC_*` holds only the Supabase URL and anon key. Fail: anything else.
- [ ] Session cookies are HttpOnly, Secure, SameSite Lax or Strict. Fail: a token readable by page script or kept in localStorage.
- [ ] Server actions and route handlers that change data are safe against cross-site posts (Origin check or framework default left on). Fail: `allowedOrigins` widened, or a GET route that changes state.
- [ ] Login, reset and invite flows have attempt limits and uniform replies. Fail: "no such user" versus "wrong password".
- [ ] Redirects after login use a fixed path or an allow-list. Fail: `?next=` followed to any URL.
- [ ] No `dangerouslySetInnerHTML` with shopper text (product name, reply, store name). Fail: present.
- [ ] Shopper fields shown to retailers are the agreed list only. Fail: email, user id shown raw, or coordinates.
- [ ] MFA exists and is enforced for retailer users [OPEN]. Fail: password only.
- [ ] Sign-out ends the session server-side. Fail: only a client redirect.
- [ ] Security headers present on the live site: CSP (report-only is a stage, not the end), frame-ancestors or X-Frame-Options, nosniff, Referrer-Policy, HSTS [FIXED locally, NOT DEPLOYED]. Fail: one `curl -sI` of the production home page lacks any of them.
- [ ] `.vercelignore` exists in matcha-vendor (confirm in code) and keeps agent files, notes and docs out of the upload, because the CLI uploads untracked files. Fail: missing, or differs from its committed version.
- [ ] Preview deployments require Vercel sign-in and use separate env values. Fail: a public preview wired to the production database.
- [ ] `npm audit` output attached, with date. Fail: older than the last dependency change.
- [ ] Error pages and API errors show no stack trace or query text in production. Fail: raw error output.
- [ ] Source maps are not served publicly. Fail: `.map` files reachable on production.

## 9. Static website and serverless form handlers (matcha-website)

- [ ] Every file the deploy would upload is listed from the repo and `.vercelignore`; a few named paths are then confirmed with one GET each (no crawler, no wordlist). Fail: `.sql`, `.md`, `.env*`, `/.git/HEAD` or an agent file reachable.
- [ ] `https://getmatcha.ca/waitlist-setup.sql` returns 404 [OPEN until the website deploy]. Fail: 200.
- [ ] `.vercelignore` is an allow-list, committed, and matches the working copy at deploy time. Fail: uncommitted edits, or a deny-list that misses new files.
- [ ] The working tree is clean before a CLI deploy (`git status --short` shown). Fail: untracked files present.
- [ ] `vercel.json` sets the headers and they appear on the live site [FIXED locally, NOT DEPLOYED]. Fail: the live response lacks a header that `vercel.json` sets.
- [ ] No inline key, token or internal URL in `index.html` or page scripts. Fail: found.
- [ ] Third-party scripts are few, pinned and listed in the privacy page. Fail: an analytics or font host loaded that the policy does not name.
- [ ] `api/partner.js` accepts POST only and bounds body size. Fail: large or non-JSON bodies parsed.
- [ ] Each form field has a type and length cap (list the fields from the code and state the count). Fail: any free-text field with no length limit.
- [ ] Recipient and From are fixed strings. Fail: any address taken from the request.
- [ ] Subject and headers contain no user text, or user text has CR and LF removed. Fail: a name with a line break can add headers.
- [ ] Reply-To, if set from the form, is validated as one address. Fail: raw field used.
- [ ] Every value is HTML-escaped in the email body. Fail: unescaped field.
- [ ] The 3-second timing check fails when its field is missing or not a number [OPEN]. Fail: a request without the field passes.
- [ ] A bot check is verified server-side (Turnstile proposed; Amy to decide) [OPEN]. Fail: client-only check, or none.
- [ ] A sending cap exists that an attacker cannot use to switch the form off for everyone [OPEN]. Fail: no cap, or only one global cap.
- [ ] Honeypot or timing checks are extras, not the only control. Fail: they are the only control.
- [ ] The handler logs no personal data and returns generic errors. Fail: body logged, or provider error returned.
- [ ] The Resend key in the website project is send-only and is not the key used for sign-in codes [UNVERIFIED]. Fail: shared key; form abuse can exhaust or suspend sign-in email.
- [ ] No Supabase service_role key in the website project. Fail: present in Vercel env or code.
- [ ] The form shows the collection notice and privacy link in EN and FR. Fail: missing in either language.
- [ ] Old deployments stay behind Vercel sign-in. Fail: an old public URL still serving removed files.

## 10. Email and DNS

- [ ] SPF exists for each sending domain and subdomain and ends in `-all` or `~all`. Fail: missing on the sending subdomain, or `+all`.
- [ ] DKIM record matches the Resend selector and passes on a real message. Fail: no DKIM pass in headers.
- [ ] DMARC reports go to a mailbox that exists, with the cross-domain authorisation record if it is on another domain [OPEN: reports to a dead mailbox]. Fail: `rua` to an address nobody reads.
- [ ] DMARC policy has a dated plan from `p=none` to `quarantine` [OPEN]. Fail: `p=none` with no plan; anyone can spoof the domain.
- [ ] No dangling DNS records pointing at released hosts (old Vercel, old tools). Fail: a CNAME to a target that no longer belongs to the project.
- [ ] Registrar lock on, auto-renew on, 2-step login at registrar and DNS host. Fail: any unknown.
- [ ] CAA record considered. Fail: not discussed.
- [ ] Sign-in and notification emails escape all variable text and contain no link built from user input. Fail: product name or store name inserted raw.
- [ ] Emails are equal in EN and FR where sent to users. Fail: English only.
- [ ] 2-step login confirmed per person on Apple, Supabase, Vercel, GitHub, Expo, BarcodeLookup, Resend [OPEN]. Fail: any account unconfirmed. Confirmation is a yes or no from the owner; never a code or password.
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
- [ ] Deletion covers every store of the user's data, including logs, backups and email provider records where possible, and the policy says what stays. Fail: silent leftovers.
- [ ] Export covers the same list. Fail: a table in the purge list that is not in the export.
- [ ] App Store privacy labels, privacy manifest and in-app disclosures match the policy. Fail: any one of the four differs.
- [ ] EN and FR versions of privacy and terms say the same thing. Fail: a section in one language only.
- [ ] Terms match guest and account limits as coded (read the numbers from `check_and_log_anon_scan` and `lookup-product`, not from notes). Fail: different numbers.
- [ ] Data leaving Canada or Quebec is named with the provider and country. Fail: a US provider not disclosed.
- [ ] Privacy officer contact is a working inbox. Fail: an address with no mailbox.
- [ ] An incident plan names who revokes keys and who notifies users and regulators. Fail: no plan written.
- [ ] Wording decisions are respected: website French keeps "Scannez"; app French uses "numériser". Fail: reported as a defect again.

## Closing the audit

- [ ] State counts: functions read, tables covered, policies read, edge functions read, server actions read, public URLs tested.
- [ ] List what was not read or could not be verified, with the query or dashboard reading that would settle it.
- [ ] Every FAIL has: exploit in one line, what it costs or exposes, proposed fix, proof to ask for.
- [ ] Nothing was applied, committed, pushed, deployed or run as write SQL.
