---
sessionId: session-260612-122351-jscm
---

# Requirements

### Visão Geral
O objetivo é criar um ecossistema de agentes de IA baseado no modelo **Cérebro-Operário** (Orquestrador-Executores). Isso otimiza custos e performance ao usar modelos altamente inteligentes (Opus) para o planejamento e modelos mais eficientes/baratos (Sonnet/Haiku) para a execução.

### Escopo
- **In Scope**:
    - Definição de 4 perfis de agentes: Brain, Developer, Tester, Revisor.
    - Implementação de um orquestrador usando **Anthropic Managed Agents**.
    - Fluxo de trabalho automatizado onde o Brain delega subtarefas.
    - Otimização de custos via seleção de modelos por tarefa.
- **Out of Scope**:
    - Interface gráfica (UI) complexa (inicialmente via CLI/Script).
    - Integração com ferramentas de terceiros (ex: Jira, Slack) nesta fase inicial.


# Technical Design

### Arquitetura de Managed Agents
Utilizaremos a infraestrutura da Anthropic para hospedar os agentes, aproveitando o sandbox seguro para execução de tarefas.

#### Componentes
1.  **Cérebro (Brain)**:
    - **Modelo**: `claude-opus-4-6` (Máxima inteligência).
    - **Função**: Analisa o prompt do usuário, divide em tarefas menores e chama a ferramenta `delegate_task`.
2.  **Operários (Workers)**:
    - **Developer**: `claude-sonnet-4-6`. Implementa o código.
    - **Tester**: `claude-sonnet-4-6`. Valida a implementação.
    - **Revisor**: `claude-haiku-4-5` ou `sonnet-4-6`. Valida conformidade via regras em prompt.
3.  **Orquestrador (Client Application)**:
    - Script Python que gerencia as `Sessions`.
    - Atua como ponte: recebe o `tool_use` do Brain e inicia a `Session` do Worker correspondente.

### Diagrama de Fluxo
```mermaid
graph TD
    User((Usuário)) -->|Pergunta| Orchestrator[Orquestrador Python]
    Orchestrator -->|Inicia Sessão| Brain[Agent Cérebro - Opus]
    Brain -->|tool: delegate_task| Orchestrator
    Orchestrator -->|Inicia Sessão| Worker[Worker Dev/Test/Rev - Sonnet/Haiku]
    Worker -->|Resultado| Orchestrator
    Orchestrator -->|Retorna Tool Result| Brain
    Brain -->|Resposta Final| Orchestrator
    Orchestrator -->|Resposta| User
```

### Decisões Técnicas
- **Managed Agents**: Escolhido pela facilidade de manutenção e segurança do ambiente de execução (containers isolados).
- **Custom Tools**: O Brain usará ferramentas customizadas para se comunicar com o "mundo exterior" (os outros agentes).
- **Prompt-Based Revisor**: Facilita a atualização de regras sem necessidade de mexer em código de validação complexo.


# Delivery Steps

###   Step 1: Configuração dos Agentes no Managed Agents
Definição detalhada dos System Prompts para cada agente:
- **Brain**: Focado em decomposição de tarefas e orquestração.
- **Developer**: Focado em codificação limpa e resolução de problemas.
- **Tester**: Focado em casos de borda e validação funcional.
- **Revisor**: Focado em padrões, segurança e conformidade.
- Criação dos agentes via API da Anthropic (`/v1/agents`).


###   Step 2: Desenvolvimento do Orquestrador de Sessões
Desenvolvimento de um script (Python) para gerenciar o ciclo de vida das sessões.
- Implementação da ferramenta customizada `delegate_task` que permite ao Brain chamar os Workers.
- Lógica de captura de eventos e repasse de informações entre sessões.
- Configuração do modelo Opus 4.6 para o Brain e Sonnet 4.6/Haiku 4.5 para os Workers.


###   Step 3: Validação do Fluxo Cérebro-Operário
Criação de um cenário de teste para validar o fluxo completo.
- Submissão de uma tarefa complexa ao Brain.
- Verificação da delegação para Dev, Test e Revisor.
- Consolidação da resposta final para o usuário.
