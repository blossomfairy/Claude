---
name: matcha-project-status
description: "Where Matcha (Kidvy App Inc. barcode / price-adjustment app) stands: last verified state, open items, Apple rule changes since the review baseline, and the evidence to ask for. Use for 'where are we with Matcha', 'Matcha status', 'what's left before we submit', or before any Matcha review. Pairs with matcha-antigravity-review and the matcha-* agents."
---

# Matcha project status

A dated log, not live truth. Cloud sessions cannot open the `matcha`, `matcha-vendor` or `matcha-website` repos (GitHub `femudesign`), App Store Connect, Supabase or Vercel. Every row is "as of" its date; say so when you report it.

**Update rule:** at the end of every Matcha session, add a timeline row and refresh "Open items". Record only what evidence proved (see `matcha-antigravity-review` → Evidence rules). Mark the rest "unverified".

## Timeline
| Date | Event | Evidence |
|---|---|---|
| 2026-09-07 | App Store rejection being fixed: purpose strings and French localization. Added `locales/ios/fr.json`, `expo.locales`, `CFBundleLocalizations` en/fr. Scratch prebuild showed clean French `InfoPlist.strings`. Halted before the build. | Handoff email to self, 2026-09-07 |
| 2026-09-17 | Project facts snapshot: Build 34, EAS image `macos-sequoia-15.6-xcode-26.0`. | `matcha-antigravity-review/references/matcha-facts.md` |
| 2026-11-01 | A Matcha OTP login email was delivered (auth email path worked that day). | Gmail |
| 2026-12-03 | Status check from a cloud session: nothing newer reachable. Resubmission or approval status unknown. | This skill |
| 2026-12-03 | Antigravity status summary (**unverified**, paraphrase only): `matcha` at `71db98a` (2026-10-17, production hardening) and `matcha-website` each 1 commit ahead of origin; version 1.0.1 build 35; September commits said to cover account purge, iPad fixes, guest cap 10, removal of Always-location / microphone / photo keys, FR InfoPlist. Last work: `step31-report.md` Package 3 discovery (reason codes replacing free text). | Pasted by user; no raw output |
| 2026-12-03 | Antigravity 12-item report-only audit with raw output: build 35 / 1.0.1 in `app.json`; scratch prebuild still emits Always-location keys with `Allow $(PRODUCT_NAME)` text; `notify-retailer` price inversion confirmed; Best Buy US×rate still labelled "Best Buy Canada" behind `BESTBUY_ENABLED`; test fallback routes unregistered stores to Test Vendor; `tsc` 0 errors; audit 2/3 (scan-code 32 errors); EAS and Supabase queries failed (not logged in). Repo `.agents/` folders live inside `matcha` (committed) and `matcha-vendor` (untracked), not the Matcha root. | Pasted raw output |

