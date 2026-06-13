# Cérebro-Operário

Multi-agent ecosystem powered by **Groq + Llama** (free tier). A Brain agent decomposes complex tasks and delegates subtasks to specialized Workers (Developer, Tester, Revisor) — all running on Groq's free API.

## Architecture

```
User → Orchestrator → Brain (llama-3.3-70b-versatile)
                          ↓ delegate_task tool call
                      Developer / Tester / Revisor (llama-3.1-8b-instant)
                          ↓ result
                      Brain → consolidated final response → User
```

## Setup

### 1. Get a free Groq API key

Sign up at <https://console.groq.com> and generate an API key (`gsk_...`).

### 2. Configure the environment

```bash
cp .env.example .env
# Edit .env and set your GROQ_API_KEY
```

Or export it directly (persists across sessions if added to `~/.bashrc`):

```bash
export GROQ_API_KEY=gsk_your_key_here
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Usage

```bash
python orchestrator.py "Crie uma função Python que calcula o n-ésimo Fibonacci de forma eficiente."
```

## End-to-end test

```bash
python test_flow.py
```

Verifies that the Brain delegates to at least the Developer worker and that the final response contains valid Python code.

## Files

| File | Description |
|---|---|
| `config.py` | Groq models, tool schema, system prompt loader |
| `orchestrator.py` | Main loop: Brain tool-call cycle via Groq |
| `workers.py` | Worker calls via Groq with retry/backoff |
| `prompts/` | System prompts for Brain, Developer, Tester, Revisor |
| `test_flow.py` | End-to-end validation |
| `setup_agents.py` | Legacy Anthropic Managed Agents setup (not used) |

## Models

| Agent | Model | Notes |
|---|---|---|
| Brain | `llama-3.3-70b-versatile` | Best function-calling support on Groq |
| Developer / Tester / Revisor | `llama-3.1-8b-instant` | Fast, high RPM on free tier |
