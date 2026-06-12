# Cérebro-Operário

A multi-agent AI ecosystem where an intelligent orchestrator (Brain/Opus) decomposes complex tasks and delegates subtasks to specialized worker agents (Developer, Tester, Revisor), optimizing cost and performance.

## Architecture

```
User → Orchestrator → Brain (Opus 4.6)
                          ↓ delegate_task
                      Developer (Sonnet 4.6)
                      Tester    (Sonnet 4.6)
                      Revisor   (Haiku 4.5)
                          ↓ results
                      Brain consolidates → User
```

## Agents

| Agent     | Model               | Role                                      |
|-----------|---------------------|-------------------------------------------|
| Brain     | claude-opus-4-6     | Decomposes tasks, orchestrates workers    |
| Developer | claude-sonnet-4-6   | Implements clean, typed Python code       |
| Tester    | claude-sonnet-4-6   | Writes pytest test cases                  |
| Revisor   | claude-haiku-4-5    | Reviews PEP8, security, best practices    |

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure your API key

Create a `.env` file in the project root:

```
ANTHROPIC_API_KEY=your_api_key_here
```

### 3. Create the agents (one-time setup)

```bash
python setup_agents.py
```

This creates the 4 Managed Agents on Anthropic and saves their IDs to `.env`.

## Usage

```bash
python orchestrator.py "<your task here>"
```

**Example:**

```bash
python orchestrator.py "Create a Python function that validates email addresses using regex"
```

## End-to-End Test

```bash
python test_flow.py
```

Submits a Fibonacci task, verifies that the Brain delegates to workers, and checks that the final response contains valid Python code.

## File Structure

```
cerebro-operario/
├── setup_agents.py        # One-time agent creation
├── orchestrator.py        # Main orchestration loop
├── workers.py             # Worker session execution
├── test_flow.py           # End-to-end validation
├── prompts/
│   ├── brain.md           # Brain system prompt
│   ├── developer.md       # Developer system prompt
│   ├── tester.md          # Tester system prompt
│   └── revisor.md         # Revisor system prompt
├── .env                   # API key + agent IDs (not committed)
└── requirements.txt       # Python dependencies
```

## How It Works

1. `orchestrator.py` creates a Brain session and sends the user's prompt.
2. The Brain uses the `delegate_task` tool to assign subtasks to workers.
3. The orchestrator intercepts each `agent.custom_tool_use` event, runs the appropriate worker session via `workers.py`, and returns the result as `user.custom_tool_result`.
4. The Brain consolidates all worker results and returns the final response.
