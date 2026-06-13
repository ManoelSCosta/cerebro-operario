"""
workers.py — Executes a Worker via Groq API and returns the result as a string.
"""

import os
import time
import groq
from dotenv import load_dotenv

from config import WORKER_MODEL, WORKER_SYSTEM_PROMPTS

load_dotenv()


def run_worker(worker_name: str, task: str) -> str:
    """Call a Worker agent via Groq and return its text response.

    Args:
        worker_name: One of "developer", "tester", or "revisor".
        task: Detailed description of the subtask for the worker.

    Returns:
        The worker's full text response as a string.

    Raises:
        ValueError: If worker_name is not recognized.
        EnvironmentError: If GROQ_API_KEY is not set.
    """
    if worker_name not in ("developer", "tester", "revisor"):
        raise ValueError(
            f"Unknown worker '{worker_name}'. "
            "Valid options: developer, tester, revisor"
        )

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY not set. Add it to your .env file.")

    client = groq.Groq(api_key=api_key)
    system_prompt = WORKER_SYSTEM_PROMPTS[worker_name]

    print(f"  [{worker_name.upper()}] Calling Groq ({WORKER_MODEL})...")

    max_retries = 4
    delay = 2.0
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=WORKER_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": task},
                ],
            )
            result = response.choices[0].message.content or ""
            print(f"  [{worker_name.upper()}] Done ({len(result)} chars).")
            return result
        except groq.RateLimitError:
            if attempt < max_retries - 1:
                print(f"  [{worker_name.upper()}] Rate limit hit, retrying in {delay:.0f}s...")
                time.sleep(delay)
                delay *= 2
            else:
                raise
