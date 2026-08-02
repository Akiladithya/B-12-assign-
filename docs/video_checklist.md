# Evaluation Demo Video Checklist - The Lenny Growth Assistant

Use this checklist to structure the final video walkthrough demonstrating the application's features to evaluators.

---

## 1. Introduction & Architecture Overview (1-2 mins)
- [ ] Show the Clean Architecture backend folder layout: [backend/app/](file:///d:/AI-eng(task)/backend/app) (API, Services, Repositories, Agents, Prompts, Models, Schemas).
- [ ] Show the Vite + React frontend folder layout: [frontend/src/](file:///d:/AI-eng(task)/frontend/src).
- [ ] Explain the fallback logic: SQLite persistence and zero-vector fallback in case PostgreSQL/Ollama is offline.

---

## 2. Session Management (2 mins)
- [ ] Create a "New Conversation" session using the sidebar button.
- [ ] Send a message (e.g. "Hi, I need help with growth strategy").
- [ ] Verify that the session name list in the sidebar is populated and that messages are displayed.
- [ ] Rename the chat title (if supported/implemented) or show updated timestamps.
- [ ] Delete a conversation and verify it disappears from the sidebar list.

---

## 3. Dynamic Model Switching (2 mins)
- [ ] Demonstrate chat using a Cloud LLM model (e.g. `GPT-4o` or `Claude 3.5`).
- [ ] Open the Sidebar model selector dropdown and switch to Google Gemini (e.g. `Gemini 1.5 Flash`). Send a query and verify response.
- [ ] Switch to a Local LLM model (e.g. `Llama 3` via Ollama).
- [ ] Show Ollama serving locally in the terminal and send a message using the local model.
- [ ] Verify that model switching works instantly without resetting or reloading the servers.

---

## 4. RAG Search & Transcripts (3 mins)
- [ ] Query a specific transcript topic (e.g. "What did Andrew Chen say about paid marketing acquisition?").
- [ ] Show that the assistant routes to `TRANSCRIPT_QA` and retrieves matched chunks from ChromaDB.
- [ ] Verify the response attributes the findings to specific guests/episodes.
- [ ] Test the hallucination block: Search for a completely unmentioned topic (e.g., "What did Lenny say about rocket launch orbits?").
- [ ] Verify the assistant responds with: `"I cannot find this information in Lenny's podcast transcripts."`

---

## 5. Ship30 Essay Writer Skill (2 mins)
- [ ] Query: `"Write a growth essay on retention loops"`.
- [ ] Verify the output routes to `SHIP30_ESSAY`.
- [ ] Verify the output is a long-form essay (approx. 1200–1300 words) using a powerful hook, bold headings, bullet points, and skimmable layout.

---

## 6. Interactive Artifacts & Claude-like split screen (3 mins)
- [ ] Query: `"Create a React component for a growth acquisition funnel calculator"`.
- [ ] Verify that the screen splits into a side-by-side layout (chat on left, artifact panel on right).
- [ ] Select the **Preview** tab to see the component preview or visual status block.
- [ ] Select the **Code** tab to view the source code.
- [ ] Click **Copy Code** and show the visual checkmark clipboard confirmation.
- [ ] Do a query for raw HTML: `"Create a beautiful pricing page HTML component"`.
- [ ] Verify the **Preview** tab renders the interactive pricing page inside a sandboxed iframe.
- [ ] Click the Close button on the artifact panel and verify the split screen collapses back to full chat.
