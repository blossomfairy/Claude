# Diff checklist

Run every item that applies. Anything unanswered is ⚠️.

## All diffs
- "Before" text is verbatim, with file:line, re-read this session, and matches earlier quotes of the same lines.
- No `...`, placeholders, or "unchanged" markers inside proposed code.
- The diff changes only what was asked; no silent refactors.
- Type check passes (`npx tsc --noEmit`), output shown.
- Every touched JSON file still parses (show `node -e "JSON.parse(...)"` output).
- `git status` shown before and after.

## React Native / UI
- Handlers wrapped: `onPress={() => fn()}`, never a bare conditional function reference.
- Variables used (e.g., `session`) are actually in scope in that component.
- Guest (`!session`) and signed-in states both handled; no dead ends; Cancel returns to where the user was.
- Works at iPad sizes and in landscape if `supportsTablet` is true; text doesn't overflow in French.
- No "coming soon", TODO, lorem, test barcodes, test vendor names, or debug UI reachable.
- No mention of Android, Google Play, or other platforms in UI.
- No links to vendor sign-up, pricing, or dashboard inside the shopper app.
- Accessibility labels on new buttons and images.

## Copy (every string)
- EN and FR changed together; French is natural Canadian French and grammatically correct.
- Terminology: "price adjustment" / "ajustement de prix"; "numérisation".
- No absolutes; no unverifiable claims; no "free" wording that implies a paid tier.
- Meaning checked in the place the string renders (not just the key name).

## Config (`app.json`, `eas.json`, plugins, `locales/ios`)
- Proven with a scratch `npx expo prebuild --platform ios --no-install --clean` using the real config, plus `plutil -p` on generated Info.plist, `InfoPlist.strings` (fr), and `PrivacyInfo.xcprivacy`.
- Purpose strings specific and present in EN and FR; no unused permission keys (Always location, photos, microphone, contacts, tracking).
- `ITSAppUsesNonExemptEncryption` false; `NSAllowsArbitraryLoads` false; no `UIBackgroundModes` unless justified.
- Build image pinned; build number correct.
- Secrets never in `app.json` / `eas.json` committed content.

## Edge functions
- JWT handling explicit (`verify_jwt` setting reported); anonymous path validated separately.
- Input validated (barcode format, UUIDs, lengths, enums).
- Rate limit / cap checked before any external or paid call; concurrency considered.
- Guests never trigger paid or quota-limited sources.
- No logging of email, coordinates, tokens, install IDs, or request bodies.
- Third-party text (product names, replies, store names) HTML-escaped before emails.
- Errors don't leak internals to clients.
- Cache writes can't be poisoned by guest or malformed requests.

## Database (SQL / migrations)
- Written as a migration file; nothing run against production without approval.
- Full current definition backed up (`pg_get_functiondef` / `pg_get_viewdef`) and saved before any replace.
- `LANGUAGE sql` functions stay sql unless there's a reason; plpgsql functions checked for column-name collisions with RETURNS TABLE.
- SECURITY DEFINER only with `SET search_path = ''`, schema-qualified names, `REVOKE ALL ... FROM public, anon`, minimal GRANT.
- No SECURITY DEFINER views.
- RLS enabled on every new table; policies listed with command, roles, USING, WITH CHECK.
- Grants shown before and after.
- Rollback SQL included.
- Linted against a local shadow database; `supabase db lint` / Advisors output shown.

## Build and release
- The `.ipa` from EAS inspected (`unzip -l`, `plutil -p` on Info.plist and PrivacyInfo.xcprivacy).
- Test plan attached to the approval (guest, signed-in, French, denied permissions, iPad, offline, deletion, review account at a US location).
