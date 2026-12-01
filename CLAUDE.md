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

# Other AI models in cloud / iPhone sessions

One stdlib file `.claude/mcp/llm/server.py`, one MCP server per provider. Tools: `list_models` (free), `ask` (**metered, costs money**: state the cost and get Amy's yes first).

| MCP server | Provider | Network secret host (Bearer, path) | Default model |
|---|---|---|---|
| `ai-gateway-cloud` | Vercel AI Gateway: 521 models incl. ChatGPT `openai/*`, Grok `spacexai/grok-*`, `google/*`, `deepseek/*` | `ai-gateway.vercel.sh` `/v1/` | `openai/gpt-6.2-sol` |
| `gemini-cloud` | Google AI Studio | `generativelanguage.googleapis.com` `/v1beta/` | `gemini-3.5-flash` |
| `bedrock-cloud` | AWS Bedrock (us-east-1) | `bedrock-runtime.us-east-1.amazonaws.com` + `bedrock.us-east-1.amazonaws.com` | `amazon.nova-pro-v1:0` |
| `chatgpt-cloud` | OpenAI API direct | `api.openai.com` `/v1/` | `gpt-6.2-sol` |
| `grok-cloud` | xAI API direct | `api.x.ai` `/v1/` | `grok-4.7` |

A ChatGPT Plus/Pro subscription is not an API key. Never commit a key.
