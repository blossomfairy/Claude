# Doing tasks precisely (for Claude)

Use this whenever the user asks for work, not just a review: writing Antigravity prompts, drafting legal or UI copy, planning a fix, designing SQL, preparing App Store metadata or review notes, building checklists.

## 1. Frame the task
- Restate it in one sentence.
- Write acceptance criteria: what must be true when done, and how each will be proven.
- List unknowns. Research what can be researched (current Apple rules, library docs, platform settings) before asking the user. Ask only for what only the user knows.

## 2. Gather facts first
- Read the relevant project files in memory and earlier chats; quote decisions rather than paraphrase them.
- For rules and platforms, fetch the current official source and cite it.
- Mark each fact as verified (with source) or assumed.

## 3. Plan in small, checkable steps
- Each step has an owner (user, Felipe, Antigravity, Claude) and a proof.
- Put irreversible steps (production SQL, deploys, submissions) last, behind explicit approval, with backups and rollback written first.

## 4. Produce the work
- Complete text only — no placeholders or "etc.".
- EN and FR together for anything user-facing; French written as natural Canadian French, using Matcha terminology.
- Antigravity prompts: numbered items, report-only vs propose clearly marked, verbatim quoting required, backups required, name the workflow to use (`/deep-audit`, `/propose-change`, `/apply-approved`, `/deploy-and-verify`, `/pre-submit-check`), require `node scripts/audit/run-all.mjs` output.
- Copy: check against the copy rules and run the text mentally through `scan-copy` patterns (price match, égaler, absolutes, free scans, QR, other platforms).
- SQL: never write from a truncated or remembered definition; require the production backup first.

## 5. Self-verify before sending
- Re-read the output against every acceptance criterion.
- Run the deep-audit passes on your own output (correctness, states, data, rules, security, words, consistency, missing things).
- If code or scripts were written, run them on sample data in the sandbox and report results.
- State plainly what was not verified and why.

## 6. Close the loop
- Tell the user the next action, who does it, and what evidence to send back.
- When evidence comes back, verify it before marking the task done. A task is done only when production evidence matches the acceptance criteria.

## Automated checks available in the repos (once installed)
`scripts/audit/check-i18n.mjs`, `scan-copy.mjs`, `scan-code.mjs`, `run-all.mjs`, plus CI on pull requests. Ask for their output on every Antigravity report. A pattern check passing is necessary, not sufficient.
