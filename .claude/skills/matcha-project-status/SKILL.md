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

## Open items (status unknown since the date shown)
| # | Item | Since | Blocks submit? |
|---|---|---|---|
| 1 | English purpose strings in the resolved plist said "price match" / "price-match request" (copy rule: "price adjustment") | 09-07 | Yes |
| 2 | "Always" location keys present in plist and `fr.json`; expo-location re-adds them unless the plugin option is `false` | 09-07 | Yes (unused permission) |
| 3 | 5 files changed unasked: `App.tsx`, `ShelfPriceModal.tsx`, `MatchHistoryScreen.tsx`, `MatchRequestScreen.tsx`, `ResultsScreen.tsx` | 09-07 | Yes, until diffed |
| 4 | iPad pass and gate-screen wrap check | 09-07 | Yes (2.4.1) |
| 5 | Best Buy **US** price × 1.38 shown as "~Best Buy Canada" | 09-17 | Yes (hard stop) |
| 6 | Guest scan cap bypassable: install ID is client-supplied, no per-IP limit | 09-17 | Risk |
| 7 | Review account cannot reach a partner store outside Saskatoon without a review-only path | 09-17 | Yes (2.1) |
| 8 | `shopper_reply` / `retailer_reason` free text: UGC decision under 1.2 | 09-17 | Decision |
| 9 | `app.json` diff showed `buildNumber` "1" while facts say Build 34 | 09-07 | Confirm |
| 10 | `app_config.allow_test_fallback = true` in production (test store reachable; server flag that changes app behaviour, see 2.5.19) | 12-03 report | Yes (hard stop) |
| 11 | `matcha-website` 1 commit ahead of origin since 09-16: legal pages for guest scanning and account purge may not be live | 12-03 report | Yes, until confirmed in browser |
| 12 | `notify-retailer` email: `current_price` / `match_price` inverted, French says "égalisation" | 12-03 report | Live defect |
| 13 | `match_requests.status` has no CHECK constraint | 12-03 report | Risk |
| 14 | Local and production migration histories diverged | 12-03 report | Blocks any migration |
| 15 | Package 3 decisions (5) pending; items 1, 2 and 4 reported fixed in September commits but not proven from a prebuild or ipa | 12-03 report | Decision |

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
