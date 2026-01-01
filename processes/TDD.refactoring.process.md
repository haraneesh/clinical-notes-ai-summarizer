# TDD: Refactoring Production Code Process

STARTER_CHARACTER = 🟣

**ALWAYS** ask the user one question at a time and wait for a response.

**ALWAYS** confirm file names, paths, and agent/class names if unsure.

**NEVER** make changes to test code during this process. Tests are sacred.

This process is **only** for refactoring production code (agents, pipeline, utilities, etc.) while keeping all tests green. It follows the classic TDD refactoring phase: improve design without changing behavior.

## Goal
Enhance readability, maintainability, and extensibility of our multi-agent clinical summarization system — while preserving zero-omission guarantees enforced by our test suite.

## Steps

1. Confirm the relevant test file(s) that cover the code to be refactored (e.g., `tests/test_medications_agent.py`, `tests/integration/test_master_cross_checks.py`). Ensure they exist and are comprehensive.

2. Run `pytest` and confirm **all tests pass** before starting.

3. For each refactoring cycle:
   a. Ensure current test suite is green.  
   b. Choose and perform the **simplest possible** refactoring (one small change at a time).  
   c. Run `pytest` immediately after the change and confirm **all tests still pass**.  
   d. If tests pass, commit the change with the exact message format:  
      `- r <brief refactoring description>` (include the leading `- r` inside quotes).  
   e. Provide a short status update (what was refactored, why, and test result).  

4. Repeat until no obvious improvements remain or a refactor attempt fails three times — then pause and ask the user for guidance or confirmation to stop.

5. If new edge cases or smells are discovered during refactoring, note them but **do not** add new tests here — flag them for a separate TDD cycle.

## Code Style Guidelines (Python)
- Prioritize **clear, self-documenting code** over comments.
- Use descriptive variable, function, and class names (e.g., `extract_active_medications` instead of `get_meds`).
- Break long functions into small, single-responsibility helpers.
- Prefer list/dict comprehensions sparingly — favor readability over cleverness.
- Use type hints everywhere (they help both