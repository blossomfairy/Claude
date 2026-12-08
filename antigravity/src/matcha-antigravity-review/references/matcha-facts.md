# Matcha project facts

Snapshot as of September 17, 2026. Facts drift — verify anything a verdict depends on.

## Product
- Bilingual (EN/FR) Canadian barcode scanner. Shoppers scan, see prices, and send **price adjustment requests** to participating local retailers. Retailers manage requests in a paid web dashboard.
- Operated by Kidvy App Inc. (Ontario). App Store availability: **Canada only**.
- First partner retailer: Audio Warehouse, Saskatoon SK. Most outreach targets electronics retailers.
- Guest (no account): scan, product info. Account: price adjustment requests, history, loyalty points, unlimited scans.
- Points have no cash value; no redemption exists yet.

## Terminology and copy rules
- English: "price adjustment", never "price match" in shopper UI.
- French: "ajustement de prix"; "numérisation" for scanning. Bill 96: French must be at least equivalent to English everywhere.
- No absolutes anywhere (always, never, every, guaranteed, 100%).
- Honest data labelling: verified vs estimated, price age shown, no savings claim from a single unverified price, $1 minimum savings threshold.
- QR-code adjustment flow is permanently rejected.
- Contact: info@kidvy.com (only working inbox). hello@getmatcha.ca is send-only.

## Stack
- App: React Native / Expo SDK 54, built with EAS. `ios/` is gitignored — EAS runs prebuild from `app.json`, so `app.json` + config plugins + `locales/ios/*.json` are the shipping native source of truth.
- Build 34 used EAS image `macos-sequoia-15.6-xcode-26.0` (Xcode 26.0). Bundle ID `com.femudesign.matcha`.
- No expo-updates (no OTA). No analytics or crash SDKs.
- Backend: Supabase project `fulfqkirtownxnrtbayc` (Postgres + RLS, pg_cron, edge functions).
- Edge functions include: `lookup-product`, `request-otp`, `delete-account`, `notify-retailer`, `notify-waitlist`.
- Vendor dashboard: Next.js on Vercel (`matcha-vendor`). Website: getmatcha.ca (`matcha-website`).
- Email: Resend (auth SMTP + transactional).
- Repos: `matcha`, `matcha-vendor`, `matcha-website` (private, GitHub `femudesign`).

## Data sources in `lookup-product` (order)
1. `product_info_cache` / `product_price_cache` (prices valid 24 h)
2. Open Food Facts (free; ODbL data, CC BY-SA images — attribution required)
3. UPCitemdb (free trial tier; small shared daily quota)
4. BarcodeLookup (paid Starter plan; budget circuit breaker at 4,950 of 5,000 calls; breaker stops paid lookups for everyone)
5. Best Buy **US** API (USD × 1.38 shown as "~Best Buy Canada" — flagged for removal)

## Guest scan cap
- Random install ID (UUID v4) generated on device, stored in SecureStore.
- `anon_scan_rate_limits` stores install_id + timestamp only (no barcode); 10 scans per 24 h; rows deleted after 24 h (cleanup job to verify).
- Install ID is client-supplied → cap is bypassable without a per-IP limit.

## Accounts and review access
- Shoppers sign in with a 6-digit email OTP (Supabase Auth, Resend).
- `review@getmatcha.ca` is routed client-side to a password step for App Review.
- Partner lookup: `get_nearby_retailers` (radius) and a 2-mile check against `active_retailers_view` in `MatchRequestScreen`. A reviewer outside Saskatoon cannot reach a partner without a review-only path.
- Account deletion is a hard delete via `delete-account` (auth user deleted; answered requests anonymized).

## Data visible to retailers
- `match_requests` columns readable by the vendor role: id, user_id, status, created_at, barcode, product_name, current_store, current_price, match_store, match_price, reported_by_customer, retailer_id, retailer_location_id, retailer_reason, shopper_reply, expires_at.
- No retailer access to `user_profiles`.

## Workflow
- Antigravity (Felipe's Mac) proposes → the user reviews with Claude → the user or Felipe executes.
- AGENTS.md Section 8: explain before acting; nothing applied without approval.
- Local ≠ production. The user verifies production herself.
