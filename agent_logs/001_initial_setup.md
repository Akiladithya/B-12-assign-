# Agent Log - 001: Initial Setup
**Timestamp**: 2026-08-02T08:12:00+05:30
**Stage**: Milestone 1: Environment & Setup

## Tasks Initiated
- Designing the project directory layout.
- Establishing Docker Compose configurations for PostgreSQL and ChromaDB.
- Setting up the root `.env` template.

## Directory Structure Design
- `d:\AI-eng(task)\backend`: FastAPI code, requirements, agents, and RAG ingestion scripts.
- `d:\AI-eng(task)\frontend`: React/TypeScript SPA with Vite and TailwindCSS.
- `d:\AI-eng(task)\docs`: System documentation (README, PRD, architecture, etc.).
- `d:\AI-eng(task)\agent_logs`: Reasoning logs tracking each milestone.

## Decisions Made
- Use ChromaDB running in client/server mode via Docker (port 8000) or running locally in-process. Having a container is cleaner and matches production-grade setups.
- Use PostgreSQL (port 5432) in Docker with default credentials.
- Use Python 3.10+ for the backend.
- Use Node.js for the frontend.
