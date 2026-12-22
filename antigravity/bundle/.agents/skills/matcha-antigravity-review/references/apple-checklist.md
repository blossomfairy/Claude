# Apple App Review checklist for Matcha

Baseline: App Review Guidelines "Last Updated: June 8, 2026". Upcoming requirements page checked Sept 17, 2026.

> Update 2026-12-03: Apple's guidelines now read "Last Updated: October 16, 2026" (new 2.5.19 and 2.3.14; 1.2 and 3.1.1(a) changed). See the "Apple changes" table in the `matcha-project-status` skill and read the live clause text before any verdict.
If Apple's page shows a later date, read the matching Apple Developer news post and update this file before relying on it.

Status column is a snapshot — re-verify each time.

## Contents
1. Before You Submit
2. Safety (1.x)
3. Performance (2.x)
4. Business (3.x)
5. Design (4.x)
6. Legal and privacy (5.x)
7. Platform requirements (outside the guidelines)
8. App Store Connect fields
9. Review notes template

## 1. Before You Submit
| Requirement | Matcha check |
|---|---|
| Test for crashes and bugs | Real iPhone and iPad on current iOS; TestFlight build that will be submitted |
| Metadata complete and accurate | Description, screenshots, labels match the build |
| Contact info up to date | App Store Connect contact reachable |
| Full access: demo account or full demo mode for account-based features | `review@getmatcha.ca` works; review account can reach a review-only partner store from any location; survives account deletion |
| Backend live during review | Supabase up; BarcodeLookup breaker not near 4,950; UPCitemdb quota; Resend working |
| Explain non-obvious features in notes | Guest cap, password path for review email, store requirement, partner model |

## 2. Safety
| Guideline | Risk for Matcha | Check |
|---|---|---|
| 1.1.6 False information and features | Prices labelled with the wrong store/country; placeholder stores | Every price shows true source, region, currency, age; no Test Vendor |
| 1.2 User-generated content | `shopper_reply` (shopper → retailer) and `retailer_reason` (retailer → shopper) are free-text messages | Decide whether this counts as UGC; if so: filtering, report mechanism, block ability, published contact info. At minimum: length limits, profanity filter, report option, retailer removal path |
| 1.5 Developer information | Support URL and in-app contact | Support page exists; info@kidvy.com reachable in app |
| 1.6 Data security | See security-checklist.md | — |
| Intro: kid and teen safety | Terms allow 14+ | Age rating honest; nothing aimed at kids |

## 3. Performance
| Guideline | Check |
|---|---|
| 2.1(a) Final version, no placeholder text, functional URLs, demo account, backend on | No "coming soon"; no test data; privacy/terms/support URLs load in EN and FR |
| 2.1 on points | Points with no redemption must not read as an unfinished feature; avoid "rewards coming soon" in-app |
| 2.3 Accurate metadata incl. privacy information | Labels, description, screenshots match build |
| 2.3.1(a) No hidden/undocumented features; no misleading marketing **inside or outside the App Store** | Review-email password step documented in notes; website claims (retailers checked, "loved coast to coast") must be true |
| 2.3.3 Screenshots show app in use | Not login or splash screens |
| 2.3.6 Honest age rating answers | New questionnaire completed; aligns with Terms minimum age |
| 2.3.7 Unique name, no trademarks in keywords/subtitle, no unverifiable claims | No Walmart/Amazon/Best Buy/Canadian Tire in keywords; subtitle factual |
| 2.3.8 Metadata fits 4+ | — |
| 2.3.9 Rights to screenshot materials; fictional account data | Product images and brands in screenshots licensed or generic; no real user data |
| 2.3.10 No other platforms | No Android/Google Play text in app or metadata |
| 2.3.12 What's New text | Describes guest mode and changes specifically |
| 2.4.1 iPhone apps should run on iPad | If `supportsTablet`, full iPad and window-resizing test |
| 2.5.1 Public APIs, current OS | Built with required SDK |
| 2.5.2 No downloaded code changing features | No OTA (expo-updates not installed) |
| 2.5.5 IPv6-only networks | Test on an IPv6/NAT64 network |
| 2.5.14 Consent and visible indication when using the camera | Permission prompt + visible camera preview while scanning |
| 2.5.16 Notifications related to app | If push is added later: relevant, not marketing |

## 4. Business
| Guideline | Check |
|---|---|
| 3.1.1 IAP for unlocking digital features | Shopper app has no purchases; points never unlock paid digital content |
| 3.1.3 / 3.1.1(a) No calls to action for outside purchase | No vendor pricing or sign-up links in shopper app |
| 3.2.2(v) No arbitrary restriction by location | Canada-only storefront is fine; in-app features limited only by real partner availability |
| 3.2.2(x) Don't force ratings/reviews | Points for scanning are fine; nothing requires a rating |

