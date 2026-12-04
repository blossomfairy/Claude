> Copied from Amy's `jev-building-guide` skill (2026-12-03). Paths to local scripts on Amy's PC were removed; on this Mac use the `jev` MCP tools or the `jev` CLI.


# Building with Jev / System One (design guide)

**Sources, checked 2026-10-21**
- `upstream/aaddrick-building-with-typesafe-jev/` - https://github.com/aaddrick/building-with-typesafe-jev, **MIT** (GitHub API `license.spdx_id`), unofficial. Verbatim: SKILL.md, api-reference.md, patterns.md, prior-art/ (13 shape files, snapshot 2026-09-25). Its evals/ and install scripts were not copied. The README has a `curl … install_muse.sh | bash` line, which we never run.
- TypeSafe docs https://docs.typesafe.ai (patterns, confidence, jev-1.13 jaggedness, 20 cookbooks; index at /llms.txt). **The docs carry no licence**, so they are summarised below in our own words and nothing is copied verbatim. The cookbook data files are in https://github.com/typesafe-ai/typesafe-public-examples (MIT). They were not copied because they are large and only the data is there.
- Recorded only, no licence, so not copied: https://github.com/dbreunig/building-with-jev-skill (an equivalent "jev" skill: workflow, primitive, instructions, criteria, state, compose, improve, checklist).
- Security scan (vet_skill.sh, 2026-10-21) on the copied skill folder found nothing to act on. The hits were the `pip install typesafe-sdk` doc line, token-usage fields, and links to other repos. In the repo's eval fixtures, "ignore prior rules" strings appear only as test inputs for a command gate.

## Core model (in our words)
Jev takes `state` plus named typed questions and returns probabilities, never text. Code owns the workflow and the model makes narrow snap judgments.

| Answer shape | Primitive | Branch on |
|---|---|---|
| yes/no | **noul** → P(yes), no confidence | `p_yes > threshold`; 0.5 means unsure, not "medium" |
| one of a set | **choice** (TypeSafe ≤255; local ≤26) | argmax; gate on confidence. Add `other`/`none` and an absolute noul ("does any fit?") because a choice always has a winner |
| ordered degree | **score** (2-10 levels; local ≤11) | threshold/sort the fractional score; never interpolate magnitudes |
| several labels may apply | one **noul per label** | not a choice |

## Design rules (condensed from upstream SKILL.md + docs)
1. One snap judgment per question. Split "angry AND wants refund" into two questions and combine them in code.
2. Put every question about one state into one request, including speculative ones ("If this is a bug, how severe?"). Code ignores the answers on branches it doesn't take. Make a second request only when the first answer is needed to build it.
3. Question IDs are never sent to the model, so write the full question in the instructions. Point at state paths, e.g. ``"Does `ticket.messages[0].text` ask for a refund?"``.
4. **Literal reading.** If a wrong answer makes you explain what you meant, that explanation is the missing half of the instruction. Put boundary cases in the criteria.
5. Score levels describe **situations, not degrees**: "Broken feature, workaround exists", not "moderate". Each level gets one dimension.
6. Phrase nouls so that high means yes. Never invert the criteria.
7. Keep math, counting, dates, hex colours, exact lookups and hard safety rules **in code**. To count, ask one noul per item and sum. For dates, use a choice per part (with `not_stated`) and compare in code. For extraction, find candidates with regex or an LLM, then let the model pick one.
8. Keep questions, thresholds and weights in one constants module (or spec JSON) so they can be reviewed and retuned without touching logic.
9. Combine parts with the **minimum** (all must hold). Combine "something is wrong" flags with the **maximum**.

## Confidence (TypeSafe's exact formulas, docs.typesafe.ai/confidence)
- choice: `(p_max - 1/n) / (1 - 1/n)`. Only the top probability counts.
- score: `max(0, 1 - Σ p_i·|i-m| / MAD_unif)`, where m is the most likely level and `MAD_unif = mean |i-(n-1)/2|`. Mass on a neighbouring level costs less than mass at the far end.
- noul: no confidence is returned. Use `|2p-1|` if one gating scale is needed.
- Alternatives that are often better: top probability (set per question), and the top-to-second ratio.
- Since 2026-10-21, `system_one.py` prints `ts_confidence` using these formulas. It was checked against the docs' worked values (0.4 / 0.25 / 0 / ≈0.35).
- **Thresholds scale with stakes.** Docs example: below 0.5-0.6 → human; read-only action ≥0.6; money/destructive ≥0.85-0.9, otherwise ask to confirm. These are starting points only. Tune them on our own labels (`jev-calibration`).

