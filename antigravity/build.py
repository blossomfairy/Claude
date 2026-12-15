#!/usr/bin/env python3
"""Build the Antigravity bundle (bundle/.agents) from the repo's Claude setup.

Sources: .claude/agents/matcha-*.md -> workflows; .claude/skills/matcha-project-status
and antigravity/src/matcha-antigravity-review -> skills; antigravity/src/*.rule.md -> rules.
"""
import pathlib, re, shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
AG = ROOT / "antigravity"
OUT = AG / "bundle" / ".agents"

WORKFLOW_NAMES = {
    "matcha-evidence-auditor": "matcha-evidence-audit",
    "matcha-apple-review": "matcha-apple-review",
    "matcha-security-redteam": "matcha-security-redteam",
    "matcha-privacy-legal": "matcha-privacy-legal",
    "matcha-copy-fr": "matcha-copy-fr",
    "matcha-code-security-audit": "matcha-code-security-audit",
    "matcha-privacy-dataflow-audit": "matcha-privacy-dataflow-audit",
    "matcha-supply-chain-secrets": "matcha-supply-chain-secrets",
    "matcha-live-probe": "matcha-live-probe",
}
REWRITES = [
    ("~/.claude/skills/**/", ".agents/skills/"),
    (".claude/skills/matcha-project-status/", ".agents/skills/matcha-project-status/"),
    (".claude/skills/matcha-security-audit/", ".agents/skills/matcha-security-audit/"),
    ("the scratchpad", "a temp folder outside the repos (`mktemp -d`)"),
    ("scratchpad", "temp folder outside the repos"),
]
STATUS_LINE = (
    "- Agents: `matcha-evidence-auditor`, `matcha-apple-review`, `matcha-security-redteam`, "
    "`matcha-privacy-legal`, `matcha-copy-fr`. Run them in parallel on the same pasted material, "
    "then merge into the `matcha-antigravity-review` output format."
)
STATUS_LINE_AG = (
    "- Workflows: `/matcha-review` runs all passes; single passes are `/matcha-evidence-audit`, "
    "`/matcha-apple-review`, `/matcha-security-redteam`, `/matcha-privacy-legal`, `/matcha-copy-fr`."
)
APPLE_NOTE = (
    "\n> Update 2026-12-03: Apple's guidelines now read \"Last Updated: October 16, 2026\" "
    "(new 2.5.19 and 2.3.14; 1.2 and 3.1.1(a) changed). See the \"Apple changes\" table in the "
    "`matcha-project-status` skill and read the live clause text before any verdict.\n"
)


def rewrite(text):
    for a, b in REWRITES:
        text = text.replace(a, b)
    return text


def main():
    if OUT.parent.exists():
        shutil.rmtree(OUT.parent)
    (OUT / "workflows").mkdir(parents=True)
    (OUT / "rules").mkdir(parents=True)

    # Skills
    shutil.copytree(AG / "src" / "matcha-antigravity-review", OUT / "skills" / "matcha-antigravity-review")
    shutil.copytree(ROOT / ".claude" / "skills" / "matcha-project-status", OUT / "skills" / "matcha-project-status",
                    ignore=shutil.ignore_patterns("__pycache__"))
    sec = OUT / "skills" / "matcha-security-audit"
    shutil.copytree(ROOT / ".claude" / "skills" / "matcha-security-audit", sec)
    for f in sec.rglob("*.md"):
        f.write_text(rewrite(f.read_text(encoding="utf-8")), encoding="utf-8")
    status = OUT / "skills" / "matcha-project-status" / "SKILL.md"
    t = status.read_text(encoding="utf-8")
    assert STATUS_LINE in t, "status skill agents line changed; update build.py"
    status.write_text(rewrite(t.replace(STATUS_LINE, STATUS_LINE_AG)), encoding="utf-8")
    apple = OUT / "skills" / "matcha-antigravity-review" / "references" / "apple-checklist.md"
    t = apple.read_text(encoding="utf-8")
    first, rest = t.split("\n", 3)[:3], t.split("\n", 3)[3]
    apple.write_text("\n".join(first) + "\n" + APPLE_NOTE + rest, encoding="utf-8")

    # Workflows from Claude agents
    for src_name, wf_name in WORKFLOW_NAMES.items():
        t = (ROOT / ".claude" / "agents" / f"{src_name}.md").read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n(.*)", t, flags=re.S)
        desc = re.search(r"^description:\s*(.+)$", m.group(1), flags=re.M).group(1).strip()
        body = rewrite(m.group(2)).strip()
        out = (f"---\ndescription: {desc}\n---\n\n"
               "Report only. Do not edit files, commit, push, build, deploy or run write SQL.\n\n"
               f"{body}\n")
        (OUT / "workflows" / f"{wf_name}.md").write_text(out, encoding="utf-8")
    shutil.copy(AG / "src" / "matcha-review.workflow.md", OUT / "workflows" / "matcha-review.md")
    shutil.copy(AG / "src" / "jev-copy-check.workflow.md", OUT / "workflows" / "jev-copy-check.md")
    shutil.copytree(AG / "src" / "jev", OUT / "skills" / "jev")

    # Rules
    shutil.copy(AG / "src" / "matcha-gate.rule.md", OUT / "rules" / "matcha-gate.md")

    files = sorted(p for p in OUT.rglob("*") if p.is_file())
    for p in files:
        print(p.relative_to(OUT.parent))
    print(f"{len(files)} files")


if __name__ == "__main__":
    main()
