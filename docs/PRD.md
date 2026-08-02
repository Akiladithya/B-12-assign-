# Product Requirements Document (PRD) - The Lenny Growth Assistant

## 1. Executive Summary
The Lenny Growth Assistant is an AI-powered conversational web application that indexes and searches Lenny Rachitsky's podcast transcript library (RAG). It synthesizes product-led growth (PLG) insights, drafts newsletter essays in a skimmable "Ship30" style, and generates interactive code/UI widgets (HTML, CSS, React) inside a Claude-like split-screen viewer.

---

## 2. Target Audience
- **Product Managers (PMs)** seeking growth strategies and frameworks.
- **Growth Engineers & Marketers** looking for acquisition, onboarding, and retention tactics.
- **Start-up Founders** seeking validated playbooks from industry leaders.

---

## 3. Key Feature Specifications

### A. RAG Search Engine
- **Requirement**: Build a queryable index of Lenny's Podcast transcripts.
- **Hallucination Guardrails**: Strict instructions to say "I cannot find this information in Lenny's podcast transcripts" if the query is not answerable via retrieved chunks.
- **EP Metadata**: Output matches should attribute insights to the respective guest and episode title.

### B. Conversational Workspace (ChatGPT Style)
- **Requirement**: Provide persistent chat sessions.
- **Sidebar Navigation**: Create new chats, rename them, list historical sessions chronologically, and delete sessions.
- **Message Storage**: Persist history (user and assistant messages) in a structured PostgreSQL database.

### C. Agentic Routing & Skills
- **Routing Agent**: Evaluates user query intent and routes to:
  - `Transcript QA`: For RAG queries.
  - `Ship30 Essay`: For newsletters.
  - `Artifact Generator`: For custom code snippets.
  - `General Chat`: For normal dialogue.
- **Ship30 Essay Writer**: Generates highly formatted, skimmable growth essays (1200–1300 words) using hooks, bold headers, and bulleted takeaways.
- **Artifact Generator**: Encapsulates code blocks inside a parser-friendly tag (`<lenny-artifact>`).

### D. Claude-like Split-Screen UI
- **Requirement**: Side-by-side layout (50% chat feed, 50% workspace preview).
- **Tabbed Interface**:
  - **Preview**: Render sandboxed HTML frames, Markdown files, or React status cards.
  - **Code**: Display syntax-highlighted code block with a one-click Copy button.
- **Dynamic Activation**: The artifact panel opens automatically when the streaming API output contains a `<lenny-artifact>` tag.

---

## 4. Product Acceptance Criteria
1. Response streaming must deliver tokens in real-time.
2. If PostgreSQL or ChromaDB are offline, the application must fallback to local SQLite engines and show system warning bars instead of crashing.
3. The interface must be responsive (support desktop and mobile drawer views) and use a high-quality dark Slate theme with Outfit typography.
