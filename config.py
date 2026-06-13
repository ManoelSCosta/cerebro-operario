"""
config.py — Local configuration for the Cérebro-Operário ecosystem (Groq/Llama).
"""

import pathlib

BRAIN_MODEL = "llama-3.3-70b-versatile"
WORKER_MODEL = "llama-3.1-8b-instant"

DELEGATE_TASK_TOOL = {
    "type": "function",
    "function": {
        "name": "delegate_task",
        "description": "Delega uma subtarefa a um worker especializado.",
        "parameters": {
            "type": "object",
            "properties": {
                "worker": {
                    "type": "string",
                    "enum": ["developer", "tester", "revisor"],
                    "description": "O worker que receberá a subtarefa.",
                },
                "task": {
                    "type": "string",
                    "description": "Descrição detalhada da subtarefa.",
                },
            },
            "required": ["worker", "task"],
        },
    },
}

_PROMPTS_DIR = pathlib.Path(__file__).parent / "prompts"


def _load(name: str) -> str:
    return (_PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


WORKER_SYSTEM_PROMPTS: dict[str, str] = {
    "brain": _load("brain"),
    "developer": _load("developer"),
    "tester": _load("tester"),
    "revisor": _load("revisor"),
}
