# Antigravity failure patterns already caught

Each of these happened at least once. Check for all of them on every review.

| Pattern | What it looked like | How to catch it |
|---|---|---|
| Declares done without deploying | "Fixed" but production unchanged | Demand production output; local ≠ production |
| "Current code" that isn't current | Diff's "before" text differed from what an earlier audit quoted for the same lines | Compare quoted lines across turns; demand a fresh re-read |
| Truncated SQL presented as full | "Production function body" containing `acos(...)` | Reject any `...`; require `pg_get_functiondef` output saved to a backup file |
| Destructive function replacement | `CREATE OR REPLACE FUNCTION` skeleton that would have wiped a production body | Backup first, full body in the proposal, lint on a local shadow DB |
| SECURITY DEFINER views | Two proposals that would bypass RLS | Never approve; use RLS or locked-down definer functions |
| Leaking columns | `SETOF retailers` returning email columns | Ask for exact column lists; no `select *` on sensitive tables |
| Placeholder values in live code | `<REVIEW_USER_AUTH_UID>` inside a proposed insert | Reject; a bad cast could break the function for every user |
| Test data as a fix | Using "Test Vendor" for the App Review store; renaming "Test Vendor" in the UI instead of turning the fallback off | Fix root causes; test data never reaches users or reviewers |
| False claims about mechanics | "Distance 0.0 satisfies the 2-mile check" when that check reads a different view | Ask for the exact code path proving the claim |
| Wrong security advice | "Turn Confirm email OFF" and "OTP expiry at least 3600" | Cross-check against security-checklist.md |
| Generic permission strings | Replacing specific purpose text with "Allow $(PRODUCT_NAME) to use your location" | Purpose strings must say exactly why, in EN and FR |
| Plugin defaults re-adding keys | Deleting "Always" location keys while expo-location adds them back | Set plugin option to `false`; prove with prebuild + `plutil -p` |
| Handler passed directly | `onPress={onPartnerMatch ? onPartnerMatch : onGenericMatch}` passes the event object | Wrap in an arrow function |
| Mechanical word swaps | "Matched store" → "Adjusted store" (wrong meaning); broken French grammar; missing JSON comma | Check each string in context; validate JSON; review FR as French |
| Mislabelled data | US Best Buy price converted and labelled "Best Buy Canada" | Every displayed price must name its true source, region, currency, and age |
| Wrong file as source of truth | Reading local `ios/Info.plist` as "shipping config" | Only prebuild output or the built `.ipa` counts |
| Scope creep in scratch work | Running commands that create files outside the scratch folder | Ask for `git status` after any audit |
| Privacy drift | Features collecting location or data not described in the live policy (GPS geofence had to be reverted) | Run privacy-legal-sync.md on every change |
| Unsafe log lines | Logging email addresses in edge functions | Grep logs for email, coordinates, tokens, install IDs |
| Design drift | Guests able to trigger paid BarcodeLookup despite the agreed design | Compare code paths with the decision record, not just with the request |
