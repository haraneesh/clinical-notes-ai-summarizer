# Clinical Aggregator Multi-Agent System 🏥

A robust multi-agent system for summarizing clinical documents using **CrewAI** and **Internal AthenaGPT API**.

## Architecture
- **Framework**: CrewAI
- **LLM**: Custom `AthenaGPTLLM` wrapper for internal API (`/api/public/completion`).
- **Agents**:
  - `ProblemsAgent`
  - `MedicationsAgent`
  - `AllergiesAgent`
  - `ImmunizationsAgent`
  - `ProviderNotesAgent`
  - `MasterAgent`

## Features
- **External Prompts**: Agent personas are defined in YAML files (`src/agent_prompts/`).
- **TDD-First**: Development is driven by strict test plans (`Plans/`).
- **Safety Checks**: Master agent cross-references allergies with medications.

## Setup

1. **Python Environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configuration**:
   Copy the example env file and add your credentials:
   ```bash
   cp .env.example .env
   ```
   
   Ensure `.env` contains:
   ```
   ATHENA_API_KEY=your_key_here
   ATHENA_MODEL=gpt-4o-mini-2024-07-18
   ```

## Usage

### Run Demo
Summarize a sample clinical note:
```bash
python src/main.py --document samples/note1.txt
```

### Run Tests (Regression)
Execute the full regression suite to ensure system stability. This **must** be run after any code alteration:
```bash
python3 -m pytest clinical_summarizer/tests/
```
*Note: Requires valid credentials in `.env`.*

## Project Structure
- `src/`: Source code.
  - `agents.py`: CrewAI Agent definitions.
  - `agent_prompts/`: YAML files for agent roles/prompts.
  - `llm.py`: Custom wrapper for AthenaGPT API.
  - `main.py`: CLI Entry point.
- `tests/`: Pytest suite (TDD).
- `samples/`: Synthetic clinical notes.
- `Plans/`: TDD prompts and Implementation plans.
