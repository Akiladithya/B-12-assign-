# System Architecture - The Lenny Growth Assistant

This document describes the software architecture, agent models, and data flow of the Lenny Growth Assistant.

---

## 1. Overview
The Lenny Growth Assistant utilizes a Clean Architecture design to separate web-routing, orchestration services, data persistence repositories, and external APIs.

---

## 2. Multi-Agent Routing Flow
The application uses a routing orchestrator to decide which skill is needed:

```mermaid
graph TD
    UserQuery[User Query] --> RouterAgent[Routing Agent]
    RouterAgent -- Intent Classification --> Decision{Route Category}
    
    Decision -- TRANSCRIPT_QA --> QA[Transcript QA Skill]
    Decision -- SHIP30_ESSAY --> Essay[Ship30 Essay Skill]
    Decision -- ARTIFACT_GEN --> Artifact[Artifact Gen Skill]
    Decision -- GENERAL_CHAT --> Chat[General Chat Skill]
    
    QA --> VectorDB[(ChromaDB)]
    QA --> SSE[Stream Response Token]
    
    Essay --> QA
    Essay --> SSE
    
    Artifact --> SSE
    Chat --> SSE
    
    SSE --> DBWrite[(Postgres Message Log)]
```

### Specialized Agents:
1. **Routing Agent**: A zero-temperature LLM classification call that inspects user queries + recent history, returning exactly one route tag: `TRANSCRIPT_QA`, `SHIP30_ESSAY`, `ARTIFACT_GEN`, or `GENERAL_CHAT`.
2. **Transcript QA Skill**: Integrates a semantic search over podcast transcript segments. If matched, it uses the text segments to construct a highly grounded, hallucination-free response.
3. **Ship30 Essay Skill**: Generates a long-form newsletter post (~1200 words) using hooks, bullet structures, bold headers, and actionable steps.
4. **Artifact Gen Skill**: Returns code blocks wrapped in a custom `<lenny-artifact>` XML envelope.
5. **Memory Skill**: Summarizes conversation turns periodically to stay within model token constraints.

---

## 3. RAG Pipeline Flow
The ingestion pipeline is designed as follows:

```mermaid
flowchart LR
    Source[Github Transcript Repo] --> Download[Download ZIP]
    Download --> Parse[Parse .txt & .md files]
    Parse --> Clean[Clean extra spaces]
    Clean --> Chunk[Chunk: 1000 char, 200 overlap]
    Chunk --> Embed[Generate Embeddings: nomic-embed / OpenAI]
    Embed --> Store[Store in ChromaDB]
```

At query time, the user prompt is embedded using the same active model (OpenAI or Ollama) and matched against the vector collection. The top 4 matching segments are injected into the LLM context.
