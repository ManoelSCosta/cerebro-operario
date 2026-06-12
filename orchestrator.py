"""
orchestrator.py — Main Cérebro-Operário orchestrator.

Manages the Brain agent session, intercepts delegate_task tool calls,
dispatches them to Worker agents, and returns the consolidated final answer.

Usage:
    python orchestrator.py "<your task here>"
"""

import argparse
import json
import os
import anthropic
from dotenv import load_dotenv

from workers import run_worker_session

load_dotenv()


def run(
    user_prompt: str,
    delegations_log: list[dict] | None = None,
) -> str:
    """Run the Cérebro-Operário orchestration loop.

    Args:
        user_prompt: The task submitted by the user.
        delegations_log: Optional list to append delegation records to
            (used by test_flow.py for instrumentation).

    Returns:
        The Brain's final consolidated response as a string.

    Raises:
        EnvironmentError: If BRAIN_AGENT_ID or ANTHROPIC_API_KEY are not set.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY not set. Add it to your .env file."
        )

    brain_agent_id = os.environ.get("BRAIN_AGENT_ID")
    if not brain_agent_id:
        raise EnvironmentError(
            "BRAIN_AGENT_ID not set. Run setup_agents.py first."
        )

    client = anthropic.Anthropic(api_key=api_key)

    print("Starting Brain session...")
    session = client.beta.sessions.create(
        agent={"type": "agent", "id": brain_agent_id},
    )
    session_id = session.id
    print(f"Brain session: {session_id}\n")

    final_response_parts: list[str] = []
    first_message = True

    while True:
        tool_calls: list = []
        response_parts: list[str] = []

        # Stream-first: open stream before sending any event
        with client.beta.sessions.stream(session_id=session_id) as stream:
            if first_message:
                client.beta.sessions.events.send(
                    session_id=session_id,
                    events=[
                        {
                            "type": "user.message",
                            "content": [{"type": "text", "text": user_prompt}],
                        }
                    ],
                )
                first_message = False

            for event in stream:
                if event.type == "agent.message":
                    for block in event.content:
                        if block.type == "text":
                            print(block.text, end="", flush=True)
                            response_parts.append(block.text)

                elif event.type == "agent.custom_tool_use":
                    if event.tool_name == "delegate_task":
                        tool_calls.append(event)

                elif event.type == "session.status_idle":
                    if event.stop_reason.type != "requires_action":
                        # Normal end_turn — Brain is done
                        final_response_parts.extend(response_parts)
                        break
                    # requires_action means we have pending tool calls — break
                    # inner loop to process them
                    break

                elif event.type == "session.status_terminated":
                    final_response_parts.extend(response_parts)
                    return "".join(final_response_parts).strip()

        if not tool_calls:
            # No more tool calls — Brain finished
            final_response_parts.extend(response_parts)
            break

        # Process each delegate_task call
        tool_results: list[dict] = []
        for call in tool_calls:
            raw_input = call.input
            # input may be a dict or a JSON string
            if isinstance(raw_input, str):
                raw_input = json.loads(raw_input)

            worker: str = raw_input["worker"]
            task: str = raw_input["task"]

            print(f"\n\n[BRAIN → {worker.upper()}] Delegating task...")
            print(f"Task: {task[:120]}{'...' if len(task) > 120 else ''}\n")

            try:
                result = run_worker_session(client, worker, task)
            except Exception as exc:
                result = f"[ERROR] Worker '{worker}' failed: {exc}"

            if delegations_log is not None:
                delegations_log.append(
                    {"worker": worker, "task": task, "result": result}
                )

            tool_results.append(
                {
                    "type": "user.custom_tool_result",
                    "custom_tool_use_id": call.id,
                    "content": [{"type": "text", "text": result}],
                }
            )

        # Send all tool results back to Brain in one batch
        client.beta.sessions.events.send(
            session_id=session_id,
            events=tool_results,
        )

    print()  # newline after streamed output
    return "".join(final_response_parts).strip()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cérebro-Operário — multi-agent orchestrator"
    )
    parser.add_argument("prompt", help="Task to submit to the Brain agent")
    args = parser.parse_args()

    result = run(args.prompt)
    print("\n" + "=" * 60)
    print("FINAL RESPONSE")
    print("=" * 60)
    print(result)


if __name__ == "__main__":
    main()