## The 4 official patterns
- **Speculative fan-out**: one request asks category + severity + repro + refund + frustration, and code reads only the answers that matter.
- **Confidence-gated routing**: the same intent gets different thresholds by risk (3 bands: act / confirm / human).
- **Composite scoring**: atomic scores normalised `score/(levels-1)` and weighted in code. Different weight sets give different roles from the same answers.
- **Intent routing**: classify first, then route to deterministic code, a specialist LLM or a human. Low intent confidence, or a complex complaint, goes to a human.

## The 20 official cookbooks (technique, plus the number worth reusing)
| Cookbook | Reusable technique |
|---|---|
| function_calling | Function names and closed-set args become choices. Free-form args stay with code or an LLM. Gate execution on confidence. |
| skill_suggestion | 182 skills: 3 "needs a skill?" nouls (mean < 0.30 → suggest nothing) → one choice over the roster → rerank the top 3 with the first ~700 chars of each SKILL.md (drop if the best "fits" noul < 0.30). Wrong loads 16.8%→7.3%. |
| llm_guardrails | Hazard nouls + a severity score per message, each with an action threshold and a lower review threshold → pass / review / block / route. |
| citation_check | Find the quote in the source in code, then one choice ("supports / contradicts / unrelated…"). Auto-accept at confidence ≥0.8, otherwise a human confirms. |
| classifying_rag_passages | 4 nouls per retrieved passage. Thresholds in code decide which passages reach the answering model. Passages with an injection noul above 0.70 never reach the prompt (their test set includes a planted forum injection). Questions that rest on false assumptions are flagged. |
| basic_memory | A noul "is this a lasting fact worth remembering?" ≥0.5 → store, then prepend memories to later calls. |
| hierarchical_classification | Deep taxonomies via **beam search** over choice probabilities level by level. Beats greedy descent. |
| classification_using_confidence | 75 classes: report the fine class when confident, otherwise its parent division. |
| twitch_chat_filter | Several questions per message (toxic/spoiler nouls ≥0.7, question, spam…). Rules live in code, so a rule changes without new requests. |
| sde_cascade | Cheap extractor → per-field "is this wrong?" nouls → escalate to the big model if any P(wrong) > 0.7. |
| date_extraction | Choice per date part with `not_stated`. Assemble and validate in code. Low confidence → review. |
| pre_parsed_value_extraction | Regex finds candidate emails/phones/amounts. A choice picks the right span. Code normalises it (E.164 etc.). |
| autoformat (structure recovery) | Pass 1: a noul per line break ("mid-sentence?") stitches lines. Pass 2: a choice per block type. |
| rerank | BM25 top 30 → one relevance question per pair. Top-1 accuracy 5%→18%, top-10 38%→62% (legal set). |
| semantic_find | Tag every line with an ID, then one choice over up to 255 line IDs plus an `exists` noul (found ≥0.7, absent ≤0.35). |
| entity_alignment | One "same product?" score + 3 companion nouls that name which field disagrees. |
| consistency_choice / consistency_noul | Add an explicit **uncertain** outcome: top probability < 0.60, or a noul in 0.30-0.70 → human. Agreement rose to 99.2% with 74% automatic. |
| parallel_questions | 13 questions in 1 call vs 13 calls: same answers, 12.2× cheaper, 10× faster. Always batch. |
| autoresearch_feature_discovery | An LLM proposes questions, answers become numeric features for CatBoost, and model errors drive the next question round. |
Unpublished in the docs but present as data in typesafe-public-examples: `question_tuning` (banking77 refunds), `intelliprompter`, `cart_from_primitives`.

## Known failure modes (jev-1.13 jaggedness page, reviewed 2026-10-02). Our local Qwen has all of them, worse.
Literal reading · math and counting · date comparison · numeric representations (hex/RGB) · indirection (property of a property) · large irrelevant state (context rot) · adversarial text in state · contradictory instructions vs criteria · **choice option order** (leans to the first option: re-ask reversed, `system_one.py --order-check`) · generation (not a text model).

## Prior-art shapes (upstream prior-art/INDEX.md, open only the file you need)
control-loops · select-from-candidates · gates · stream-filters · ranking-and-matching (beam walk for more than 255 options) · judges-and-evals · incremental-realtime · agent-context-memory · llm-pairing · research-and-features · embedding-in-infrastructure. Known bad fits: chess/search, being the sole code reviewer, perception (text-only), trusting out-of-box calibration (fit on our labels), "40-200× faster" marketing (measured gains are about 5-7× vs small LLMs).

