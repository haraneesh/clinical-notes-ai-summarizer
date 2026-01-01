# Clinical Extraction Pipeline v2.0 Implementation Details

This document outlines the final implementation of the two-tiered "Primary vs Satellite" clinical extraction system.

## Architectural Overview

The system uses a surgical extraction layer to handle large clinical documents (C-CDA XML or plain text) by filtering for specific sections before sending data to the LLM. This prevents `HTTP 414` errors and reduces hallucinations by providing only relevant context.

### 1. Two-Tiered Extraction Logic
Each specialist agent now receives two distinct data blocks:
- **PRIMARY_DATA**: High-confidence sections (e.g., formal tables like "Problem List" or "Medications").
- **SATELLITE_CONTEXT**: Narrative sections (e.g., "History of Present Illness" or "Hospital Course") used to audit the primary data or find emerging facts.

### 2. Multi-Format Support
The extraction logic in `main.py` handles both:
- **XML Documents**: Uses regex to find `<title>` tags and their associated content.
- **Plain Text Documents**: Uses regex to identify headers (e.g., `Assessment:`, `### Plan`) and extract the following block.

## Component Changes

### [main.py](file:///Users/charaneesh/RN/clinical_summarizer/src/main.py)
- **Dynamic Configuration**: Loads section maps directly from the agent YAML files.
- **Parallel Extraction**: Runs two extractions (Primary and Satellite) per specialist in parallel.
- **Robust Parsing**: Added a multi-stage `_parse_output` method that handles markdown blocks, raw JSON strings, and common conversational LLM prefixes.

### [tasks.py](file:///Users/charaneesh/RN/clinical_summarizer/src/tasks.py)
- **Context Injection**: Updated formatter to replace `PRIMARY_DATA` and `SATELLITE_CONTEXT` placeholders in the agent task descriptions.

### [Agent Prompts](file:///Users/charaneesh/RN/clinical_summarizer/src/agent_prompts/)
- **Problems specialist**: Focuses on ICD-10/SNOMED coding and "emergent" problem detection.
- **Allergy specialist**: Distinguishes between allergies and intolerances; handles NKDA.
- **Immunization tracker**: Focuses on dates and administered status.
- **Pharmacist specialist**: Performs Med-Rec; captures SIG, Route, and PRN status.
- **Clinical Scribe**: Synthesizes the narrative; strictly grounded to avoid CHF/CKD hallucinations.
- **Chief Medical Resident (Master)**: Performs safety audits (Drug-Allergy, Condition-Drug, Status Contradictions).

## Safety Audit Logic
The Master Agent performs a final cross-check on:
- **Drug-Allergy**: e.g., Penicillin Allergy + Amoxicillin order.
- **Status Contradiction**: e.g., Scribe says 'Stop Metformin' but Pharmacist says 'Active'.
- **Condition-Drug**: e.g., NSAID prescribed for a Stage 3 CKD patient.

## Verification
The pipeline was verified using `samples/note1.txt` (Plain Text), resulting in zero hallucinations and a valid `final_summary.json`.
