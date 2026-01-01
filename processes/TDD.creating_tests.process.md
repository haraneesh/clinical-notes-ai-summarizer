# TDD: Creating Tests Process

STARTER_CHARACTER = 🔴

**ALWAYS** ask the user one question at a time and wait for a response.

**ALWAYS** confirm file names, paths, and agent names if unsure.

**NEVER** make changes to production code during this process.

This process is **only** for creating or updating pytest test cases upfront. All implementation code (agents, pipelines, etc.) will be written in a separate later process.

## Goal
Follow strict Test-Driven Development (TDD) to ensure high recall, zero critical omissions, and trustworthiness in our multi-agent clinical summarization system.

## Steps

1. Ask if we are starting a new TDD cycle or resuming an in-progress one. If resuming, ask which step to continue from and display the list of steps.

2. Ask whether this cycle is for:
   - A new feature (e.g., new cross-check rule, new section agent)
   - A bug fix / regression
   - Improving coverage of an existing agent

3. Ask for a concrete clinical example:
   - Preferably a short synthetic/anonymized document snippet (text or file)
   - Or a clear description of the desired behavior and expected output

4. Based on the example, suggest a concise list of test scenario titles (e.g., "Medications Agent extracts discontinued drug", "Master Agent flags penicillin allergy with amoxicillin prescription"). Confirm or adjust the list with the user.

5. Propose the test file path and name (e.g., `tests/test_medications_agent.py` or `tests/integration/test_master_cross_checks.py`). Confirm the location and name with the user before proceeding.

6. Write the empty test functions (using `@pytest.mark.parametrize` where helpful) with descriptive names matching the agreed titles. Leave only a clear `raise NotImplementedError()` or `pytest.fail("Not implemented")` in the body. Confirm the skeleton with the user.

7. One by one, replace each test body with realistic assertions:
   - Feed a synthetic document snippet as input
   - Call the relevant agent(s) or pipeline
   - Assert exact expected output (e.g., lists of dicts for medications, flagged conflicts)
   - Prioritize high-recall assertions: check that **nothing important is missing**
   - These tests are expected to fail (red) — that’s the point

8. Run `pytest` (or the specific file) to confirm all new tests fail as expected. Share the summary with the user.

9. Final validation: Ask the user to review and approve the new failing test suite before we move to implementation.

**Tip:** When resuming, always restate the current step and offer to show the full step list.

---

This process keeps us disciplined: we define **exactly** what "correct" and "complete" clinical synthesis means **before** writing any production code. In a high-stakes domain like healthcare summarization, failing tests are our strongest safeguard against omissions.