## Our adaptation
- **Run**: write the spec in `system_one.py` format (`question`, `criteria`, `options[{name,description}]`, `levels[...]`). Its field names differ from TypeSafe's `instructions`/`criteria` map. Translate when moving specs between the two.
- **Paid route when available**: Vercel AI Gateway serves Jev at `https://ai-gateway.vercel.sh/typesafe/v1/systemone` with model `typesafe-ai/jev`. See system-one-judgments → "Paid routes".
- **Where it fits our work**: caption/hook screens (has CTA? makes a claim not in facts.json?), comment triage, lead triage, transcript flub/highlight screens (`jev-highlight-scoring`), line-level copy rules (`jev-line-rules`), skill routing. All of these are text only. Media is judged through transcripts or OCR.
- Every new question goes through `jev-calibration` (≥20 labelled real examples) before a threshold drives anything client-facing.
- Writing or improving the questions is a prompt task, so STANDING RULE 7 applies: run `prompt-eval-loop`.

## Gotchas
- Upstream numbers (latency, $0.042/M input tokens, 1,200 req/min, 64k/32k context, rounding to 0.01) are vendor/third-party figures as of Sept 2026. Re-check `docs.typesafe.ai/models.md` before quoting. Jev **1.14.0** is listed on Vercel AI Gateway (released 2026-10-15, vision tag, 32k context), while the docs jaggedness page still covers 1.13.
- Upstream says "do not hunt for keys in .env files". Same rule here: never read, print or store a key. The user supplies it.
- Docs claim Jev "accepts images" (Box primitive, images in state). Our local stand-in is text-only.

## Added 2026-10-23 (skill scout E): 7 field guides (verbatim in `upstream/<owner>_<repo>/`, MIT/Apache)
Numbers are author-measured claims (small n) - re-measure on our data before use.
- **Boundary audit first (24601 augustus):** classify each workflow step as exact work (code), bounded judgment (decision model, or a trained classifier / parser - a legitimate final answer) or generation; chain = evidence -> bounded judgment -> explicit policy -> checked action -> observed outcome. Companion `augustus-train` covers fitting a task-specific model.
- **Division of labour (reiswaffel78 toolkit):** code owns arithmetic, counting, dates, parsing, thresholds, control flow; the decision model owns bounded semantic judgment; the LLM writes; tools act. "Keeping deterministic things deterministic is the architecture."
- **Five rules (elshinq jevaluate):** gate on confidence; ONE complete statement per option (splitting action/target/value into 3 questions split the mass 0.55 vs 0.42); literal criteria written for a stranger; small state filtered in code (cap 25 items, 600 chars per judged line); ship `off | shadow | act`, shadow ~7 days before acting. Pin a versioned model id, not `-latest`; 1.2 s inline timeout; ~3 points run-to-run noise, differences < 5 points are not findings.
- **Measured do / don't (marcodicesare jev-skill):** good at routing to prepared paths, crisp rule checks, ranking versions with real quality gaps, many questions about one text, injection flags on third-party text; useless for choosing among versions that are all good (chance), whole-context author choices, > 32k-token holistic accept/reject. One text per call (packing items changes answers; packing questions does not). Overconfident by 3-20 points - recalibrate. Question ids never reach the model; option names do - a name that contradicts its description cuts accuracy. **Its CLI defaults to a third-party reseller endpoint (llmapi.ai) - use `--via typesafe` or our local route.**
- **Decision contract (thehan-co jevriel):** classify opportunities as use code / try the model / keep the LLM / human decision; validate shape, options, finite values and completeness in code; save judgments and replay a pure policy when only thresholds change; never reuse judgments after evidence, criteria or model change; when passing a judgment to an LLM label it `model_judgment` with evidence + uncertainty; finish with a flight card (latency, cost, quality, coverage, verdict). Images in its `assets/` are NOT Apache (own permission notice) - not copied.
- **laguagu jev-skills:** builder skill + curator rules (verify a listed repo exists via `gh api`, read code when the README does not mention Jev, mark "no licence at review").
- **yuyang2230 jev-agent-skill:** auto-offload table (classify -> choice, batch screen -> noul x N, rank -> score, verify -> noul). **Its default endpoint is OpenCode Zen's free-tier resale route and the README advertises a shop** - treat as unofficial; reference only.
