---
sessionId: session-260612-132901-h01f
---

# Requirements (v2 — Groq/Llama Free Tier)

### Visão Geral & Objetivos

Adaptar o ecossistema **Cérebro-Operário** para rodar com **Groq + Llama (gratuito)** em vez da API paga da Anthropic, mantendo a arquitetura multi-agente em Python puro (sem Aider CLI) e eliminando custos de assinatura.

### Escopo

**In Scope:**
- Substituir Anthropic SDK por chamadas à API do Groq (OpenAI-compatible)
- Manter os 4 papéis: Brain, Developer, Tester, Revisor
- Reescrever `orchestrator.py` e `workers.py` para usar `groq` SDK
- Implementar tool use manual (loop de tool calls) já que Groq não tem Managed Agents
- Substituir `setup_agents.py` por `config.py` (configuração local, sem criação de agentes remotos)
- Atualizar `.env`, `requirements.txt` e `README.md`
- Cenário de teste end-to-end com Groq

**Out of Scope:**
- Interface gráfica (UI)
- Integração com Jira, Slack ou outras ferramentas externas
- Persistência de histórico em banco de dados
- Manter compatibilidade com Anthropic Managed Agents

### User Stories

- Como usuário, quero submeter uma tarefa complexa de desenvolvimento e receber uma resposta consolidada com código implementado, testado e revisado — **sem pagar por assinatura**.
- Como operador, quero usar modelos Llama gratuitos via Groq, com o Brain usando o modelo mais capaz e os Workers usando modelos mais leves para economizar rate limits.

### Requisitos Funcionais

1. O Brain recebe o prompt do usuário e decide quais Workers acionar via tool call `delegate_task`.
2. O Orquestrador detecta a tool call na resposta do Brain e chama o Worker correspondente.
3. Cada Worker faz uma chamada independente à API do Groq e retorna o resultado.
4. O Orquestrador injeta o resultado como `tool` message no histórico do Brain.
5. O Brain consolida e retorna a resposta final ao usuário.

# Technical Design

### Arquitetura

```mermaid
graph TD
    User((Usuário)) -->|prompt| Orch[Orquestrador Python]
    Orch -->|chat.completions - tool_choice| Brain[Brain - llama-3.3-70b]
    Brain -->|tool_call: delegate_task| Orch
    Orch -->|chat.completions| Dev[Developer - llama-3.1-8b]
    Orch -->|chat.completions| Test[Tester - llama-3.1-8b]
    Orch -->|chat.completions| Rev[Revisor - llama-3.1-8b]
    Dev & Test & Rev -->|resultado| Orch
    Orch -->|role: tool, tool_call_id| Brain
    Brain -->|resposta final| Orch
    Orch -->|resposta| User
```

### Decisões Técnicas

 Decisão | Escolha | Rationale |
---|---|---|
 Provider | Groq (gratuito) | Sem custo, modelos Llama de alta qualidade, API OpenAI-compatible |
 SDK | `groq` Python SDK | Wrapper oficial sobre a API OpenAI-compatible do Groq |
 Brain model | `llama-3.3-70b-versatile` | Modelo mais capaz disponível no Groq, ideal para orquestração |
 Worker models | `llama-3.1-8b-instant` | Mais rápido e com maior rate limit para tarefas de execução |
 Tool use | OpenAI-style function calling | Groq suporta `tools` + `tool_choice` no padrão OpenAI |
 Agentes | Configuração local em `config.py` | Sem criação remota — cada chamada é stateless com system prompt |

### Componentes

#### Agentes (configuração local — sem criação remota)

 Agente | Modelo Groq | System Prompt Focus |
---|---|---|
 Brain | `llama-3.3-70b-versatile` | Decomposição de tarefas, orquestração, uso da tool `delegate_task` |
 Developer | `llama-3.1-8b-instant` | Implementação de código limpo, resolução de problemas |
 Tester | `llama-3.1-8b-instant` | Casos de borda, validação funcional, cobertura de testes |
 Revisor | `llama-3.1-8b-instant` | Padrões de código, segurança, conformidade |

#### Ferramenta `delegate_task` (OpenAI-style, passada ao Brain)

```python
{
    "type": "function",
    "function": {
        "name": "delegate_task",
        "description": "Delega uma subtarefa a um worker especializado.",
        "parameters": {
            "type": "object",
            "properties": {
                "worker": {"type": "string", "enum": ["developer", "tester", "revisor"]},
                "task": {"type": "string", "description": "Descrição detalhada da subtarefa"}
            },
            "required": ["worker", "task"]
        }
    }
}
```

#### Orquestrador Python (`orchestrator.py`)

- Carrega `GROQ_API_KEY` do `.env`
- Chama `groq.chat.completions.create()` com o Brain model + tool `delegate_task`
- Loop: se `finish_reason == "tool_calls"`, processa cada tool call
- Para cada delegação: chama `run_worker(worker, task)` de `workers.py`
- Injeta resultado como mensagem `{"role": "tool", "tool_call_id": ..., "content": resultado}` no histórico
- Repete até `finish_reason == "stop"` → exibe resposta final

### Estrutura de Arquivos

