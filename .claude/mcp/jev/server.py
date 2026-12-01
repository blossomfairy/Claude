#!/usr/bin/env python3
"""Jev (TypeSafe AI) MCP server for Claude Code cloud / iPhone / web sessions.

Standard library only: nothing to pip install, so it starts in any fresh cloud box.
Talks MCP over stdio (newline-delimited JSON-RPC) and calls the OFFICIAL API:
  POST https://api.typesafe.ai/v1/systemone   (evaluations, metered)
  GET  https://api.typesafe.ai/v1/models      (free)
Auth (cloud): a Bearer "Network secret" for api.typesafe.ai in the claude.ai/code
environment - the proxy adds the key, the session never sees it. Auth (local): env
TYPESAFE_API_KEY. Never commit a key - this repo is public. Optional env: TYPESAFE_BASE_URL, JEV_MODEL.
Price used for the cost estimate: $0.042 per 1M input tokens, output free
(checked on console.typesafe.ai 2026-10-31).
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("TYPESAFE_BASE_URL", "https://api.typesafe.ai").rstrip("/")
MODEL = os.environ.get("JEV_MODEL", "jev-latest")
PRICE_PER_M_INPUT = 0.042
PROTOCOL = "2025-06-18"


def _key():
    # Empty is fine in claude.ai cloud sessions that use a Network secret: the egress
    # proxy adds "Authorization: Bearer <key>" for api.typesafe.ai, so the key never
    # enters the session. Locally, set TYPESAFE_API_KEY instead.
    return os.environ.get("TYPESAFE_API_KEY", "").strip()


def _http(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if _key():
        req.add_header("Authorization", "Bearer " + _key())
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "jev-mcp-stdlib/1.0")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:800]
        hint = ""
        if e.code in (401, 403):
            hint = (" | No valid key reached TypeSafe: add a Bearer Network secret for api.typesafe.ai "
                    "in the claude.ai/code environment, or set TYPESAFE_API_KEY.")
        raise RuntimeError(f"HTTP {e.code} from {path}: {detail}{hint}")
    except urllib.error.URLError as e:
        raise RuntimeError(
            f"Cannot reach {BASE}: {e.reason}. In a cloud session, allow api.typesafe.ai "
            "in the environment's network settings."
        )


def _with_cost(res):
    usage = res.get("usage") or {}
    tin = usage.get("input_tokens") or usage.get("prompt_tokens")
    if isinstance(tin, (int, float)):
        res["estimated_cost_usd"] = round(tin * PRICE_PER_M_INPUT / 1_000_000, 8)
    return res


def evaluate(state, questions, model=""):
    body = {"state": state if isinstance(state, str) else json.dumps(state),
            "model": model or MODEL, "questions": questions}
    return _with_cost(_http("POST", "/v1/systemone", body))


def noul(question, state, true_means="", false_means="", model=""):
    q = {"type": "noul", "instructions": question}
    if true_means or false_means:
        q["criteria"] = {"true": true_means or "yes", "false": false_means or "no"}
    return evaluate(state, {"answer": q}, model)


def choice(question, state, options, model=""):
    if isinstance(options, list):
        options = {o: o for o in options}
    return evaluate(state, {"answer": {"type": "choice", "instructions": question,
                                       "criteria": options}}, model)


def score(question, state, levels, model=""):
    return evaluate(state, {"answer": {"type": "score", "instructions": question,
                                       "criteria": levels}}, model)


def verify(requirements, evidence, threshold=0.7, low=0.3, model=""):
    qs = {}
    for i, r in enumerate(requirements, 1):
        qs[f"r{i}"] = {"type": "noul",
                       "instructions": "Based only on the evidence, is this requirement fully met: " + r,
                       "criteria": {"true": "the evidence shows the requirement is met",
                                    "false": "the evidence shows the requirement is missing, broken or only "
                                             "partly done, or the evidence says nothing about it"}}
    res = evaluate(evidence, qs, model)
    probs = {}
    for qid, ans in (res.get("answers") or res.get("results") or {}).items():
        p = ans.get("probability") if isinstance(ans, dict) else None
        if p is None and isinstance(ans, dict):
            p = (ans.get("probabilities") or {}).get("true")
        probs[qid] = p
    vals = [p for p in probs.values() if isinstance(p, (int, float))]
    if len(vals) < len(requirements):
        verdict = "UNSETTLED"
    elif any(p <= low for p in vals):
        verdict = "FAIL"
    elif all(p >= threshold for p in vals):
        verdict = "PASS"
    else:
        verdict = "UNSETTLED"
    return {"verdict": verdict, "per_requirement": {f"r{i}": {"requirement": r, "p_true": probs.get(f"r{i}")}
                                                    for i, r in enumerate(requirements, 1)},
            "raw": res}


S = {"type": "string"}
M = {"type": "string", "description": "Model; default jev-latest"}
TOOLS = [
    {"name": "list_models", "description": "List Jev models the account can use (free call).",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "evaluate",
     "description": "Full Jev request: one state + many typed questions in ONE metered call. questions = "
                    "{id: {type: noul|choice|score, instructions, criteria}}; noul criteria {true,false}, "
                    "choice criteria {option: description} (include an escape option like other), score "
                    "criteria = list of levels lowest first. Jev cannot count or do arithmetic.",
     "inputSchema": {"type": "object", "required": ["state", "questions"],
                     "properties": {"state": S, "questions": {"type": "object"}, "model": M}}},
    {"name": "noul", "description": "One yes/no question; returns the probability of yes. Metered.",
     "inputSchema": {"type": "object", "required": ["question", "state"],
                     "properties": {"question": S, "state": S, "true_means": S, "false_means": S, "model": M}}},
    {"name": "choice", "description": "Pick one option. options = list of names or {name: description}. "
                                      "Always include an escape option such as other. Metered.",
     "inputSchema": {"type": "object", "required": ["question", "state", "options"],
                     "properties": {"question": S, "state": S, "options": {}, "model": M}}},
    {"name": "score", "description": "Place the state on 2-10 ordered levels (lowest first). Metered.",
     "inputSchema": {"type": "object", "required": ["question", "state", "levels"],
                     "properties": {"question": S, "state": S,
                                    "levels": {"type": "array", "items": S}, "model": M}}},
    {"name": "jev_verify",
     "description": "Check a fix/feature against each requirement from plain-sentence evidence. PASS if all "
                    "p>=threshold, FAIL if any p<=low, else UNSETTLED (never count as a pass). Metered.",
     "inputSchema": {"type": "object", "required": ["requirements", "evidence"],
                     "properties": {"requirements": {"type": "array", "items": S}, "evidence": S,
                                    "threshold": {"type": "number"}, "low": {"type": "number"}, "model": M}}},
]


def call_tool(name, a):
    if name == "list_models":
        return _http("GET", "/v1/models")
    if name == "evaluate":
        return evaluate(a["state"], a["questions"], a.get("model", ""))
    if name == "noul":
        return noul(a["question"], a["state"], a.get("true_means", ""), a.get("false_means", ""), a.get("model", ""))
    if name == "choice":
        return choice(a["question"], a["state"], a["options"], a.get("model", ""))
    if name == "score":
        return score(a["question"], a["state"], a["levels"], a.get("model", ""))
    if name == "jev_verify":
        return verify(a["requirements"], a["evidence"], a.get("threshold", 0.7), a.get("low", 0.3), a.get("model", ""))
    raise RuntimeError("unknown tool " + name)


def handle(msg):
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:  # notification
        return None
    if method == "initialize":
        ver = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
        result = {"protocolVersion": ver, "capabilities": {"tools": {}},
                  "serverInfo": {"name": "jev", "version": "1.0.0"},
                  "instructions": "Jev (TypeSafe AI) answers typed questions about a state with calibrated "
                                  "probabilities; it never writes text. Batch questions into one evaluate call."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        p = msg.get("params") or {}
        try:
            out = call_tool(p.get("name"), p.get("arguments") or {})
            result = {"content": [{"type": "text", "text": json.dumps(out, indent=1)}]}
        except Exception as e:  # report as a tool error, keep the server alive
            result = {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found: " + str(method)}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            resp = handle(json.loads(line))
        except Exception as e:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
