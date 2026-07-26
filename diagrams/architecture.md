# System Architecture

Data flow from a player's guess through validation, game logic, the AI hint
coach (with RAG retrieval, planning agent, and persona styling), guardrails,
and back to the UI — plus the offline evaluation path. This diagram matches
the actual modules in the repository (`app.py`, `logic_utils.py`,
`hint_coach.py`, `retriever.py`, `agent.py`, `personas.py`).

```mermaid
flowchart TD
    U[Player guess + difficulty] --> UI[Streamlit UI - app.py]

    subgraph GAME[Game logic - logic_utils.py]
        PG[parse_guess - input validation] --> CG[check_guess]
        CG --> US[update_score]
    end
    UI --> PG
    US --> HIST[(coach_history - guess, outcome)]

    subgraph COACH[AI Hint Coach - hint_coach.py]
        NAR[Narrow range - binary search] --> CONF[Confidence score 0-1]
        GUARD{{Guardrails - contradiction reset / malformed skip / no-secret}}
        NAR --> GUARD
    end
    HIST --> NAR

    subgraph RAG[RAG - retriever.py]
        KB[(knowledge corpus - strategies, difficulty_notes, common_mistakes)] --> TFIDF[TF-IDF retrieve]
    end
    CONF -->|situation query| TFIDF
    TFIDF -->|cited passage| STYLE

    subgraph SPEC[Specialization - personas.py]
        STYLE[apply_persona - tone styling]
    end

    AGENT[Planning agent - agent.py<br/>5-step decision chain] -. orchestrates .-> COACH
    AGENT -. orchestrates .-> RAG
    AGENT -. orchestrates .-> SPEC

    GUARD --> STYLE
    STYLE --> OUT[Tip + suggestion + confidence + source shown in UI]
    OUT --> UI

    subgraph EVAL[Evaluation - offline]
        T[pytest tests/ - 77 tests] --> R[eval_hint_coach.py - pass/fail + confidence]
        HE[human_eval.md - manual review]
    end
    COACH -. tested by .-> EVAL
    RAG -. tested by .-> EVAL
    SPEC -. tested by .-> EVAL
    AGENT -. tested by .-> EVAL
```
