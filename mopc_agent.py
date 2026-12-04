"""Run one request through the MOPC Content Managed Agent.

Setup (once):  ant auth login   # or set ANTHROPIC_API_KEY
               ant apply agents/mopc-content.md environments/mopc-content.yaml
               then set MOPC_AGENT_ID and MOPC_ENV_ID from claude-lock.json
Usage:         python mopc_agent.py "3 Reel hooks for winter outages vs Starlink"
"""
import os
import sys

import anthropic

client = anthropic.Anthropic()


def run(prompt):
    session = client.beta.sessions.create(
        agent=os.environ["MOPC_AGENT_ID"],
        environment_id=os.environ["MOPC_ENV_ID"],
    )
    print(f"Watch: https://platform.claude.com/workspaces/default/sessions/{session.id}\n")
    with client.beta.sessions.events.stream(session_id=session.id) as stream:
        client.beta.sessions.events.send(
            session_id=session.id,
            events=[{"type": "user.message", "content": [{"type": "text", "text": prompt}]}],
        )
        for event in stream:
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        print(block.text, end="", flush=True)
            elif event.type in ("agent.tool_use", "agent.mcp_tool_use") and event.evaluated_permission == "ask":
                # Unattended run: deny calls the server could not judge safe.
                client.beta.sessions.events.send(
                    session_id=session.id,
                    events=[{"type": "user.tool_confirmation", "tool_use_id": event.id, "result": "deny"}],
                )
            elif event.type == "session.status_idle":
                if event.stop_reason.type != "requires_action":
                    break
            elif event.type == "session.status_terminated":
                break
    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: python mopc_agent.py "request"')
    run(" ".join(sys.argv[1:]))
