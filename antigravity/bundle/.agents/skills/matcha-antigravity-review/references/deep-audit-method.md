# Deep audit method (finding the needle)

Most missed issues are not hard — they're unlooked-at. This method makes coverage explicit so gaps are visible.

## 1. Enumerate before judging
Build complete lists first, then review each entry. Never review "the important parts".
- Every file changed, every function touched, every string key, every SQL object, every config key.
- Every screen × state (guest, signed-in, loading, empty, error, offline, permission denied, iPad, landscape, French).
- Every outside call, every table written, every field shown to someone else.
- Every claim in legal pages, website, store listing, and in-app copy.
Ask Antigravity for these lists with counts. A list without a count cannot be checked for completeness.

## 2. Coverage accounting
End every review with: `Reviewed X of Y items. Not reviewed: [list + reason].`
Unreviewed items are ⚠️, never silently passed.

## 3. Multiple passes, one lens each
Reading once for everything misses things. Do separate passes:
1. **Correctness** — does the code do what the claim says? Trace the exact path with line numbers.
2. **States** — every screen × state from step 1.
3. **Data** — what's collected, sent, stored, shown, logged, retained.
4. **Rules** — Apple clause by clause (apple-checklist.md), then Law 25 / PIPEDA / Bill 96 / CASL / Competition Act.
5. **Security** — attacker view (security-checklist.md).
6. **Words** — every EN and FR string read in context: meaning, grammar, terminology, absolutes, honesty.
7. **Consistency** — cross-source check (step 4).
8. **Regression** — what else calls or depends on the changed code?

## 4. Cross-source consistency (the richest source of needles)
Compare the same fact across sources. Any mismatch is a finding.
| Fact | Sources to compare |
|---|---|
| Guest scan limit | code constant, error message, Terms, review notes, decision record |
| Data collected | code, DB schema, privacy policy, App Store labels, privacy manifest, in-app disclosures |
| Price sources | edge function, UI labels, website, Terms, privacy policy |
| Location timing | code trigger points, purpose strings, privacy policy |
| Points per scan | client constant, server award, UI, website |
| Company identity | App Store Connect, policy address, Terms, website footer |
| Terminology | EN keys vs FR keys vs website vs emails |
| Build config | app.json vs prebuild output vs built .ipa |
Also compare Antigravity's quotes of the same lines across turns — drift means a fabricated "current code".

## 5. Trace, don't trust
For any claim ("capped before paid calls", "not stored", "only for guests"), require the full code path from entry to exit with line numbers, including early returns, error branches, and finally blocks. Check what happens on error, on timeout, on concurrent calls, on retry.

## 6. Hunt for absence
Search for what should exist and report when it doesn't: RLS on a new table, a REVOKE after a SECURITY DEFINER, a French string for each English one, an escape before HTML, a rate limit before a paid call, a backup before a replace, attribution for licensed data, a rollback script, a test for the change.

## 7. Boundaries and negative cases
Test values at and around limits: 0, 1, limit−1, limit, limit+1, empty string, very long string, emoji, accented French text, null, wrong type, malformed barcode, expired token, deleted user, two devices, clock skew, midnight rollover of a 24-hour window.

## 8. Numbers reconcile
Any count or amount appearing twice must match (quotas, caps, radii, TTLs, prices, points, build numbers, dates). Recompute derived numbers (e.g., calls per month from calls per day).

## 9. Invariants
Write down what must always be true and check each change against it:
- Guests never trigger paid providers.
- No personal data leaves to a new party without disclosure.
- Every displayed price names its true source, region, currency, and age.
- Nothing reaches production without approval and a backup.
- French is never behind English.

## 10. Red-flag phrases from Antigravity
Treat these as prompts to dig: "confirmed", "verified", "no changes needed", "architecture verified", "used legitimately", "automatically satisfies", "should work", "similar", "etc.", "and others", "...". Ask for the proof behind each.

## 11. Self-check before answering
- Did I quote the rule text I relied on?
- Did I state what I could not see?
- Did I revisit any earlier verdict this new information affects?
- Did I include a coverage line?
