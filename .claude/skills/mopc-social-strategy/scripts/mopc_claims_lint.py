#!/usr/bin/env python3
"""Check MOPC Network copy (captions, ad text, hooks, supers) against verified facts and client rules.

Usage:
  python mopc_claims_lint.py "caption text"
  python mopc_claims_lint.py --file caption.txt [--signed-off] [--ai] [--no-cta]
  python mopc_claims_lint.py --xlsx MOPC_October_2026_ADS_FOR_REVIEW.xlsx   (lints every text cell; needs openpyxl)
Exit 1 on any FAIL, 0 otherwise. WARN = a human checks it, not necessarily a rewrite.
Sources: mopc-project-history/references (brand-facts, paid-media-strategy, footage-and-style,
reel-production-spec) + user confirmations 2026-11 (Stream MSC wording, phone). Stdlib only.
Import: from mopc_claims_lint import lint  -> [(level, rule, message), ...]
"""
import argparse, re, sys
from pathlib import Path

PHONE = "1-833-727-2256"  # user-confirmed number for social replies
# Live-site prices re-verified 2026-09-05 (mopc-paid-media-strategy). Verified != approved for ads.
SITE_PRICES = {65: "FibreFirst 1.0 Gbps", 115: "FibreFirst 2.5 Gbps", 49: "FirstHome 25", 79: "FirstHome 50",
               75: "FirstHome 150", 99: "FirstHome 350 / wireless install fee", 79.95: "Business Pro 150",
               149.95: "Business Pro Gigabit / Static Pro 150", 34.99: "Affordable Access Plan (eligibility conditions required)",
               50: "Referral $50 Amazon.ca gift card"}
# Starlink may be named (user, 2026-11-30); its factual claims still need a dated source.
COMPETITORS = ["eastlink", "xplore", "teksavvy", "rogers", "seaside", "telus internet", "bell aliant"]
UNCONFIRMED = {"fibremax": "'FibreMax' is unconfirmed (seen only on Chris McLean V2 footage). Not in brand guide.",
               "the way internet should be": "'The Way Internet Should Be' is an unconfirmed tagline (tech shirt in V2).",
               "fibrefirst pro": "No verified product called 'FibreFirst Pro' ($79.95 is Business Pro 150)."}
OUT_OF_AREA = ["new glasgow", "stellarton", "westville", "trenton"]  # paid-media-strategy: not in service area (+ town of Pictou)
GUARANTEE = [r"never drops?", r"never (?:goes|go) down", r"never buffers?", r"\b100\s*%", r"guarantee[ds]?", r"always[ -]on",
             r"no (?:more )?outages", r"zero (?:downtime|outages|lag)", r"lag[- ]free", r"uninterrupted", r"unlimited",
             r"works? (?:in|through) (?:any|every) (?:storm|weather)", r"never (?:lose|lost) (?:connection|internet)"]
# Performance claims that need a substantiation file (tested, dated) before use (Competition Act s.74.01(1)(b)).
PERFORMANCE = [r"\breliab\w*", r"\bdependab\w*", r"(?:even )?in (?:a |any |the )?(?:nova scotia |ns )?(?:winter|storm|blizzard|snow)",
               r"without (?:the )?(?:freez\w*|lag|buffer\w*|drop\w*)", r"no (?:more )?(?:freez\w*|lag|buffer\w*|drop\w*)",
               r"\bdata caps?\b", r"\b(?:faster|fastest|better|best|more reliable|most reliable|stronger) than\b", r"\bfastest\b"]
HYPE = [r"blazing", r"game[- ]chang", r"lightning[- ]fast", r"\bact now\b", r"limited time", r"\bhurry\b", r"don'?t miss",
        r"\bthe best\b", r"\bfastest\b", r"\b#1\b", r"number one", r"cheapest"]
CTA = [r"mopcnetwork\.ca", r"check (?:your |what'?s available at your )?(?:address|availability)", r"what'?s available at your",
       re.escape(PHONE), r"\bcall (?:us|our)", r"\bmessage us\b", r"\bask (?:our|the) (?:local )?team\b"]


