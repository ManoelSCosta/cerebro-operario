"""
test_flow.py — End-to-end validation of the Cérebro-Operário ecosystem.

Submits a real task, instruments the orchestrator, and verifies the full flow.

Usage:
    python test_flow.py
"""

import ast
import sys
from orchestrator import run

TEST_TASK = (
    "Crie uma função Python eficiente para calcular o n-ésimo número de Fibonacci."
)


def extract_python_code(text: str) -> list[str]:
    """Extract all Python fenced code blocks from a text string."""
    blocks: list[str] = []
    lines = text.split("\n")
    in_block = False
    current: list[str] = []
    for line in lines:
        if line.strip().startswith("```python"):
            in_block = True
            current = []
        elif line.strip() == "```" and in_block:
            in_block = False
            blocks.append("\n".join(current))
        elif in_block:
            current.append(line)
    return blocks


def is_valid_python(code: str) -> bool:
    """Return True if the code string is syntactically valid Python."""
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def print_section(title: str, content: str, width: int = 60) -> None:
    print("\n" + "=" * width)
    print(title)
    print("=" * width)
    print(content)


def main() -> None:
    print("=" * 60)
    print("CÉREBRO-OPERÁRIO — End-to-End Test")
    print("=" * 60)
    print(f"Task: {TEST_TASK}\n")

    delegations: list[dict] = []

    final_response = run(TEST_TASK, delegations_log=delegations)

    # ── Report ────────────────────────────────────────────────
    print_section("DELEGATION REPORT", "")
    if not delegations:
        print("  ⚠  No delegations recorded.")
    else:
        for i, d in enumerate(delegations, 1):
            task_preview = d["task"][:100] + ("..." if len(d["task"]) > 100 else "")
            result_preview = d["result"][:200] + ("..." if len(d["result"]) > 200 else "")
            print(f"\n  [{i}] Worker : {d['worker'].upper()}")
            print(f"       Task   : {task_preview}")
            print(f"       Result : {result_preview}")

    print_section("FINAL RESPONSE (preview)", final_response[:500] + ("..." if len(final_response) > 500 else ""))

    # ── Assertions ────────────────────────────────────────────
    print_section("VERIFICATION", "")
    passed = True

    # 1. At least one delegation
    if delegations:
        workers_used = [d["worker"] for d in delegations]
        print(f"  ✓  Brain delegated {len(delegations)} task(s): {workers_used}")
    else:
        print("  ✗  Brain did NOT delegate any task.")
        passed = False

    # 2. Developer was called
    dev_delegations = [d for d in delegations if d["worker"] == "developer"]
    if dev_delegations:
        print(f"  ✓  Developer worker was called ({len(dev_delegations)} time(s)).")
    else:
        print("  ✗  Developer worker was NOT called.")
        passed = False

    # 3. Final response contains valid Python code
    code_blocks = extract_python_code(final_response)
    if code_blocks:
        valid_blocks = [b for b in code_blocks if is_valid_python(b)]
        if valid_blocks:
            print(f"  ✓  Final response contains {len(valid_blocks)} valid Python code block(s).")
        else:
            print("  ✗  Code blocks found but none are syntactically valid Python.")
            passed = False
    else:
        # Fallback: check if any worker result has valid Python
        all_results = " ".join(d["result"] for d in delegations)
        worker_blocks = extract_python_code(all_results)
        valid_worker_blocks = [b for b in worker_blocks if is_valid_python(b)]
        if valid_worker_blocks:
            print(f"  ✓  Worker results contain {len(valid_worker_blocks)} valid Python code block(s).")
        else:
            print("  ✗  No valid Python code found in final response or worker results.")
            passed = False

    # 4. Final response is non-empty
    if final_response.strip():
        print(f"  ✓  Final response is non-empty ({len(final_response)} chars).")
    else:
        print("  ✗  Final response is empty.")
        passed = False

    print_section("RESULT", "")
    if passed:
        print("  ALL CHECKS PASSED ✓")
        sys.exit(0)
    else:
        print("  SOME CHECKS FAILED ✗")
        sys.exit(1)


if __name__ == "__main__":
    main()
