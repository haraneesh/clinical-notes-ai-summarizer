# CAMS: Clinical Aggregator Multi-Agent System 🏥

A robust multi-agent system for summarizing clinical documents using **CrewAI** and **Internal AthenaGPT API**.

## Architecture
- **Framework**: CrewAI
- **LLM**: Custom `GenericClinicalLLM` wrapper for internal API.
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
   API_KEY=your_key_here
   LLM_MODEL=gpt-4o-mini
   API_URL=https://api.example.com/v1/completion
   ```

## Usage

### Run Demo
Summarize a sample clinical note:
```bash
python src/main.py --document samples/note1.txt
```

### Run TAO Web Agent
Run a simple Thought-Act-Observe (TAO) web agent using the same internal AthenaGPT API credentials in `.env`:
```bash
python src/tao_agent.py --query "What are the key contraindications for ibuprofen?" --show-trace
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