```
cerebro-operario/
├── config.py              # Modelos Groq, nomes dos workers, tool schema (novo)
├── orchestrator.py        # Orquestrador principal (reescrito para Groq)
├── workers.py             # Lógica de chamadas aos Workers via Groq (reescrito)
├── prompts/
│   ├── brain.md           # System prompt do Brain (mantido)
│   ├── developer.md       # System prompt do Developer (mantido)
│   ├── tester.md          # System prompt do Tester (mantido)
│   └── revisor.md         # System prompt do Revisor (mantido)
├── .env                   # GROQ_API_KEY (substitui ANTHROPIC_API_KEY)
├── requirements.txt       # groq, python-dotenv
├── setup_agents.py        # Mantido para referência histórica (não usado)
└── test_flow.py           # Cenário de teste end-to-end (atualizado)
```

### Riscos

 Risco | Mitigação |
---|---|
 Rate limit do Groq (free tier) | Usar `llama-3.1-8b-instant` nos Workers (maior RPM); adicionar retry com backoff |
 Tool use inconsistente em modelos menores | Brain usa `llama-3.3-70b-versatile` que tem melhor suporte a function calling |
 Worker retorna erro | Brain recebe o erro como `tool` message e decide como proceder |
 Loops longos consomem rate limit | Limitar profundidade de delegação no system prompt do Brain |

# Testing

### Abordagem de Validação

O arquivo `test_flow.py` submete uma tarefa real ao ecossistema e verifica o fluxo completo com Groq.

### Cenário Principal

**Tarefa de teste:** `"Crie uma função Python que calcula o n-ésimo número de Fibonacci de forma eficiente."`

**Verificações:**
1. Brain emite pelo menos um `tool_calls` com `function.name == "delegate_task"`
2. Developer recebe a subtarefa e retorna código Python válido
3. Tester recebe o código e retorna casos de teste
4. Revisor recebe o código e retorna feedback de conformidade
5. Brain consolida e retorna resposta final com código + testes + revisão

### Edge Cases

- Rate limit do Groq → retry automático com backoff exponencial
- Worker retorna erro → Brain recebe o erro como `tool` message e decide como proceder
- Brain não delega nenhuma tarefa (responde diretamente) → fluxo deve funcionar sem travar
- Múltiplas tool calls em paralelo → cada `tool_call_id` deve ser respondido corretamente

# Delivery Steps

### ✓ Step 1: Criar config.py e atualizar requirements.txt e .env para Groq
A configuração local do ecossistema aponta para Groq e os modelos Llama corretos.

- Criar `config.py` com:
  - `BRAIN_MODEL = "llama-3.3-70b-versatile"`
  - `WORKER_MODEL = "llama-3.1-8b-instant"`
  - `DELEGATE_TASK_TOOL` — schema OpenAI-style da tool `delegate_task`
  - `WORKER_SYSTEM_PROMPTS` — dict carregando os arquivos `prompts/*.md`
- Atualizar `requirements.txt`: substituir `anthropic>=0.52.0` por `groq>=0.11.0`
- Atualizar `.env` (ou `.env.example`): substituir `ANTHROPIC_API_KEY` por `GROQ_API_KEY`
- Atualizar `README.md`: documentar novo setup (`export GROQ_API_KEY=gsk_...` → `python orchestrator.py "<prompt>"`)

### ✓ Step 2: Reescrever workers.py para Groq
A função `run_worker(worker_name, task)` faz uma chamada direta à API do Groq e retorna o resultado.

- Reescrever `workers.py` com função `run_worker(worker_name: str, task: str) -> str`
- Inicializar `groq.Groq()` com `GROQ_API_KEY` do `.env`
- Carregar system prompt do worker a partir de `config.WORKER_SYSTEM_PROMPTS[worker_name]`
- Chamar `client.chat.completions.create(model=WORKER_MODEL, messages=[system, user])`
- Retornar `response.choices[0].message.content`
- Adicionar retry com backoff exponencial para erros de rate limit (429)

### ✓ Step 3: Reescrever orchestrator.py para Groq com tool use loop
O orquestrador gerencia o loop de tool calls do Brain via API do Groq.

- Reescrever `orchestrator.py` com função `run(user_prompt: str, delegations_log=None) -> str`
- Inicializar `groq.Groq()` e montar `messages = [{"role": "system", ...}, {"role": "user", ...}]`
- Loop principal:
  - Chamar `client.chat.completions.create(model=BRAIN_MODEL, tools=[DELEGATE_TASK_TOOL], messages=messages)`
  - Se `finish_reason == "tool_calls"`: processar cada tool call, chamar `run_worker()`, appender `{"role": "tool", "tool_call_id": ..., "content": resultado}` ao histórico
  - Se `finish_reason == "stop"`: retornar `response.choices[0].message.content`
- Manter `delegations_log` para instrumentação do `test_flow.py`
- CLI via `argparse` no `if __name__ == "__main__":`

### ✓ Step 4: Atualizar test_flow.py e validar end-to-end com Groq
O fluxo completo é validado com Groq e os resultados são verificados.

- Atualizar `test_flow.py` para usar o novo `orchestrator.run()`
- Verificar que pelo menos um `delegate_task` foi emitido pelo Brain
- Verificar que a resposta final contém código Python válido
- Imprimir relatório: delegações realizadas, Workers acionados, resposta final
- Verificar que `py_compile` passa em todos os arquivos Python modificados