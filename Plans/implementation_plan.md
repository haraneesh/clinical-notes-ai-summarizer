# Clinical Document Multi-Agent Summarizer Plan

**Goal**: Build a trustworthy multi-agent system to summarize clinical documents using CrewAI and **Internal AthenaGPT API**.

## User Review Required
> [!IMPORTANT]
> **Internal API Requirement**: The system is connected to the internal AthenaGPT API (`/api/public/completion`).
> **Authorization**: Requires `ATHENA_API_KEY` in `.env`.

## Architecture
- **Framework**: CrewAI (for orchestration).
- **LLM**: Custom `AthenaGPTLLM` wrapper (in `src/llm.py`).
- **Agents**: Specialized agents configured with external YAML prompts.

### Functional Design
```ascii
+-----------------------+
|   Input Clinical Doc  |
|       (Text File)     |
+-----------+-----------+
            |
            v
+-----------------------+
|  CrewAI Orchestrator  |
+-----------+-----------+
            |
            +---------------------------------------------------------------+
            |               |               |               |               |
    +-------v------+ +------v-------+ +-----v--------+ +----v---------+ +---v----------+
    | Problems Agt | | Meds Agent   | | Allergies Agt| |  Imm Agent   | | Notes Agent  |
    | (Diagnosis)  | | (Rx List)    | | (Safety)     | | (Vaccines)   | | (Narrative)  |
    +-------+------+ +------+-------+ +-----+--------+ +----+---------+ +---+----------+
            |               |               |               |               |
            |               v               v               v               |
            +-----------> [LLM: AthenaGPT API] <--------------+
                            ^               ^
                            |               |
                    (Extracts & Structures Data)
                            |               |
            +---------------+---------------+---------------+
            |
            v
+-----------+-----------+
|    Master Agent       |
| (Synthesis & Checks)  | <-----> [LLM: AthenaGPT API]
+-----------+-----------+
            |
            v
+-----------+-----------+
|   Final JSON Output   |
+-----------------------+
```

## Implemented Changes

### Configuration
#### [NEW] `src/llm.py`
- Custom `BaseChatModel` implementation for Athena internal API.
- Handles message formatting (`instructions` + `message` schema).

#### [MODIFY] `src/agents.py`
- Uses `AthenaGPTLLM`.
- Loads agent personas from `src/agent_prompts/*.yaml`.

#### [NEW] `src/agent_prompts/`
- YAML files containing Role, Goal, and Backstory for each agent.

#### [NEW] `Plans/`
- Contains modular TDD instruction files (`01_TDD_Problems.txt`, etc.) for future development phases.

## Verification
- **Unit Tests**: `tests/` folder contains TDD tests.
- **Manual Verification**: `src/main.py` CLI demo.