def lint(text, signed_off=False, ai=False, cta=True):
    out, t = [], text.lower()
    add = lambda lvl, rule, msg: out.append((lvl, rule, msg))

    # Prices and speeds: never in content without written client sign-off for that piece.
    for m in re.finditer(r"\$\s?(\d+(?:\.\d{2})?)", text):
        v = float(m.group(1)); v = int(v) if v.is_integer() else v
        ctx = t[max(0, m.start() - 40): m.end() + 40]
        if re.search(r"install", ctx):
            continue  # reported by the install rule
        known = SITE_PRICES.get(v)
        msg = (f"${m.group(1)} matches live-site price for {known} (verified 2026-09-05)" if known
               else f"${m.group(1)} is not a verified MOPC price")
        add("WARN" if signed_off and known else "FAIL", "price", msg + ("; signed off, recheck site before publish." if signed_off and known
                                                                        else "; needs written client sign-off for this piece."))
    for m in re.finditer(r"\b(\d+(?:\.\d+)?)\s*(gbps|mbps|gig(?:abit)?s?\b|meg(?:s|abits?)?\b)", t):
        add("WARN" if signed_off else "FAIL", "speed", f"Speed claim '{m.group(0)}': availability and speed vary by address; client sign-off required.")
    if re.search(r"\b(symmetrical|fastest|ultra[- ]fast)\b", t):
        add("WARN", "speed", "Speed-quality wording; keep only if the client approved it for this piece.")

    # Fibre install fee is contradictory on the live site ($99 card vs free first 150 m): keep it out entirely.
    if re.search(r"install\w*[^.\n]{0,50}(free|no (?:extra )?(?:cost|charge|fee)|included|\$\s?\d+|fee)", t) or \
       re.search(r"(free|no[- ]cost|\$\s?\d+)[^.\n]{0,30}install", t) or "150 m" in t or "150m" in t:
        add("FAIL", "install-fee", "Install cost is contradictory on mopcnetwork.ca ($99 vs free first 150 m). Keep install pricing out of copy.")

    for c in COMPETITORS:
        if re.search(r"\b" + re.escape(c) + r"\b", t):
            add("FAIL", "competitor", f"Competitor named ('{c}'). Never name competitors; differentiate on local team and address check.")
    if "starlink" in t:
        add("WARN", "starlink", "Starlink named (allowed since 2026-11-30). Every claim about Starlink needs a dated source + 'as of' line; no Starlink logo/mark graphics (Trademarks Act s.22); no disparaging humour; all-in price comparisons only.")
    if re.search(r"\bBell\b(?!s)", text) and not re.search(r"\b(jingle|church|door|sleigh|liberty) bell", t):
        add("FAIL", "competitor", "'Bell' looks like the competitor. Remove or rephrase.")
    for k, msg in UNCONFIRMED.items():
        if k in t:
            add("FAIL", "unconfirmed-name", msg + " Confirm with the client before use.")
    if re.search(r"\bfibre first\b|\bfiber ?first\b", t) and "fibrefirst" not in t:
        add("WARN", "naming", "Write FibreFirst (one word, Canadian 'fibre').")
    if re.search(r"\bfirst home wireless\b", t):
        add("WARN", "naming", "Write FirstHome Wireless.")
    if re.search(r"\bfiber\b", t):
        add("WARN", "naming", "Use Canadian spelling 'fibre'.")

    for town in OUT_OF_AREA:
        if town in t:
            add("WARN", "out-of-area", f"'{town.title()}' is listed as outside MOPC's service area (paid-media-strategy). Do not target or imply service there.")
    if re.search(r"\bpictou\b(?!\s+(county|lodge|landing))", t) or "town of pictou" in t:
        add("WARN", "out-of-area", "'Pictou' (town) is outside the service area; write 'Pictou County' if that is meant.")

    for g in GUARANTEE:
        m = re.search(g, t)
        if m:
            add("FAIL", "guarantee", f"Guarantee wording '{m.group(0)}'. Claim reliability through story, never absolutes.")
    for pf in PERFORMANCE:
        m = re.search(pf, t)
        if m:
            add("WARN", "performance", f"Performance claim '{m.group(0)}'. Needs a dated substantiation file (tested speeds/uptime/power) before use; show it through a subscriber's story instead.")
    for h in HYPE:
        m = re.search(h, t)
        if m:
            add("WARN", "voice", f"Hype/urgency/superlative '{m.group(0)}'. Voice is plain and neighbourly; superlatives need proof.")
    if "!" in text:
        add("WARN", "voice", "Exclamation mark: brand voice avoids them.")
    if re.search(r"\s[—–-]\s|—|–", text):
        add("WARN", "dashes", "Dash used as punctuation. Client asked for none in captions; use a comma or full stop.")

    # Endorsement / Medical Alert / Senior Valet.
    if re.search(r"telus health|medical alert", t):
        if not re.search(r"eligible", t) or not re.search(r"existing|current|subscriber|mopc network customer", t):
            add("FAIL", "medical-alert", "Medical Alert must be framed as available to eligible existing subscribers.")
        if re.search(r"[\"“”]|\bsays\b|\bsaid\b|testimonial", t):
            add("WARN", "endorsement", "Testimonial next to TELUS Health Medical Alert: confirm the subject actually used/mentioned it; never imply endorsement.")
    if re.search(r"senior valet[^.\n]{0,40}\bfree\b|\bfree\b[^.\n]{0,40}senior valet", t):
        add("FAIL", "senior-valet", "Senior Valet is included for current subscribers, not 'free'.")
    if re.search(r"[\"“][^\"”]{3,}[\"”]", text) and re.search(r"stream msc|tivo|fibrefirst|firsthome", t) and \
       not re.search(r"\b(says|said)\b", t):
        add("WARN", "endorsement", "Quoted line beside a product name: make sure the speaker named that product themselves.")

    # Stream MSC / TV.
    if "tivo" in t and "stream msc" not in t:
        add("WARN", "stream-msc", "Mention TiVo only as part of Stream MSC ('featuring the TiVo experience').")
    if re.search(r"\b\d+\+?\s*(channels|apps)\b", t):
        add("FAIL", "stream-msc", "Channel/app counts are unverified for Stream MSC.")
    if re.search(r"\bmsc ?tv\b", t) and "stream msc" not in t:
        add("WARN", "stream-msc", "Customer-facing name is 'Stream MSC' (MSCTV is the platform).")

    for m in re.finditer(r"\b1?[-. ]?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", text):
        if re.sub(r"\D", "", m.group(0))[-10:] != "8337272256":
            add("FAIL", "phone", f"Phone '{m.group(0).strip()}' is not the confirmed number {PHONE}.")
    if re.search(r"\bcustomers?\b", t):
        add("WARN", "terminology", "Brand preference is 'subscribers', not 'customers'.")
    if re.search(r"\b(ai[- ]generated|generated with ai|higgsfield|runcomfy|kling|flux)\b", t):
        ai = True
    if ai and not re.search(r"\b(ai[- ]generated|made with ai|ai imagery|digitally created|#ai)\b", t):
        add("FAIL", "ai-disclosure", "Piece uses AI-generated shots: add a disclosure (and the platform AI label when posting).")
    if cta and not any(re.search(p, t) for p in CTA):
        add("WARN", "cta", "No CTA. End with 'See what's available at your address at mopcnetwork.ca' (or the phone for replies).")
    return out