## Open items (as of 2026-12-03 audit unless marked)
| # | Item | Status | Blocks submit? |
|---|---|---|---|
| 1 | "price match" in EN purpose strings | Fixed in `app.json` (camera, location) | No |
| 2 | Always-location keys | Still in prebuild Info.plist. Fixed in `matcha` commit 970938 (expo-location plugin options set to `false`; a fresh prebuild shows no NSLocationAlways* keys). Not pushed; needs a new EAS build | Yes, until built |
| 3 | FR `InfoPlist.strings` and `PrivacyInfo.xcprivacy` | FR strings OK (camera + when-in-use only). No app-level privacy manifest: only library manifests, and `app.json` has no `ios.privacyManifests` | Check the built `.ipa` |
| 4 | iPad pass; iPad allows landscape (`UISupportedInterfaceOrientations~ipad`) | Commit 15a9f1e claims iPad fixes; not tested on device | Yes (2.4.1) |
| 5 | Best Buy US price × `USD_CAD_RATE` (default 1.35) labelled "Best Buy Canada" (`lookup-product` 318-348) | Code present; production `BESTBUY_ENABLED` unknown | Yes (hard stop) if enabled |
| 6 | Guests reach **paid BarcodeLookup** when OFF and UPCitemdb miss (`lookup-product:258`), and guest scans are only counted when a product is found (433-444). Rotating install IDs plus unknown barcodes can burn the 5,000-call quota and trip the breaker for everyone. Guests also use the shared UPCitemdb trial quota. Install ID in AsyncStorage | Confirmed in code | Yes |
| 7 | Reviewer outside Saskatoon: with fallback off, request fails ("not registered") | Confirmed (`MatchRequestScreen.tsx:151-152`) | Yes (2.1) |
| 8 | `shopper_reply` / `retailer_reason` free text | Package 3 planned | Decision |
| 9 | Build number | 35 in `app.json` | No |
| 10 | `allow_test_fallback = true` routes unregistered stores to Test Vendor (`p1_fix_regex.sql` 46-56) | Behaviour confirmed; production value unknown | Yes (hard stop) |
| 11 | Website legal update (7441b19) | Pushed; only the effective-date removal (22222d2) is unpushed; live site not checked | Confirm in browser |
| 12 | `notify-retailer` says the shopper "found it at" the store's own price; "price match" / "égalisation"; decimals with a point in FR; competitor store not named | Confirmed (lines 113-135) | Live defect |
| 13 | `match_requests.status` CHECK constraint | Unverified (DB query failed) | Risk |
| 14 | Migration history divergence | Unverified (DB query failed) | Blocks migrations |
| 15 | SECURITY DEFINER on `increment_api_usage`, `sweep_expired_match_requests` and others: EXECUTE grants to anon/public not shown. If anon can call `increment_api_usage`, it can trip the paid-lookup breaker for everyone | Unverified | Yes, until grants shown |
| 16 | "match" wording: 48 user-facing strings (app 19, vendor 6, website 23), incl. "loved from coast to coast" and "Save easily" on the website | Confirmed | Yes (copy rule, 2.3.1) |
| 17 | `scan-code.mjs` 32 errors: 2 real (Test Vendor fallback), 30 called false positives (old migrations; pg_dump `SET "search_path" TO ''`). "Backup tables dropped" and "RLS on all tables" not yet proven in production | Triaged | Scanner fix + 1 production query |
| 18 | Production runs functions from unpushed commit 71db98a | Confirmed unpushed | Risk (no remote copy) |
| 19 | App Store Connect status of 1.0.1 (35) | Unknown | — |
| 20 | API keys in request URLs (BarcodeLookup, Best Buy) and `console.error(..., e)`: Deno fetch errors can include the full URL, so keys may reach function logs | Code confirmed; logs not checked | Risk |
| 21 | Signed-in Step C uses UPCitemdb offers / `lowest_recorded_price` as `basePrice` with no currency or region (UPCitemdb is mostly US) | Code confirmed; UI label not checked | Yes if shown as a Canadian price |
| 23 | All three repos pushed. Websites now deployed via Vercel CLI (website df99828, vendor 234ae60); live checks pass. **Pushing to GitHub no longer deploys the sites**: each site change needs a manual `vercel --prod` | Verified live (per other agent) | Deploy by hand after each site change |
| 24 | Account deletion: pending requests are deleted; completed ones are kept with user_id and shopper reply removed (`purge_user_personal_data`). Delete-modal copy must not say all requests are deleted | Code confirmed | Yes (honesty) |
| 25 | Part D v3 proposed: guests are rate-limited by keyed IP hash + install ID. Must deploy in this order: secret, then SQL, then function. IP processing must be in the privacy policy before it goes live | Proposed | — |
| 26 | Jev copy check (60 noul calls, jev-1.13.0 instead of the pinned 1.14.0): terms.html:507 footer still says "price match" / "loved from coast to coast"; vendor `wantsMatched` FR still "Prix concurrentiel"; hero claims "helps you claim the lowest price" and FR uses "Scannez/scanne"; `reassureText` says four retailers were compared every time; privacy promises verified parental consent for under-14s with no flow found | Jev + review | Yes (copy, honesty) |
| 27 | Copy round 2 committed locally: matcha 80666b1, vendor b99f4ad, website 9400d4f. Left: "average" wording in `bestPrice.generic*` and vendor `averageMarketPrice`; terms.html:7 head. Anon key in `lib/supabase.ts` is role `anon` (scanner false positive). Pushing matcha triggers only CI audit (no deploy). Felipe's Jev MCP entry is pre-existing: Vercel gateway, jev-1.13.0 (jev-1.14.0 is available) | Verified | Small copy fixes |
| 28 | Part D-lite committed e1ee927 (diff reviewed; IP hashing deferred). Part B (Matcha Review Store: review_only flag, review_access allowlist, no Test Vendor fallback, limits skipped for reviewers) approved to apply after login only if the live definitions match the Oct snapshot; client 4ecb709 must ship in build 36. Lawyer packet in matcha 55c3ff2 | Committed locally | Needs login |
| 29 | Vercel fixed via CLI deploys. Free (Hobby) plan can't auto-deploy from the Kidvy-App-Inc org repos, so Git auto-deploy is off for good unless the plan is upgraded | Done 2026-12-03 | None (watch for drift between repo and live site) |
| 30 | Demo accounts: shopper review@getmatcha.ca (UID 1e3ee762-0567-41d7-a4f4-4da0f6f664f8) exists. getmatcha.ca has no mailboxes: review@ and reviewer@ receive no mail (no email password reset; reviewer@ typo account to delete). Review vendor pending: reviewstore@getmatcha.ca works only if the vendor dashboard has password sign-in; if it's OTP/magic-link only, use a real Kidvy inbox. App login: one-time codes for normal users; review@getmatcha.ca gets a password field (hardcoded in AuthScreen.tsx). Disclose in review notes (2.5.19); confirm password sign-ups are disabled | Supabase login + link done | Vendor UID, then "Start the sequence" (Part B needs it) |
| 31 | BarcodeLookup paused (2026-12-05). Replacement research: no official Canadian retail price API exists; product-info only options from ~$10-25/mo (unverified). Open Food Facts: ODbL attribution needed on App Store page, custom User-Agent required, per-IP rate limits (server-side calls share IPs) | Researched | Check OFF attribution + User-Agent before submit; run 50-barcode hit-rate test |
| 32 | 2026-12-05 TestFlight review: Part B found live (review store email NULL, who applied it unconfirmed); EAS builds 36 and 37 already exist, so the **next build is 38**; BarcodeLookup not actually paused (7 calls in Dec). Speed-mode fixes 1-8 sent to Antigravity | Reported by Antigravity | Verify Part B script + builds 36/37 commits; build 38 after confirmation |
| 33 | 2026-12-05 proof: lookup-product v9 (8bf9c74, Part D-lite) + check_and_log_anon_scan live (service_role only); notify-retailer v9/notify-waitlist v6 still Oct (71db98a), 84044ff not deployed; info_source reverted (4c84876), column absent in prod; Review Store hidden from normal users; match_requests has no INSERT policy (RPC only). main 13 commits ahead, unpushed. 429 smoke test not run | Raw output reviewed | Deploy notify-*, 429 test, cron check, privacyManifests commit, push, build 39 |
| 34 | 2026-12-05: notify-retailer v10 / notify-waitlist v7 deployed (84044ff); guest 429 smoke test PASS (11th = ANON_LIMIT_REACHED); privacyManifests e97eb1c; copy 368b521; main pushed 652a8cb..368b521, CI green. cleanup-anon-rate-limits runs daily 03:00 UTC, so rows can live ~48h: move to hourly | Verified raw output | Build 39 from 368b521, TestFlight, review notes, ASC labels |
| 35 | Build 39 (1.0.2, 368b521) FINISHED and verified in .ipa: 6 privacy manifest types, only camera + when-in-use location keys, FR strings translated; cron hourly confirmed. ITMS-90725 = SDK warning only: from April 2027 builds need Xcode 27 (upgrade Expo SDK from 54) | Verified | TestFlight checklist, ASC labels/description/screenshots, review notes, submit |
| 36 | Build 39 TestFlight: reviewer flow works; 'Recommended' badge overlapped radio + title misaligned on review-store request screen. Fixed with 1.0.3 queue (Online price / Your shelf price / Possible saving / 24h copy / usesNonExemptEncryption) + points refresh: main 368b521..8729e73 pushed, CI green. Submit build 40, not 39 | Verified | Felipe builds 40; TestFlight; ASC screenshots from 40; submit |
| 37 | 2026-12-08: v1.0.3-queue (unpushed) 6f1fbf3 copy + 5520b5a migration FILE ONLY `20261207000000_award_scan_points_24h_dedupe.sql` (scan points once per user+barcode per 24h, advisory lock; prod def backed up in file). Menu labels Profile → My requests / Profil → Mes demandes confirmed. Open checks before applying: scan_history DELETE policy (delete+rescan bypass), client "+10" toast after scan, points_ledger index. Server-only change: apply after 1.0.2 approval with Amy OK. Checks done: scan_history has no DELETE/UPDATE policy (bypass closed); index idx_points_ledger_user_reason_created added (680f780, file only); ResultsScreen bestPtsBadge "Points earned for scanning" is unconditional → SQL must ship WITH the 1.0.3 client fix (badge only when ledger row exists), never before. Client fix b5cffbb (badge only when ledger row exists; fetchPoints after saveScan; points_ledger SELECT own-rows RLS confirmed). Guests never see bestPtsBadge on main (build 40 OK). CORRECTION: no build 40 exists on EAS; 8729e73 = 1.0.2 (41), EAS id c2f7af45, delivered to ASC 2026-12-07 → SUBMIT BUILD 41. Badge stays hidden on null/error (confirmed). Vendor dashboard matcha-vendor.vercel.app/login, email+password; Approve/Decline adjustment closes request; no email fires on response. 2026-12-08 15:19 UTC: 3 review@ requests approved by Felipe; 0 pending VERIFIED. Left: FR/iPad/guest-limit checks on 41, ASC metadata, notes, submit 41. |
| 38 | 2026-12-10: ASC listing check (Jev, other session): prior rejection Sep 14 = 5.1.1 (account required to scan) → addressed by guest scans in 41. MUST FIX before submit: EN+FR descriptions say "We don't track your location / don't collect GPS coordinates" but app sends coordinates and privacy manifest declares PreciseLocation → reword (used while in use, not stored, not tracked) and make ASC App Privacy list Precise Location (not linked, app functionality, no tracking); iPhone screenshots incomplete; FR keyword "odebarres" → "codebarres". DONE 12-10 (Felipe's Claude): descriptions reworded (export kept; Export My Data exists in 41), codebarres, App Privacy published with Device ID + Precise Location, 4 screenshot sets, build 41 attached. Amy+Felipe DECIDED: keep ASC version record 1.0.0 (binary 41 says 1.0.2). Review-notes "three earlier approved requests" sentence → reword to "earlier test requests" (count changes if Felipe tests again). Gate left: Felipe TestFlight tests on 41, then Resolution Center reply + Update Review. |
| 39 | 2026-12-10: SUBMITTED. All build 41 tests passed (Felipe + Amy); Resolution Center reply posted ("…An account is only needed to see prices and send price adjustment requests…"); Update Review clicked → "Resubmit to App Review" ~12:05 PM ET → ASC status **Waiting for Review**; reply posted 12:04 PM under Sep 7 thread (9e07e313); MANUAL release selected (someone must release after approval); reviews slower Dec 18–25 (version 1.0.0, build 41, 8729e73). Option A kept (guests scan, prices need sign-in); if Apple flags price-gating under 5.1.1(v), fix = show prices to guests within 10 scans/24h (option B, Amy+Felipe decide BarcodeLookup cost). Freeze until decision: no review@ requests, no prod changes, BarcodeLookup stays active. After approval: 1.0.3 (queue + scan-points SQL with client fix), Expo SDK for Xcode 27 before Apr 2027. |
| 40 | 2026-12-12: APPROVED by App Review (1.0.0, build 41; user-reported). Manual release: someone must press "Release this version" unless already done. Freeze lifted after release. Next: release + verify live listing (CA store, EN/FR), then 1.0.3 (6f1fbf3, 680f780 SQL + b5cffbb client together), lawyer packet, delete reviewer@getmatcha.ca (Amy), BarcodeLookup post-launch decision, Part D IP limit after privacy-policy line, Expo SDK for Xcode 27 before Apr 2027. |
| 41 | 2026-12-12: RELEASED and LIVE on the App Store (1.0.0, build 41; user-reported). Store link: not yet recorded. Freeze lifted. Keep review@ + Matcha Review Store for future reviews. Launch-day check pending (EN/FR listing, store install, guest scan, real email-code sign-in). Next: 1.0.3, lawyer packet, delete reviewer@getmatcha.ca, BarcodeLookup decision, /support page, Part D, Expo SDK before Apr 2027. |
| 22 | `notify-retailer` fix applied locally, `deno check` passes; deploy blocked (no `supabase login`); not committed. FR name still uses `product_name` (no FR column known) | Applied, not deployed | Yes, until deployed |

## Decisions (Amy)
| Date | Decision |
|---|---|
| 2026-12-03 | Review path: a real "Matcha Review Store" retailer that only the review account can see or route to, from any location; documented in the review notes (2.5.19). `allow_test_fallback` goes to false; Test Vendor is deactivated, not renamed. |
| 2026-12-03 | Best Buy US API price (`lookup-product` Step B) is removed, with its secrets and any policy mention. BarcodeLookup's Canadian Best Buy store price (line 297) stays. |
| 2026-12-03 | Approved: push `matcha` 71db98a and `matcha-website` 22222d2 (the website push may redeploy the live site). |

## Apple changes since the review baseline (June 8, 2026)
Checked 2026-12-03 on developer.apple.com. Guidelines now read "Last Updated: October 16, 2026". `apple-checklist.md` in `matcha-antigravity-review` is behind; read the live clause text before any verdict.

| Change (Apple news, 2026-10-16) | Matcha impact |
|---|---|
| 2.5.19 new: hidden, dormant or undocumented features (formerly in 2.3.1). Adding features not in the reviewed version risks removal from the store and the program. | The `review@getmatcha.ca` password step must be in the review notes. Cite 2.5.19, not 2.3.1(a). No flags that switch features on after approval. |
| 1.2 clarified: which content and app types it covers; Code of Conduct risk for missing safeguards. | Re-read for item 8. |
| 2.3.14 new: creative assets. | Clause text not read yet. Read before changing screenshots or previews. |
| 3.1.1(a) reworded (external purchase links). | Shopper app has no purchases. Low. |
| Developer Program License Agreement updated 2026-10-13. | Must be accepted in the developer account; an unaccepted agreement can block uploads. |
| News 2026-10-05: "Prepare and submit your apps for iPhone Duo". | Not read. Check for new screenshot or layout requirements. |

## Evidence to ask for (answers "where are we")
1. App Store Connect: version, build number and status of the latest submission; the latest rejection message verbatim.
2. `git log --oneline -15` and `git status --short` from each of the three repos.
3. EAS: latest build number, image and date.
4. `node scripts/audit/run-all.mjs` and `npx tsc --noEmit` raw output.
5. Scratch prebuild proof: `plutil -p` of Info.plist, `fr.lproj/InfoPlist.strings`, `PrivacyInfo.xcprivacy`.
6. `lookup-product`: the lines that build the Best Buy price and its label.
7. Agreements page in the developer account (DPLA accepted?).

## Tools
- `python3 scripts/matcha_copy_lint.py FILE...` (or stdin): flags banned copy in EN and FR. Passing is necessary, not sufficient.
- Agents: `matcha-evidence-auditor`, `matcha-apple-review`, `matcha-security-redteam`, `matcha-privacy-legal`, `matcha-copy-fr`. Run them in parallel on the same pasted material, then merge into the `matcha-antigravity-review` output format.
