"""
setup_agents.py — One-time setup: creates the 4 Managed Agents and saves their IDs to .env.

Run once before using orchestrator.py:
    python setup_agents.py
"""

import os
import pathlib
import anthropic
from dotenv import load_dotenv

load_dotenv()

PROMPTS_DIR = pathlib.Path(__file__).parent / "prompts"


def load_prompt(name: str) -> str:
    """Load a system prompt from the prompts/ directory."""
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


def create_agents(client: anthropic.Anthropic) -> dict[str, str]:
    """Create the 4 Managed Agents and return a dict of name -> agent_id."""
    agents: dict[str, str] = {}

    # Brain — Opus 4.6 with adaptive thinking + delegate_task custom tool
    print("Creating Brain agent (claude-opus-4-6)...")
    brain = client.beta.agents.create(
        name="cerebro-operario-brain",
        model="claude-opus-4-6",
        system=load_prompt("brain"),
        thinking={"type": "adaptive"},
        tools=[
            {
                "type": "custom",
                "name": "delegate_task",
                "description": "Delegates a subtask to a specialized worker agent.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "worker": {
                            "type": "string",
                            "enum": ["developer", "tester", "revisor"],
                            "description": "The worker to delegate the task to.",
                        },
                        "task": {
                            "type": "string",
                            "description": "Detailed description of the subtask.",
                        },
                    },
                    "required": ["worker", "task"],
                },
            }
        ],
    )
    agents["brain"] = brain.id
    print(f"  Brain ID: {brain.id}")

    # Developer — Sonnet 4.6
    print("Creating Developer agent (claude-sonnet-4-6)...")
    developer = client.beta.agents.create(
        name="cerebro-operario-developer",
        model="claude-sonnet-4-6",
        system=load_prompt("developer"),
    )
    agents["developer"] = developer.id
    print(f"  Developer ID: {developer.id}")

    # Tester — Sonnet 4.6
    print("Creating Tester agent (claude-sonnet-4-6)...")
    tester = client.beta.agents.create(
        name="cerebro-operario-tester",
        model="claude-sonnet-4-6",
        system=load_prompt("tester"),
    )
    agents["tester"] = tester.id
    print(f"  Tester ID: {tester.id}")

    # Revisor — Haiku 4.5
    print("Creating Revisor agent (claude-haiku-4-5)...")
    revisor = client.beta.agents.create(
        name="cerebro-operario-revisor",
        model="claude-haiku-4-5",
        system=load_prompt("revisor"),
    )
    agents["revisor"] = revisor.id
    print(f"  Revisor ID: {revisor.id}")

    return agents


def save_to_env(agents: dict[str, str], env_path: pathlib.Path) -> None:
    """Persist agent IDs into the .env file, preserving existing variables."""
    env_path.touch(exist_ok=True)
    existing = env_path.read_text(encoding="utf-8")

    key_map = {
        "brain": "BRAIN_AGENT_ID",
        "developer": "DEVELOPER_AGENT_ID",
        "tester": "TESTER_AGENT_ID",
        "revisor": "REVISOR_AGENT_ID",
    }

    lines = existing.splitlines()
    updated_keys: set[str] = set()

    # Update existing lines in-place
    new_lines: list[str] = []
    for line in lines:
        replaced = False
        for worker, env_key in key_map.items():
            if line.startswith(f"{env_key}="):
                new_lines.append(f"{env_key}={agents[worker]}")
                updated_keys.add(env_key)
                replaced = True
                break
        if not replaced:
            new_lines.append(line)

    # Append any keys not yet present
    for worker, env_key in key_map.items():
        if env_key not in updated_keys:
            new_lines.append(f"{env_key}={agents[worker]}")

    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"\nAgent IDs saved to {env_path}")


def main() -> None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY not set. Add it to your .env file or environment."
        )

    client = anthropic.Anthropic(api_key=api_key)
    agents = create_agents(client)

    env_path = pathlib.Path(__file__).parent / ".env"
    save_to_env(agents, env_path)

    print("\nSetup complete. You can now run:")
    print('  python orchestrator.py "<your task here>"')


if __name__ == "__main__":
    main()
