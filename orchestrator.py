"""
orchestrator.py — Main Cérebro-Operário orchestrator (Groq/Llama).

Manages the Brain tool-call loop via Groq API, dispatches delegate_task
calls to Worker agents, and returns the consolidated final answer.

Usage:
    python orchestrator.py "<your task here>"
"""

import argparse
import json
import os
import time
import groq
from dotenv import load_dotenv

from config import BRAIN_MODEL, DELEGATE_TASK_TOOL, WORKER_SYSTEM_PROMPTS
from workers import run_worker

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
        EnvironmentError: If GROQ_API_KEY is not set.
    """
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY not set. Add it to your .env file.")

    client = groq.Groq(api_key=api_key)

    messages: list[dict] = [
        {"role": "system", "content": WORKER_SYSTEM_PROMPTS["brain"]},
        {"role": "user", "content": user_prompt},
    ]

    max_retries = 4

    while True:
        # Call Brain with tool available
        delay = 2.0
        response = None
        for attempt in range(max_retries):
            try:
                response = client.chat.completions.create(
                    model=BRAIN_MODEL,
                    tools=[DELEGATE_TASK_TOOL],
                    tool_choice="auto",
                    messages=messages,
                )
                break
            except groq.RateLimitError:
                if attempt < max_retries - 1:
                    print(f"[BRAIN] Rate limit hit, retrying in {delay:.0f}s...")
                    time.sleep(delay)
                    delay *= 2
                else:
                    raise

        choice = response.choices[0]
        finish_reason = choice.finish_reason
        assistant_message = choice.message

        # Append assistant turn to history
        messages.append(assistant_message.model_dump(exclude_none=True))

        if finish_reason == "stop":
            # Brain is done — return final response
            final = assistant_message.content or ""
            print(final)
            return final

        if finish_reason == "tool_calls" and assistant_message.tool_calls:
            tool_results: list[dict] = []

            for call in assistant_message.tool_calls:
                if call.function.name != "delegate_task":
                    continue

                args = json.loads(call.function.arguments)
                worker: str = args["worker"]
                task: str = args["task"]

                print(f"\n[BRAIN → {worker.upper()}] Delegating task...")
                print(f"Task: {task[:120]}{'...' if len(task) > 120 else ''}\n")

                try:
                    result = run_worker(worker, task)
                except Exception as exc:
                    result = f"[ERROR] Worker '{worker}' failed: {exc}"

                # Truncate very long results to avoid confusing the model
                max_result_len = 4000
                if len(result) > max_result_len:
                    result = result[:max_result_len] + "\n\n[... truncated ...]"

                if delegations_log is not None:
                    delegations_log.append(
                        {"worker": worker, "task": task, "result": result}
                    )

                tool_results.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result,
                    }
                )

            messages.extend(tool_results)
            # Loop back to call Brain again with tool results injected
            continue

        # Unexpected finish_reason — return whatever content we have
        return assistant_message.content or ""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cérebro-Operário — multi-agent orchestrator (Groq/Llama)"
    )
    parser.add_argument("prompt", help="Task to submit to the Brain")
    args = parser.parse_args()

    result = run(args.prompt)
    print("\n" + "=" * 60)
    print("FINAL RESPONSE")
    print("=" * 60)
    print(result)


if __name__ == "__main__":
    main()
