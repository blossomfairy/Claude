# Security checklist

No system is unhackable. The goal: layered defences, each proven with evidence. Benchmarks: OWASP MASVS (mobile) and OWASP ASVS (web/API).

## Accounts and auth (Supabase)
- "Confirm email" stays ON if password sign-in is enabled; otherwise anyone can create accounts for emails they don't own and bypass OTP rate limits.
- OTP expiry short (600–900 s ideal, never above 3600).
- Rate limits on OTP send and verify, per email and per IP.
- Review account password strong, stored outside the repo, rotated after review.
- Two-step login on GitHub, Supabase, Vercel, Expo, Apple, Resend, domain registrar, DNS — for every person with access.

## Database
- RLS on every public table; no policy lets a shopper write to points, ledger, retailers, retailer_users, request status, or protected profile columns.
- Retailers read only their own requests; no access to user_profiles.
- No SECURITY DEFINER views; definer functions locked (`search_path = ''`, revoke public/anon).
- No broad grants to `anon`.
- Supabase Advisors: zero security errors (screenshot).
- Backups / point-in-time recovery on.
- Test data removed from production.

## Edge functions and APIs
- `verify_jwt` status known per function; anonymous endpoints validate everything.
- Guest limits: per install ID **and** per IP (install ID is client-supplied); counted before any external call; safe under parallel requests.
- Guests never reach paid or quota-limited providers.
- Budget breaker and alerting on BarcodeLookup usage.
- No secrets or personal data in logs.
- HTML escaping for all third-party or user text in emails.
- Error messages generic to clients.

## Secrets
- Scan both repos including git history (gitleaks or similar), redacted output.
- Nothing secret in `app.json`, `eas.json`, `NEXT_PUBLIC_*`, or client bundles; only the Supabase anon key ships.
- Rotate anything ever committed.

## App
- Tokens and install ID in SecureStore, not AsyncStorage.
- Deep links validate parameters.
- ATS arbitrary loads off.
- `npm audit --omit=dev`: no high/critical.

## Vendor dashboard (Next.js)
- No service-role key client-side.
- Every server action and API route checks the user belongs to that retailer.
- No `dangerouslySetInnerHTML` with untrusted data.
- Vercel deployment protection on previews; preview and production env vars separated.

## Website and email
- Waitlist: bot check (e.g., Turnstile) verified server-side, per-IP limit, unique emails, hourly email cap.
- SPF, DKIM, DMARC (p=quarantine or reject) for getmatcha.ca.
- Registrar lock and two-step login at registrar and DNS.
- Waitlist emails meet CASL: sender identification and unsubscribe.

## Operations
- Alerts for spikes in 429s, OTP requests, BarcodeLookup calls.
- Incident plan: who revokes keys, who notifies users (Law 25 / PIPEDA breach rules).
- Independent penetration test before scaling beyond the pilot.
