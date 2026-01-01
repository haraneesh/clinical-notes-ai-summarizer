# Section-Based Clinical Extraction Approach

## The Problem: URI Length Limits (HTTP 414)
The internal AthenaGPT API currently uses `GET` requests for completions. In a `GET` request, the entire prompt (including the clinical document) is appended to the URL.
- **Limit**: Most web servers limit URLs to ~8KB-16KB.
- **Our Data**: A typical Discharge Summary XML is **70KB+**.
- **Result**: Large clinical documents often cause `HTTP 414 Request-URI Too Large` errors when sent to the internal LLM API via GET requests. To mitigate this, we use a section-based extraction approach to shrink the payload.

## The Solution: Section-Based Orchestration
Instead of sending the entire 70KB XML to every agent, we implement a "Surgical Extraction" layer in the orchestrator (`main.py`).

### Architectural Workflow
```mermaid
graph TD
    DOC[70KB Discharge_Summary.xml] --> PRE[XML Pre-Parser]
    
    subgraph "Specialist Extraction (Parallel)"
        subgraph "Problems Agent"
            P_PRI["Primary Sections (e.g. Problem List)"]
            P_SAT["Satellite Context (e.g. HPI)"]
        end
        subgraph "Meds Agent"
            M_PRI["Primary (Discharge Meds)"]
            M_SAT["Satellite (Hospital Course)"]
        end
    end
    
    P_PRI & P_SAT --> P_LLM[Problems LLM Call]
    M_PRI & M_SAT --> M_LLM[Meds LLM Call]
    
    P_LLM --> RES[results/*.txt]
    M_LLM --> RES
    
    RES --> MASTER[Master Agent Synthesis]
    MASTER --> FINAL[final_summary.json]
```

### Mapping Logic (Tiered)
The system identifies key C-CDA XML headers and extracts them into two tiers: `PRIMARY_DATA` and `SATELLITE_CONTEXT`.

| Specialist Agent | Primary Sections (Source of Truth) | Satellite Sections (Contextual Clues) |
| :--- | :--- | :--- |
| **Problems** | `Problem List`, `Admission Diagnosis`, `Discharge Diagnosis` | `History of Present Illness`, `Assessment and Plan` |
| **Allergies** | `Allergies, Adverse Reactions, Alerts` | `History of Present Illness`, `Review of Systems` |
| **Immunizations** | `Immunizations` | `History of Present Illness`, `Physical Exam` |
| **Pharmacist** | `Discharge Medications` | `Hospital Course`, `Plan of Treatment` |
| **Scribe** | `HPI`, `Hospital Course`, `Assessment and Plan` | `Reason for Visit`, `Physical Exam` |

## Key Benefits
1. **Reliability**: Guarantees we never hit the 414 URI limit by reducing the payload by ~90%.
2. **Context Precision**: Prevent "hallucinations" or confusion caused by irrelevant data (e.g., the Meds agent doesn't see family history).
3. **Efficiency**: Direct LLM calls bypass CrewAI's internal parsing loops, making the execution much faster.
4. **Persistence**: Every individual extraction is saved to disk for auditing before the final synthesis.
