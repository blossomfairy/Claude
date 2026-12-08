"""Checks every on-screen line of the live-classes reel against kidvy.com's own text (site_copy_2026-12-08.txt) + a claims grep.
Run: python3 -I kidvy/reel/classes/qc_copy.py  (after assets_classes.js wrote out/assets/copy.json). Exit 1 on a claims hit."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
norm = lambda s: re.sub(r"\s+", " ", s.replace("’", "'").lower()).strip(" .,")
site = open(os.path.join(HERE, "site_copy_2026-12-08.txt"), encoding="utf-8").read()
en, fr = (norm(x) for x in site.split("## FR"))
copy = json.load(open(os.path.join(HERE, "out", "assets", "copy.json"), encoding="utf-8"))
CLAIMS = r"\b(free|gratuit\w*|instant\w*|certifi\w*|guarant\w*|garanti\w*|best|meilleur\w*|#1|\d+\s?\$|\$\s?\d+|download|télécharg\w*|gps|sms|push)\b"
bad = 0
for lang, page in (("en", en), ("fr", fr)):
    for k, v in copy[lang].items():
        for line in v if isinstance(v, list) else [v]:
            verbatim = norm(line) in page
            hit = re.findall(CLAIMS, line, re.I)
            bad += bool(hit)
            print(f"{lang} {k:6} {'verbatim' if verbatim else 'CONDENSED'} {'CLAIM ' + str(hit) if hit else ''} | {line}")
sys.exit(1 if bad else 0)
