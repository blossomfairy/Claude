# Session rules

Token efficiency is mandatory in every session. Follow `.claude/skills/token-efficiency/SKILL.md` always, and `.claude/skills/lean-code/SKILL.md` for any coding task. Core rules:

- Answer first; bullets over prose; no filler, narration, or recaps.
- Never echo tool output or file contents; cite `path:line`.
- Grep/Glob before Read; read ranges, not whole files; never re-read edited files.
- Filter command output (`tail`, `grep`, `-q`); batch independent tool calls.
- Edit over Write; smallest correct diff.
- Never skip verification or hide failures to save tokens.

# Jev (TypeSafe AI) in cloud / iPhone sessions

- MCP server `jev-cloud` (`.mcp.json` → `.claude/mcp/jev/server.py`, stdlib only): tools `list_models` (free), `evaluate`, `noul`, `choice`, `score`, `jev_verify` (metered, $0.042 per 1M input tokens).
- Key: a Bearer **Network secret** for `api.typesafe.ai` (path `/v1/`) in the claude.ai/code environment; the proxy adds it, the session never sees it. Locally: env `TYPESAFE_API_KEY`. Never commit a key: this repo is public.

# ChatGPT and Grok in cloud / iPhone sessions

- MCP servers `chatgpt-cloud` (OpenAI API) and `grok-cloud` (xAI API), one stdlib file `.claude/mcp/llm/server.py`. Tools: `list_models` (free), `ask` (**metered, costs money**: state the cost and get Amy's yes first).
- Key: a Bearer **Network secret** for `api.openai.com` / `api.x.ai` (path `/v1/`) in the claude.ai/code environment. A ChatGPT Plus/Pro subscription is not an API key. Never commit a key.
