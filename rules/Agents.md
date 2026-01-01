# AGENTS.md – Guidelines for Multi-Agent Clinical Summarization System

## Core Principle: Test-Driven Development (TDD)
We follow strict TDD:
1. **Write or update tests first** — for new features, bug fixes, or agent behavior changes.
2. Run tests and confirm they fail (or are missing).
3. Implement the minimal code to make tests pass.
4. Refactor if needed, ensuring all tests remain green.
5. Repeat.

This ensures high recall, prevents regressions, and builds trustworthiness into the system.

## Development Environment Tips
- Activate virtual environment: `source .venv/bin/activate` (Mac/Linux) or `.venv\Scripts\activate` (Windows).
- Install dependencies: `pip install -r requirements.txt`.
- Run the full pipeline: `python main.py --document samples/note1.txt`.
- Use Antigravity Agent Manager (Cmd + L) to monitor and delegate agents.

## Agent Roles
- **Problems Agent**: Extracts active/chronic problems and history.
- **Medications Agent**: Extracts all medications (dose, route, frequency); flags status.
- **Allergies Agent**: Extracts allergies with reaction severity.
- **Immunizations Agent**: Extracts vaccine history and status.
- **Provider Notes Agent**: Summarizes assessments, plans, and narrative.
- **Master Synthesis Agent**: Integrates sections and performs cross-checks (e.g., med-allergy conflicts).
- **Verifier Critic Agent** (optional): Audits final output against original document.

## Agent Creation Guidelines
Create agents to use local LLMs such as Ollama.

## TDD Workflow Instructions
1. **Start with a test**:
   - Add a new test file or case in `tests/` (e.g., `tests/test_medications_agent.py`).
   - Use realistic synthetic clinical snippets as input.
   - Assert expected outputs (e.g., exact medication list, flagged conflicts).

2. **Run tests**:
   - All tests: `pytest`
   - Specific file: `pytest tests/test_medications_agent.py`
   - Watch mode: `pytest -f` or `ptw`

3. **Delegate to agents with TDD in mind**:
   - Prompt example:  
     "First, write failing pytest cases for extracting discontinued medications. Then implement only the code needed in MedicationsAgent to make all tests pass."

4. **Before approving any code change**:
   - Confirm all tests pass: `pytest`
   - No key facts omitted in sample runs.

5. **Add tests for**:
   - Edge cases (ambiguous phrasing, negated facts like "no known allergies").
   - Cross-agent consistency (master correctly flags conflicts).
   - Output format stability.

## Contribution / Agent Delegation Rules
- Title format: `[TDD: <Agent/Feature>] <Description>`
- Never implement features without accompanying tests.
- When an agent proposes code, ask: "What tests should fail now and pass after this change?"
- Prioritize **zero-omission recall** in tests — use multiple synthetic documents covering common clinical patterns.

This system is built for clinical trust: TDD is not optional — it's our primary defense against errors.
