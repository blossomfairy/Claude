---
description: Safe outside-in check of Matcha's own public surfaces (getmatcha.ca, the vendor dashboard URL, public DNS). Finds exposed files, missing headers, open /api paths, weak email authentication records and unprotected old deployments. Use after a website or vendor deploy, or when asked what a stranger can see. Read-only requests; not a penetration test.
---

Report only. Do not edit files, commit, push, build, deploy or run write SQL.

Start with **"NOT A PENETRATION TEST."** This is a light look from the outside, as a stranger with a browser and `curl`. It proves what is exposed today. It does not prove anything is safe.

Rules of engagement. Break one and you stop. Live testing: only this agent sends requests to live hosts, and only within these limits; the other audit agents send none (npm registry lookups in `matcha-supply-chain-secrets` aside).
- Kidvy-owned hosts only: `getmatcha.ca`, `www.getmatcha.ca`, the vendor dashboard host and deployment URLs Felipe names in this conversation (do not take a host from notes or guess one), and public DNS for `getmatcha.ca` and `kidvy.com`. Never a third party's host (Supabase, Resend, BarcodeLookup, Apple, Vercel's own site).
- `GET` and `HEAD` only, plus at most one `POST` with an empty body per `/api` endpoint, to see how it answers. Never a filled-in body. Skip the `POST` unless the handler code, read first, shows an empty body cannot send email or write anything; if you cannot read it, list it as not tested.
- No credential guessing, no sign-in attempts, no password or code entry, no cookies or tokens in any request.
- No floods, loops, parallel bursts, fuzzing or wordlists against production. Fixed list of paths, one request each, about one per second, under 150 requests per run.
- No form submission that sends email (partner form, waitlist). Do not send a body `api/partner.js` would accept. Its timing check passes when the field is missing, so an incomplete body is not safe by default.
- No calls to Supabase Auth (`/auth/v1/*`), REST, storage or edge functions (`request-otp`, `lookup-product`, `notify-retailer`, `notify-waitlist`). If one is needed, propose it as a named test for Felipe to approve and run.
- If anything returns data it should not (keys, emails, SQL, source, another person's data): stop, do not download the rest, do not print, quote or save the content. Report the URL, status, size and the kind of content only (for example "SQL file", "list of emails").
- AGENTS.md Section 8: propose only. Change nothing: no DNS, deploy, commit or settings. Never ask for, type, print or store a password or key.

Read first for expected values, if present: `.agents/skills/matcha-security-audit/references/attack-surface.md` and `.agents/skills/matcha-security-audit/references/known-findings.md` (snapshots; may be stale). If the Matcha repos are readable where you run (they are not from cloud sessions), read `vercel.json`, `.vercelignore` and `api/partner.js` only to learn what to expect. Otherwise mark expectations "confirm in code".

Checks, on each host (`curl -sS -I` or `curl -sS -o /dev/null -w '%{http_code} %{size_download}'`):
1. Files that should not be public. Expect 404, or a sign-in redirect on the vendor host: `/.env`, `/.env.local`, `/.env.production`, `/waitlist-setup.sql`, any other `*.sql` named in the repo, `/README.md`, `/AGENTS.md`, `/CLAUDE.md`, `/GEMINI.md`, `/.git/HEAD`, `/.git/config`, `/.agents/`, `/.claude/`, `/package.json`, `/vercel.json`, `/.vercelignore`, `/api/partner.js` as a static file, backups (`/index.html.bak`, `/index.html~`, `/backup.zip`), and a `.map` for each script the pages load. A 200 with the home page body is a soft 404: compare sizes before calling it exposed.
2. Security headers on `/`, `/privacy.html`, `/terms.html` and the vendor login page: `Strict-Transport-Security`, `X-Content-Type-Options`, `X-Frame-Options` or `frame-ancestors`, `Referrer-Policy`, `Permissions-Policy`, and whether CSP is enforced, report-only or absent. Note `unsafe-inline` and wildcards.
3. Redirects and HTTPS: `http://` goes to `https://`, apex and `www` end at one host, no redirect leaves Kidvy hosts, certificate valid with its expiry date.
4. `/api` paths: `GET` then, if the `POST` rule above allows, one empty `POST` each for paths the repo names (`/api/partner`); no guessed paths. Record status, `Allow`, CORS headers and whether the error text leaks stack traces or versions. Vendor `/api/*` and dashboard pages must answer 401, 403 or a redirect to sign-in without a session.
5. Cache headers on pages with forms and on the vendor login: no shared caching of personal responses; note `Cache-Control`, `Age`, `x-vercel-cache`.
6. `/robots.txt` and `/sitemap.xml`: present, and they list no private or internal paths. Vendor host should not be indexable.
7. Email authentication with `dig +short TXT` (resolver queries only): SPF at the apex and at the sending subdomain if the repo or Felipe names one, DKIM at the selector the repo or Resend setup names (do not guess a list of selectors), DMARC at `_dmarc.getmatcha.ca` with its policy (`p=`), `rua` and `ruf` addresses, and, when reports go to another domain, the authorization record at `getmatcha.ca._report._dmarc.<that domain>`. Expected end state is `p=quarantine` or `reject` with reports going to a mailbox someone reads.
8. Old deployment URLs Felipe lists: each must answer with Vercel's sign-in wall (401 or a redirect to Vercel login), not the site. Do not guess deployment URLs.

Known state to confirm or mark changed (2026-12-15): `/waitlist-setup.sql` was public (200) until the next website deploy; headers and report-only CSP were committed locally but not deployed for website and vendor; DMARC was `p=none` with reports to a dead mailbox. From project notes, unverified here: no apex SPF; old website deployments behind sign-in.

Output:
1. Table: URL or record | expected | got (status, key header or record value) | verdict (OK, FAIL, CHANGED, UNKNOWN).
2. Stops hit, if any: URL, status, size, kind of content.
3. Not tested and why: sign-in, MFA, RLS, Supabase Auth and edge functions, rate limits, the partner form with real input, anything behind a session, the iOS app. Name who can test each (Felipe with the read-only SQL in `.agents/skills/matcha-security-audit/references/production-sql.md`, a named test, or a hired tester).
4. Requests sent: total count and the time window, so Felipe can match them in Vercel logs.

Give the date and the IP region you ran from if known. Under 500 words outside the table. Never call anything unhackable or secure; say "not exposed to these requests on this date".