## 5. Design
| Guideline | Check |
|---|---|
| 4.1 Copycats / other developers' brands | Name and icon original; no retailer logos without permission |
| 4.2 Minimum functionality | Guest experience must be genuinely useful |
| 4.3(b) Not indistinguishable from existing apps | Review notes explain the difference: price adjustment requests routed to local partner retailers |
| 4.5.4 Push notifications | Not required; no marketing without opt-in |
| 4.8 Login services | Email OTP only → no extra login service needed; if Google/Facebook login is ever added, Sign in with Apple (or equivalent) required |

## 6. Legal and privacy
| Guideline | Check |
|---|---|
| 5.1.1(i) Privacy policy link in App Store Connect and in app; identifies all data, how collected, all uses; **confirms third parties give the same or equal protection**; retention/deletion; how to revoke consent | Policy lists every source and recipient (Supabase, Resend, OFF, UPCitemdb, BarcodeLookup, Best Buy if kept, **partner retailers**); explicit equal-protection statement |
| 5.1.1(ii) Consent for collection **even if anonymous**; easy withdrawal; purpose strings complete | Guest data (install ID, scans) — consider an explicit acknowledgement before first scan rather than only a passive consent line; withdrawal path described (delete app / delete account) |
| 5.1.1(iii) Data minimization | No extra fields collected |
| 5.1.1(iv) Respect permission settings; offer alternatives when denied (e.g., manual address when Location declined) | Store selection works without location (manual/province picker); camera-denied path offers manual barcode entry |
| 5.1.1(v) No login for non-account features; in-app account deletion | Scanning, product info, **and prices** available to guests; login only for requests, history, points; deletion in app |
| 5.1.1(viii) No compiling personal info from other sources | — |
| 5.1.1(x) Basic contact info only when optional or feature-required | Email required only for account features |
| 5.1.2(i) No sharing personal data with third parties without disclosure and explicit permission; don't require system features (e.g., location) to access functionality | Request screen states what goes to the retailer (product, prices, stores, reply, account ID) before Send; location never mandatory for a request |
| 5.1.2(ii) No repurposing without consent | Quoting feedback publicly or selling insights needs consent |
| 5.1.2(iii) No profile building / re-identification | Install ID never combined with IP or device traits to identify users |
| 5.1.4 Kids | Not targeted at children; comply with privacy law for 14–17 users |
| 5.1.5 Location only when relevant; notify and obtain consent; explain purpose in app | Short in-app explanation before the system prompt; When-In-Use only |
| 5.2.1 No third-party trademarks without permission | Retailer names used factually only; no logos |
| 5.2.2 Permission to display third-party service content; authorization on request | Written terms on file for OFF (ODbL/CC BY-SA attribution), UPCitemdb, BarcodeLookup, Best Buy |
| 5.2.4 No implied Apple endorsement | — |
| 5.6 Code of conduct: no manipulation, no forcing unnecessary data | Guest-cap wording neutral |
| 5.6.2 Accurate developer identity | Seller Kidvy App Inc.; address in policy matches official records |

## 7. Platform requirements (outside the guidelines)
- SDK: since April 28, 2026, Xcode 26+ with iOS 26 SDK.
- Age rating: updated questionnaire required (deadline Jan 31, 2026).
- Privacy manifest with required-reason APIs (since May 1, 2024) — also declare collected data types and tracking = false.
- Updated Developer Program License Agreement (June 8, 2026) accepted in the developer account.
- Export compliance: `ITSAppUsesNonExemptEncryption` false.
- EU DSA trader status only if distributed in the EU (Matcha is Canada-only).

## 8. App Store Connect fields
- Availability: Canada only.
- Privacy Policy URL (EN and FR localizations), Support URL, optional Marketing URL.
- French (Canada) localization of name, subtitle, description, keywords, screenshots.
- Privacy labels: email (linked, app functionality), user ID (linked), product interaction / scan history (linked), other user content — request replies and feedback (linked), device ID (not linked), precise location only if retained anywhere beyond real-time use, no tracking.
- Age rating, category, copyright "2026 Kidvy App Inc.", review contact, demo account.

## 9. Review notes template
- What the app does and how it differs from price-comparison apps (4.3(b)).
- Guest mode: scanning, product info, cached prices; limit of N guest scans per day for abuse protection.
- Account-based features only: price adjustment requests to a store under the shopper's identity, request history, loyalty points.
- Demo account and how it signs in (password step for this email only).
- Review store: available to the review account from any location; how to submit a request end to end.
- How the previous rejection was fixed (quote the guideline).
- Link to a demo video.
