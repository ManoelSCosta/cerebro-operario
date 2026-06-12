"""
workers.py — Executes a Worker agent session and returns the result as a string.
"""

import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

WORKER_ENV_KEYS: dict[str, str] = {
    "developer": "DEVELOPER_AGENT_ID",
    "tester": "TESTER_AGENT_ID",
    "revisor": "REVISOR_AGENT_ID",
}


def run_worker_session(
    client: anthropic.Anthropic,
    worker_name: str,
    task: str,
) -> str:
    """Execute a Worker agent session and return the consolidated text response.

    Args:
        client: Initialized Anthropic client.
        worker_name: One of "developer", "tester", or "revisor".
        task: Detailed description of the subtask for the worker.

    Returns:
        The worker's full text response as a string.

    Raises:
        ValueError: If worker_name is not recognized.
        EnvironmentError: If the agent ID env var is not set.
    """
    if worker_name not in WORKER_ENV_KEYS:
        raise ValueError(
            f"Unknown worker '{worker_name}'. "
            f"Valid options: {list(WORKER_ENV_KEYS.keys())}"
        )

    env_key = WORKER_ENV_KEYS[worker_name]
    agent_id = os.environ.get(env_key)
    if not agent_id:
        raise EnvironmentError(
            f"{env_key} not set. Run setup_agents.py first."
        )

    print(f"  [{worker_name.upper()}] Starting session...")

    session = client.beta.sessions.create(
        agent={"type": "agent", "id": agent_id},
    )

    response_parts: list[str] = []

    # Stream-first: open stream before sending the message
    with client.beta.sessions.stream(session_id=session.id) as stream:
        client.beta.sessions.events.send(
            session_id=session.id,
            events=[
                {
                    "type": "user.message",
                    "content": [{"type": "text", "text": task}],
                }
            ],
        )
        for event in stream:
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        response_parts.append(block.text)
            elif event.type == "session.status_idle":
                if event.stop_reason.type != "requires_action":
                    break
            elif event.type == "session.status_terminated":
                break

    result = "".join(response_parts).strip()
    print(f"  [{worker_name.upper()}] Done ({len(result)} chars).")
    return result
