"""
Fetch and connect to an existing running Claude Managed Agents session.

Usage:
    python fetch_running_session.py <session_id>
    python fetch_running_session.py --list
"""

import sys
import anthropic


def list_sessions(client: anthropic.Anthropic) -> None:
    """List all sessions and their current status."""
    sessions = client.beta.sessions.list(
        betas=["managed-agents-2026-04-01"]
    )
    if not sessions.data:
        print("No sessions found.")
        return

    print(f"{'ID':<35} {'Status':<15} {'Title'}")
    print("-" * 75)
    for session in sessions.data:
        title = getattr(session, "title", "(no title)") or "(no title)"
        print(f"{session.id:<35} {session.status:<15} {title}")


def stream_session_events(client: anthropic.Anthropic, session_id: str) -> None:
    """Retrieve a session by ID and stream its live events."""
    session = client.beta.sessions.retrieve(
        session_id,
        betas=["managed-agents-2026-04-01"],
    )

    print(f"Session ID:     {session.id}")
    print(f"Status:         {session.status}")
    title = getattr(session, "title", None)
    if title:
        print(f"Title:          {title}")
    print()

    if session.status == "terminated":
        print("Session is already terminated — nothing to stream.")
        return

    print("Streaming events (Ctrl+C to stop)...\n")

    with client.beta.sessions.events.stream(
        session_id=session.id,
        betas=["managed-agents-2026-04-01"],
    ) as stream:
        for event in stream:
            event_type = getattr(event, "type", None)

            if event_type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        print(block.text, end="", flush=True)

            elif event_type == "tool_use":
                name = getattr(event, "name", "unknown_tool")
                print(f"\n[tool call: {name}]", flush=True)

            elif event_type == "tool_result":
                print("\n[tool result received]", flush=True)

            elif event_type == "session.status_idle":
                print("\n\n--- Agent is idle ---")

            elif event_type == "session.status_terminated":
                print("\n--- Session terminated ---")
                break


def main() -> None:
    client = anthropic.Anthropic()

    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)

    if args[0] == "--list":
        list_sessions(client)
        return

    session_id = args[0]
    stream_session_events(client, session_id)


if __name__ == "__main__":
    main()
