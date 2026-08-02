# Agent Log - 003: Agentic Architecture & Skills
**Timestamp**: 2026-08-02T08:14:00+05:30
**Stage**: Milestone 4: Agentic Architecture & Skills

## Tasks Initiated
- Designing specialized skills:
  - Skill 1: Transcript QA (strict RAG search, no-hallucination guardrails).
  - Skill 2: Ship30 Essay Writer (1200-1300 word highly structured essays).
  - Skill 3: Artifact Generator (outputs interactive HTML/CSS/JS/Markdown code blocks encapsulated in parsed XML/JSON elements).
  - Skill 4: Conversation Memory (context summarization).
  - Skill 5: Routing Agent (intelligently routes traffic to specific skills).
- Integrating streaming support (SSE) for the chat endpoints.

## Design Decisions
- **Unified Skill Prompt Architecture**: Prompts will be stored in a dedicated package `backend/app/agents/prompts.py` to prevent code pollution.
- **Routing Protocol**:
  - The routing agent will be a fast classification step. It will review the user's latest query and classify it into one of: `['TRANSCRIPT_QA', 'SHIP30_ESSAY', 'ARTIFACT_GEN', 'GENERAL_CHAT']`.
  - It will return this decision as a structured string, allowing the orchestrator to route to the correct sub-agent.
  - If a user asks a growth question that is answerable by transcripts but *also* wants an essay, the router can indicate both, or the orchestrator can pipeline them: first query the transcript, then feed the retrieved transcript chunks to the Ship30 Essay Writer. This is a powerful, synergistic agent workflow!
- **Artifact Wrapper format**: We will use custom tags like `<lenny-artifact identifier="growth-loop-model" type="html" title="Growth Loop Diagram">...</lenny-artifact>`. The backend will stream these tags, and the frontend will detect the tag and render the interactive window dynamically.
