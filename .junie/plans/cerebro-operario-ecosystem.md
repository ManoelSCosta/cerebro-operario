---
sessionId: session-260612-132901-h01f
---

# Requirements

### Visão Geral & Objetivos

Implementar o ecossistema **Cérebro-Operário** — um sistema multi-agente onde um agente orquestrador inteligente (Brain/Opus) decompõe tarefas complexas e delega subtarefas a agentes executores especializados (Workers/Sonnet/Haiku), otimizando custo e performance.

### Escopo

**In Scope:**
- 4 agentes Managed Agents: Brain, Developer, Tester, Revisor
- Script Python orquestrador que gerencia o ciclo de vida das sessões
- Ferramenta customizada `delegate_task` para o Brain chamar Workers
- Fluxo completo: usuário → Brain → Workers → resposta consolidada
- Cenário de teste de validação end-to-end

**Out of Scope:**
- Interface gráfica (UI)
- Integração com Jira, Slack ou outras ferramentas externas
- Persistência de histórico em banco de dados

### User Stories

- Como usuário, quero submeter uma tarefa complexa de desenvolvimento e receber uma resposta consolidada com código implementado, testado e revisado.
- Como operador, quero que o custo seja otimizado automaticamente — tarefas simples usam Haiku, tarefas complexas usam Sonnet, e apenas o planejamento usa Opus.

### Requisitos Funcionais

1. O Brain recebe o prompt do usuário e decompõe em subtarefas via `delegate_task`.
2. O Orquestrador intercepta chamadas `delegate_task` e inicia sessões dos Workers correspondentes.
3. Cada Worker executa sua subtarefa e retorna o resultado ao Orquestrador.
4. O Orquestrador repassa os resultados ao Brain como `tool_result`.
5. O Brain consolida e retorna a resposta final ao usuário.

# Technical Design

### Arquitetura

```mermaid
graph TD
    User((Usuário)) -->|prompt| Orch[Orquestrador Python]
    Orch -->|sessions.create| Brain[Brain Agent - Opus 4.6]
    Brain -->|agent.custom_tool_use: delegate_task| Orch
    Orch -->|sessions.create| Dev[Developer - Sonnet 4.6]
    Orch -->|sessions.create| Test[Tester - Sonnet 4.6]
    Orch -->|sessions.create| Rev[Revisor - Haiku 4.5]
    Dev & Test & Rev -->|resultado| Orch
    Orch -->|user.custom_tool_result| Brain
    Brain -->|agent.message final| Orch
    Orch -->|resposta| User
```

### Decisões Técnicas

 Decisão | Escolha | Rationale |
---|---|---|
 Surface | Managed Agents | Anthropic gerencia o loop e o container de execução |
 Brain model | `claude-opus-4-6` + `thinking: {type: "adaptive"}` | Máxima inteligência para decomposição de tarefas |
 Worker models | `claude-sonnet-4-6` (Dev/Test), `claude-haiku-4-5` (Revisor) | Custo-benefício por tipo de tarefa |
 Delegação | Custom tool `delegate_task` no Brain | Permite ao Brain chamar Workers de forma estruturada |
 Agentes | Criados uma vez, IDs persistidos em `.env` | Padrão obrigatório: `agents.create()` é setup, não hot path |

### Componentes

#### Agentes (criados via `agents.create()` — setup único)

 Agente | Modelo | System Prompt Focus |
---|---|---|
 Brain | `claude-opus-4-6` | Decomposição de tarefas, orquestração, uso da tool `delegate_task` |
 Developer | `claude-sonnet-4-6` | Implementação de código limpo, resolução de problemas |
 Tester | `claude-sonnet-4-6` | Casos de borda, validação funcional, cobertura de testes |
 Revisor | `claude-haiku-4-5` | Padrões de código, segurança, conformidade |

#### Ferramenta `delegate_task` (definida no Brain)

```python
{
    "type": "custom",
    "name": "delegate_task",
    "description": "Delega uma subtarefa a um worker especializado.",
    "input_schema": {
        "type": "object",
        "properties": {
            "worker": {"type": "string", "enum": ["developer", "tester", "revisor"]},
            "task": {"type": "string", "description": "Descrição detalhada da subtarefa"}
        },
        "required": ["worker", "task"]
    }
}
```

#### Orquestrador Python (`orchestrator.py`)

- Carrega IDs dos agentes do `.env`
- Inicia sessão do Brain com o prompt do usuário
- Loop de streaming: captura `agent.custom_tool_use` com `tool_name == "delegate_task"`
- Para cada delegação: inicia sessão do Worker, aguarda resultado, retorna `user.custom_tool_result` ao Brain
- Exibe resposta final ao usuário

### Estrutura de Arquivos

```
cerebro-operario/
├── setup_agents.py        # Cria os 4 agentes e salva IDs no .env
├── orchestrator.py        # Orquestrador principal (hot path)
├── workers.py             # Lógica de execução de sessões dos Workers
├── prompts/
│   ├── brain.md           # System prompt do Brain
│   ├── developer.md       # System prompt do Developer
│   ├── tester.md          # System prompt do Tester
│   └── revisor.md         # System prompt do Revisor
├── .env                   # ANTHROPIC_API_KEY + IDs dos agentes
├── requirements.txt       # anthropic, python-dotenv
└── test_flow.py           # Cenário de teste end-to-end
```

