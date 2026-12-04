"""Shared Claude Platform API helper.

Setup:  pip install anthropic
Auth:   ant auth login   # or set ANTHROPIC_API_KEY

Usage:
    from claude_api import ask
    print(ask("Write 3 hooks for a rural internet reel."))
CLI:
    python claude_api.py "your prompt"
"""
import sys

import anthropic

MODEL = "claude-opus-5-5"
_client = anthropic.Anthropic()


def ask(prompt, system=None, effort="medium", max_tokens=64000):
    """Send one prompt to Claude and return the text reply."""
    kwargs = dict(
        model=MODEL,
        max_tokens=max_tokens,
        output_config={"effort": effort},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": prompt}],
    )
    if system:
        kwargs["system"] = system
    with _client.beta.messages.stream(**kwargs) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason == "refusal":
        detail = msg.stop_details.category if msg.stop_details else None
        raise RuntimeError(f"Claude declined the request (category: {detail})")
    return "".join(b.text for b in msg.content if b.type == "text")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: python claude_api.py "prompt"')
    try:
        print(ask(" ".join(sys.argv[1:])))
    except anthropic.AuthenticationError:
        sys.exit("Auth failed: run `ant auth login` or set ANTHROPIC_API_KEY")
    except anthropic.RateLimitError:
        sys.exit("Rate limited after retries; try again later")
    except anthropic.APIStatusError as e:
        sys.exit(f"API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("Network error reaching the Claude API")
