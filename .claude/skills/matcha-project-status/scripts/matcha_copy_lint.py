#!/usr/bin/env python3
"""Flag banned Matcha copy (EN + FR) in files or stdin. Exit 1 on any hit."""
import re, sys

RULES = [
    ("price-match", r"price[\s\-]?match\w*|\b[ée]gal(?:er|ons|ez|isation)\b(?=.{0,20}prix)|[ée]galisation des prix"),
    ("absolute", r"\b(always|never|every(?:one|thing|where)?|guaranteed?|toujours|jamais|garanti\w*|tous les|toutes les|chaque)\b|100\s?%"),
    ("free-wording", r"\bfree scans?\b|\bnum[ée]risations? gratuites?\b"),
    ("qr-flow", r"\bQR\b"),
    ("other-platform", r"\b(android|google play|play store)\b"),
    ("placeholder", r"\.\.\.|…|<[A-Z_]{3,}>|\b(TODO|lorem|coming soon|bient[oô]t disponible|test vendor)\b"),
    ("fr-scan-term", r"\bscann(?:ez|ons|ée?s?|age)\b|\bbalay\w+"),
    ("mislabelled-price", r"~\s?best buy canada"),
]

def lint(name, text):
    hits = 0
    for n, line in enumerate(text.splitlines(), 1):
        for rule, pat in RULES:
            for m in re.finditer(pat, line, flags=re.I):
                print(f"{name}:{n}: {rule}: {m.group(0)!r}")
                hits += 1
    return hits

def main(argv):
    total = 0
    if len(argv) > 1:
        for p in argv[1:]:
            with open(p, encoding="utf-8") as f:
                total += lint(p, f.read())
    else:
        total += lint("<stdin>", sys.stdin.read())
    print(f"{total} hit(s)")
    return 1 if total else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
