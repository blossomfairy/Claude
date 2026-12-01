#!/usr/bin/env python3
"""ChatGPT (OpenAI API) / Grok (xAI API) MCP server for Claude Code cloud / iPhone / web sessions.

Standard library only (nothing to install). One file, two registrations in .mcp.json:
  python3 .claude/mcp/llm/server.py openai   -> https://api.openai.com/v1
  python3 .claude/mcp/llm/server.py xai      -> https://api.x.ai/v1
Both are OpenAI-compatible: GET /models (free), POST /chat/completions (METERED - costs money).

Auth (cloud): a Bearer "Network secret" for api.openai.com / api.x.ai (path /v1/) in the
claude.ai/code environment - the proxy adds the key, the session never sees it.
Auth (local): env OPENAI_API_KEY / XAI_API_KEY. Never commit a key - this repo is public.
Note: a ChatGPT Plus/Pro subscription is NOT an API key; the API is billed separately.

Default models (checked 2026-12-01; override with OPENAI_MODEL / XAI_MODEL or the `model` arg,
and use list_models to see what the key can use):
  openai: gpt-6.2-sol  (OpenAI release notes 2026-11-17: efficient model; gpt-6.2-astra = frontier)
  xai:    grok-4.7     (docs.grok.com/developers/models: $2 in / $6 out per 1M tokens)
"""
import json
import os
import sys
import urllib.error
import urllib.request

PROVIDERS = {
    "openai": {"name": "chatgpt", "label": "ChatGPT (OpenAI API)", "base": "https://api.openai.com/v1",
               "key_env": "OPENAI_API_KEY", "model_env": "OPENAI_MODEL", "model": "gpt-6.2-sol",
               "host": "api.openai.com"},
    "xai": {"name": "grok", "label": "Grok (xAI API)", "base": "https://api.x.ai/v1",
            "key_env": "XAI_API_KEY", "model_env": "XAI_MODEL", "model": "grok-4.7",
            "host": "api.x.ai"},
}
P = PROVIDERS[(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("LLM_PROVIDER", "openai")).lower()]
BASE = os.environ.get(P["key_env"].replace("API_KEY", "BASE_URL"), P["base"]).rstrip("/")
MODEL = os.environ.get(P["model_env"], P["model"])


def _http(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    key = os.environ.get(P["key_env"], "").strip()
    if key:  # empty in cloud sessions: the Network-secret proxy adds the header
        req.add_header("Authorization", "Bearer " + key)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "llm-mcp-stdlib/1.0")
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:800]
        hint = ""
        if e.code in (401, 403):
            hint = (f" | No valid key reached {P['host']}: add a Bearer Network secret for {P['host']} "
                    f"in the claude.ai/code environment, or set {P['key_env']}.")
        raise RuntimeError(f"HTTP {e.code} from {path}: {detail}{hint}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Cannot reach {BASE}: {e.reason}. Allow {P['host']} in the environment's network settings.")


def ask(prompt, system="", model="", max_tokens=0, temperature=None):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    body = {"model": model or MODEL, "messages": msgs}
    if max_tokens:
        body["max_completion_tokens" if P is PROVIDERS["openai"] else "max_tokens"] = int(max_tokens)
    if temperature is not None:
        body["temperature"] = temperature
    res = _http("POST", "/chat/completions", body)
    choice = (res.get("choices") or [{}])[0]
    return {"model": res.get("model"), "answer": (choice.get("message") or {}).get("content"),
            "finish_reason": choice.get("finish_reason"), "usage": res.get("usage")}


def list_models():
    res = _http("GET", "/models")
    return {"default_model": MODEL, "models": sorted(m.get("id") for m in res.get("data", []))}


S = {"type": "string"}
TOOLS = [
    {"name": "list_models", "description": f"List {P['label']} models the key can use (free).",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ask",
     "description": f"Ask {P['label']} one question and get its text answer (a second opinion, ideas, a "
                    f"critique). METERED: every call costs money on the API account. Default model {MODEL}.",
     "inputSchema": {"type": "object", "required": ["prompt"],
                     "properties": {"prompt": S, "system": S, "model": S,
                                    "max_tokens": {"type": "integer"}, "temperature": {"type": "number"}}}},
]


def call_tool(name, a):
    if name == "list_models":
        return list_models()
    if name == "ask":
        return ask(a["prompt"], a.get("system", ""), a.get("model", ""), a.get("max_tokens", 0), a.get("temperature"))
    raise RuntimeError("unknown tool " + str(name))


def handle(msg):
    mid, method = msg.get("id"), msg.get("method")
    if mid is None:
        return None
    if method == "initialize":
        result = {"protocolVersion": (msg.get("params") or {}).get("protocolVersion") or "2025-06-18",
                  "capabilities": {"tools": {}}, "serverInfo": {"name": P["name"], "version": "1.0.0"},
                  "instructions": f"{P['label']}: ask() is metered (costs money) - state the cost and get a yes first."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        p = msg.get("params") or {}
        try:
            out = call_tool(p.get("name"), p.get("arguments") or {})
            result = {"content": [{"type": "text", "text": json.dumps(out, indent=1)}]}
        except Exception as e:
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