### Riscos

 Risco | Mitigação |
---|---|
 Stream drop durante delegação | Reconexão com consolidação de eventos por ID |
 Worker retorna erro | Brain recebe o erro como `tool_result` e decide como proceder |
 Custo elevado em loops longos | Limitar profundidade de delegação no system prompt do Brain |

# Testing

### Abordagem de Validação

O arquivo `test_flow.py` submete uma tarefa real ao ecossistema e verifica o fluxo completo.

### Cenário Principal

**Tarefa de teste:** `"Crie uma função Python que calcula o n-ésimo número de Fibonacci de forma eficiente."`

**Verificações:**
1. Brain recebe o prompt e emite pelo menos um `agent.custom_tool_use` com `tool_name == "delegate_task"`
2. Developer recebe a subtarefa e retorna código Python válido
3. Tester recebe o código e retorna casos de teste
4. Revisor recebe o código e retorna feedback de conformidade
5. Brain consolida e retorna resposta final com código + testes + revisão

### Edge Cases

- Worker retorna erro → Brain deve lidar graciosamente e tentar alternativa ou informar o usuário
- Brain não delega nenhuma tarefa (responde diretamente) → fluxo deve funcionar sem travar
- Múltiplas delegações em sequência → cada `custom_tool_use_id` deve ser respondido corretamente

# Delivery Steps

### ✓ Step 1: Definir System Prompts e criar os 4 agentes via setup_agents.py
Os 4 agentes Managed Agents estão criados na Anthropic e seus IDs persistidos no `.env`.

- Criar `prompts/brain.md`: foco em decomposição de tarefas, instrução explícita para usar `delegate_task` antes de responder, e consolidação de resultados dos Workers
- Criar `prompts/developer.md`: foco em código limpo, tipagem, docstrings e resolução de problemas
- Criar `prompts/tester.md`: foco em casos de borda, cobertura funcional e formato de saída dos testes
- Criar `prompts/revisor.md`: foco em padrões PEP8, segurança e conformidade — regras via prompt
- Criar `setup_agents.py` que chama `client.beta.agents.create()` para cada agente com o model e system prompt corretos
- O Brain recebe a tool customizada `delegate_task` com schema `{worker: enum, task: string}`
- Salvar os 4 IDs retornados em `.env` (ex: `BRAIN_AGENT_ID`, `DEVELOPER_AGENT_ID`, etc.)
- Criar `requirements.txt` com `anthropic` e `python-dotenv`

### ✓ Step 2: Implementar workers.py — execução de sessões dos Workers
A função `run_worker_session(worker_name, task)` executa uma sessão de Worker e retorna o resultado como string.

- Criar `workers.py` com função `run_worker_session(client, worker_name: str, task: str) -> str`
- Carregar o ID do agente Worker correto a partir do `.env` com base em `worker_name`
- Criar sessão via `client.beta.sessions.create(agent={...})`
- Usar o padrão stream-first: abrir stream, enviar `user.message` com a task, iterar eventos
- Capturar `agent.message` para acumular o texto de resposta
- Encerrar loop em `session.status_idle` ou `session.status_terminated`
- Retornar o texto consolidado da resposta do Worker

### ✓ Step 3: Implementar orchestrator.py — loop principal Cérebro-Operário
O orquestrador recebe o prompt do usuário, gerencia a sessão do Brain e despacha delegações para Workers.

- Criar `orchestrator.py` com função `run(user_prompt: str)`
- Carregar `BRAIN_AGENT_ID` do `.env` e criar sessão do Brain
- Usar padrão stream-first: abrir stream, enviar `user.message`, iterar eventos
- Ao receber `agent.custom_tool_use` com `tool_name == "delegate_task"`:
  - Extrair `worker` e `task` do `event.input`
  - Chamar `run_worker_session(client, worker, task)` de `workers.py`
  - Enviar `user.custom_tool_result` com o resultado de volta ao Brain
  - Reabrir stream para continuar (loop externo)
- Ao receber `agent.message` sem tool calls pendentes: imprimir resposta final
- Encerrar em `session.status_terminated`
- Adicionar `if __name__ == "__main__":` com `argparse` para uso via CLI

### ✓ Step 4: Criar test_flow.py e validar o fluxo end-to-end
O fluxo completo Cérebro-Operário é validado com uma tarefa real e os resultados são verificados.

- Criar `test_flow.py` com a tarefa de teste: `"Crie uma função Python eficiente para calcular o n-ésimo Fibonacci"`
- Instrumentar o orquestrador para registrar cada delegação (`worker`, `task`, `result`)
- Verificar que pelo menos um `delegate_task` foi emitido pelo Brain
- Verificar que a resposta final contém código Python válido
- Imprimir relatório: delegações realizadas, Workers acionados, resposta final
- Documentar no `README.md` como executar: `python setup_agents.py` (uma vez) → `python orchestrator.py "<prompt>"`