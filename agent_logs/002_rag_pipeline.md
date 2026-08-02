# Agent Log - 002: RAG Pipeline Data Ingestion
**Timestamp**: 2026-08-02T08:13:00+05:30
**Stage**: Milestone 2: RAG Pipeline Data Ingestion

## Tasks Initiated
- Implement a script to download podcast transcripts from `https://github.com/ChatPRD/lennys-podcast-transcripts`.
- Implement clean, chunk, embed, and store logic.
- Support both Cloud (OpenAI/Anthropic) and Local (Ollama) embedding models.
- Build query interfaces for vector searches.

## Design Decisions
- Transcripts are stored in markdown/txt files in the repository `ChatPRD/lennys-podcast-transcripts`. Since we don't have git cloned, we can download the repository as a ZIP archive or query GitHub API to get the list of files and download each via HTTP.
- To keep downloads fast, simple, and self-contained, we can fetch the ZIP of the master/main branch from GitHub: `https://github.com/ChatPRD/lennys-podcast-transcripts/archive/refs/heads/main.zip` or `https://github.com/ChatPRD/lennys-podcast-transcripts/archive/refs/heads/master.zip`.
- Let's check which branch is standard. The link is `https://github.com/ChatPRD/lennys-podcast-transcripts`. Typically it's `main`.
- Chunking strategy: We will use a recursive text splitter style with standard block sizes (e.g. 1000 characters with 200 characters overlap) to preserve semantic coherence.
- Vector database: ChromaDB. We'll use the `chromadb` client.
- Embeddings:
  - If using OpenAI: `text-embedding-3-small` or `text-embedding-ada-002`.
  - If using Ollama: Use the active local model embeddings (e.g. `nomic-embed-text` or `all-minilm` or whatever is pulled, or default to standard Ollama embedding endpoints).
  - If using Anthropic/Claude: Anthropic does not have a native embedding API (they recommend OpenAI or Voyage), so we will fallback to OpenAI or Ollama, or use a simple TF-IDF/BM25 + Ollama combination if only Anthropic keys are provided. We should implement a configuration-driven embedding manager.
