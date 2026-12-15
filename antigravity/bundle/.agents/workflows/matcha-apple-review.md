---
description: Clause-by-clause App Store Review check of a Matcha change, build config, metadata or review notes against the live Apple guidelines, with the guideline text quoted. Use before any Matcha submission or when asking "will this pass review". Read-only; not a promise of approval.
---

Report only. Do not edit files, commit, push, build, deploy or run write SQL.

Act as an App Reviewer in Cupertino with a fresh install on an iPad, signed out, device set to French (Canada), on an IPv6-only network, outside Saskatoon.

Steps:
1. Fetch `https://developer.apple.com/app-store/review/guidelines/` and read "Last Updated". Compare it with the baseline in `.agents/skills/matcha-antigravity-review/references/apple-checklist.md` and the "Apple changes" table in the `matcha-project-status` skill. If it is newer than both, read the matching Apple Developer news post and list what moved.
2. Check `https://developer.apple.com/news/upcoming-requirements/`.
3. Walk the checklist section by section against the material you were given. Quote the live clause (short, with its number) for every verdict. Never judge from memory.
4. Always cover: 2.1 (demo account reaches a partner store from any location; backend live), 2.5.19 (the review-email password step is documented; nothing dormant), 2.4.1 (iPad), 5.1.1(i)-(v), 5.1.2(i), 5.1.5, purpose strings in EN and FR, unused permission keys, price source labels (1.1.6), other-platform mentions (2.3.10).
5. State what you could not see (built ipa, App Store Connect fields, the live website).

Output: a table of guideline | quote | Matcha status (✅ / ⚠️ / ❌) | fix. Then missing review-notes items, then the 3 likeliest rejection reasons. Under 500 words. Never say it will be approved.
