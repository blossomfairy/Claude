#!/usr/bin/env python3
"""Screen MOPC hooks / first-3s supers / captions for an older, mostly muted Facebook audience.

Default = deterministic heuristic scorer (stdlib only, no model):
  python mopc_hook_spec.py "Is your home internet ready for the holidays?" "..."
  python mopc_hook_spec.py --file hooks.txt [--json]          (one hook per line)
Optional model path (port of kidvy_hook_spec.py -> system_one.py; needs torch + transformers + a local model):
  python mopc_hook_spec.py --file hooks.txt --spec spec.json
  python <kidvy-jev>/scripts/system_one.py spec.json --model Qwen/Qwen2.5-1.5B-Instruct
Scores: clarity_muted 0-4, stop_scroll 0-4, local_cue 0-2 (total /10), tone, claims (mopc_claims_lint).
Verdict: CUT if claims FAIL or total<5, REVISE 5-6, SHIP >=7 (HOLD instead of SHIP while a performance claim lacks substantiation) (tone hype/anxious costs 2, claim WARN costs 1).
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mopc-social-strategy" / "scripts"))
from mopc_claims_lint import lint  # noqa: E402

PLACES = [r"pictou county", r"river john", r"nova scotia", r"\bn\.?s\.?\b"]  # named, verified-in-sources places
LOCAL = [r"\blocal\b", r"\bneighbou?rs?\b", r"\bcounty\b", r"\brural\b", r"around here", r"down the road",
         r"close to home", r"right here", r"\bour (?:team|technicians?|installers?)\b"]
AUDIO_ONLY = [r"\blisten\b", r"\bhear\b", r"sound on", r"turn (?:it|the sound) up", r"\U0001F50A", r"\bvoice ?over\b"]
JARGON = [r"\bgbps\b", r"\bmbps\b", r"\blatency\b", r"\bont\b", r"\bbandwidth\b", r"symmetrical", r"\bftth\b",
          r"\bmesh\b", r"\bping\b", r"\bupload\b", r"\bdownload\b", r"\bfixed wireless\b", r"\bstreaming apps?\b"]
MOMENTS = [r"video call", r"grandkids?", r"grandchildren", r"loved ones?", r"satellite", r"\bdish\b", r"famil", r"buffer", r"freez", r"drop", r"supper", r"christmas",
           r"holiday", r"new year", r"heritage day", r"snow", r"storm", r"winter", r"school night", r"hockey", r"movie",
           r"\bshow\b", r"\btv\b", r"remote", r"work(?:ing)? from home", r"porch", r"kitchen", r"wi-?fi", r"evening",
           r"o'?clock", r"\bcalls?\b", r"homework", r"church", r"neighbou?r"]
GENERIC = [r"introducing", r"we offer", r"\bsolutions?\b", r"next[- ]level", r"\bpremium\b", r"cutting[- ]edge",
           r"world[- ]class", r"\bseamless", r"high[- ]speed internet"]
HYPE = [r"!", r"blazing", r"amazing", r"incredible", r"unbeatable", r"\bact now\b", r"limited time", r"\bhurry\b"]
ANXIOUS = [r"\bfall(?:s|en)?\b(?! colours)", r"\bemergency\b", r"\balone\b", r"\bdanger", r"\bscared\b", r"\bworst\b",
           r"\bpanic", r"\bafraid\b", r"\brisk\b", r"what if"]


def hits(pats, t):
    return sum(1 for p in pats if re.search(p, t))


def score(hook):
    t = hook.lower().strip()
    words = re.findall(r"[a-z0-9']+", t)
    n = len(words)
    # Clarity when muted: short, plain words, readable as a super, no audio dependence.
    clarity = 4
    clarity -= 1 if n > 12 else 0
    clarity -= 1 if n > 18 else 0
    clarity -= min(2, hits(JARGON, t))
    clarity -= 2 if hits(AUDIO_ONLY, t) else 0
    long_words = sum(1 for w in words if len(w) >= 11)
    clarity -= 1 if long_words >= 2 else 0
    clarity = max(0, clarity)
    # Local cue: named place 2, generic local 1.
    local = 2 if hits(PLACES, t) else (1 if hits(LOCAL, t) else 0)
    # Stop-scroll: question/you, concrete moment, brevity, minus ad-speak.
    stop = 0
    stop += 1 if "?" in hook else 0
    stop += 1 if re.search(r"\byou(r|'re)?\b", t) else 0
    stop += 1 if hits(MOMENTS, t) else 0
    stop += 1 if 3 <= n <= 10 else 0
    stop -= min(2, hits(GENERIC, t))
    stop = max(0, min(4, stop))
    # Tone.
    if hits(HYPE, t):
        tone = "hype"
    elif hits(ANXIOUS, t):
        tone = "anxious"
    elif not hits(MOMENTS, t) and local == 0:
        tone = "generic"
    else:
        tone = "warm"
    claims = lint(hook, cta=False)
    fails = [f"{r}: {m}" for lvl, r, m in claims if lvl == "FAIL"]
    warns = [f"{r}: {m}" for lvl, r, m in claims if lvl == "WARN"]
    total = clarity + stop + local - (2 if tone in ("hype", "anxious") else 0) - (1 if warns else 0)
    total = max(0, total)
    verdict = "CUT" if fails or total < 5 else ("REVISE" if total < 7 else "SHIP")
    if verdict == "SHIP" and any(lvl == "WARN" and r == "performance" for lvl, r, _ in claims):
        verdict = "HOLD"  # performance claim: ship only once the substantiation file exists
    notes = []
    if local == 0:
        notes.append("add a local cue (Pictou County / neighbour / local team)")
    if clarity < 3:
        notes.append("make it readable muted: shorter, plainer, no audio cue or jargon")
    if stop < 2:
        notes.append("open on a concrete moment or a 'you' question")
    if tone == "anxious":
        notes.append("fear framing; for seniors/Medical Alert keep it reassuring")
    return {"hook": hook, "clarity_muted": clarity, "stop_scroll": stop, "local_cue": local, "tone": tone,
            "claims": "FAIL" if fails else ("WARN" if warns else "PASS"), "total": total, "verdict": verdict,
            "fix": notes + fails + warns}


def model_spec(hooks, out):
    """system_one.py spec (items + questions), MOPC-adapted from kidvy_hook_spec.py."""
    items = [{"id": f"h{i + 1}", "state": (
        "The first 3 seconds of a muted Facebook video ad or post for MOPC Network, a local internet provider in rural "
        f"Pictou County, Nova Scotia. Most viewers are 50 to 70 and watch with sound off. On-screen text: \"{h}\".")}
        for i, h in enumerate(hooks)]
    qs = [
        {"id": "clarity_muted", "type": "score", "question": "With the sound off, how clearly does an older viewer understand what this is about?",
         "levels": ["no idea", "vague", "partly", "mostly clear", "instantly clear"]},
        {"id": "local_cue", "type": "noul", "question": "Does this feel like it comes from a local Pictou County business rather than a national company?"},
        {"id": "stop_scroll", "type": "score", "question": "You are 65 and scrolling Facebook. How likely are you to stop for this?",
         "levels": ["keep scrolling", "barely notice", "mildly curious", "pause", "definitely stop"]},
        {"id": "promise", "type": "noul", "question": "Does this promise a speed, price, or that the internet will never fail?"},
        {"id": "tone", "type": "choice", "question": "Which word best describes the tone?",
         "options": [{"name": "warm", "description": "neighbourly, reassuring"}, {"name": "hype", "description": "salesy, loud"},
                     {"name": "anxious", "description": "worrying or fearful"}, {"name": "generic", "description": "could be any company"}]},
    ]
    Path(out).write_text(json.dumps({"items": items, "questions": qs}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} items -> {out} (run system_one.py on it; optional, needs torch/transformers)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hooks", nargs="*")
    ap.add_argument("--file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--spec", help="also write a system_one.py model spec here")
    a = ap.parse_args()
    hooks = a.hooks or [l.strip() for l in Path(a.file).read_text(encoding="utf-8").splitlines() if l.strip()]
    if a.spec:
        model_spec(hooks, a.spec)
    res = [score(h) for h in hooks]
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print("| # | Hook | Clar | Stop | Local | Tone | Claims | Total | Verdict |\n|---|---|---|---|---|---|---|---|---|")
        for i, r in enumerate(res, 1):
            print(f"| {i} | {r['hook'][:60]} | {r['clarity_muted']} | {r['stop_scroll']} | {r['local_cue']} | {r['tone']} | "
                  f"{r['claims']} | {r['total']} | {r['verdict']} |")
        for i, r in enumerate(res, 1):
            if r["fix"]:
                print(f"{i}. " + "; ".join(f[:110] for f in r["fix"]))
    sys.exit(1 if any(r["claims"] == "FAIL" for r in res) else 0)


if __name__ == "__main__":
    main()