def report(res, label=""):
    for lvl, rule, msg in res:
        print(f"{label}{lvl:4}  [{rule}] {msg}")
    return sum(1 for r in res if r[0] == "FAIL")


def lint_xlsx(path, **kw):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    fails, total, seen = 0, 0, set()
    for ws in wb:
        if ws.title.lower().startswith("qa"):
            continue
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and len(c.value) > 3 and c.value not in seen:
                    seen.add(c.value)  # repeated cells (keyword themes per row) report once
                    res = [r for r in lint(c.value, cta=False, **kw) if r[1] not in ("terminology",)]
                    if res:
                        total += len(res)
                        fails += report(res, f"{ws.title}!{c.coordinate}: ")
    print(f"--- {fails} FAIL, {total - fails} WARN across {path}")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?")
    ap.add_argument("--file"); ap.add_argument("--xlsx")
    ap.add_argument("--signed-off", action="store_true", help="client signed off prices/speeds for this piece")
    ap.add_argument("--ai", action="store_true", help="piece contains AI-generated shots")
    ap.add_argument("--no-cta", action="store_true", help="fragment (headline/super): skip CTA check")
    a = ap.parse_args()
    if a.xlsx:
        sys.exit(1 if lint_xlsx(a.xlsx, signed_off=a.signed_off, ai=a.ai) else 0)
    text = Path(a.file).read_text(encoding="utf-8") if a.file else (a.text or sys.stdin.read())
    res = lint(text, a.signed_off, a.ai, not a.no_cta)
    fails = report(res)
    print(f"--- {fails} FAIL, {len(res) - fails} WARN ({'FAIL' if fails else 'PASS'})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
