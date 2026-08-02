# The Lenny Growth Assistant 🚀

A production-grade, AI-powered conversational web application that retrieves, chunks, and indexes Lenny Rachitsky's podcast transcripts (RAG) to provide grounded answers, write growth newsletter essays, and generate interactive visual artifacts.

---

## 🏗️ Folder Structure
- `backend/`: FastAPI application code, agent reasoning engines, database model scripts, and tests.
- `frontend/`: Vite + React + TypeScript + TailwindCSS v3 app shell and split-screen Artifact Viewer.
- `docs/`: In-depth specification sheets including architecture diagrams, API specs, database schemes, setup checklists, and PRD documents.
- `agent_logs/`: Step-by-step developer reasoning logs recorded during each milestone of development.

---

## 🛠️ Technology Stack
- **Backend**: FastAPI (Python 3.10+)
- **Database**: PostgreSQL (Supabase or local docker)
- **Vector DB**: ChromaDB (HTTP server or local SQLite failover client)
- **Frontend**: React 18, TypeScript, TailwindCSS v3, Lucide icons, React Markdown
- **LLM Engine**: Multi-provider support (OpenAI API, Anthropic Claude API, and local Ollama)

---

## ⚙️ Prerequisites
1. **Python**: Python 3.10 or higher.
2. **Node.js**: Node.js 18 or higher (with npm).
3. **Docker**: Docker and Docker Compose (recommended for running PostgreSQL and ChromaDB locally).
4. **Ollama**: (Optional) For running local models.

---

## 🚀 Quick Start Instructions

### 1. Database & Vector DB Setup (Docker Compose)
Run the following command at the root directory to spin up PostgreSQL and ChromaDB containers:
```bash
docker-compose up -d
```
*Note: If Docker is unavailable, the application will automatically fall back to local SQLite engines for vector searches and mock transactional DB sessions, keeping the app resilient.*

### 2. Environment Configurations
Copy the template environment variables file to `.env` and fill in your keys:
```bash
cp .env.template .env
```
Ensure you provide at least one key (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) or have local Ollama running.

### 3. Backend Setup
Navigate to the backend directory, install requirements, and run the FastAPI server:
```bash
# Install dependencies
pip install -r backend/requirements.txt

# Run the RAG transcript ingestion pipeline (Downloads and chunks Lenny's podcast transcripts)
python backend/scripts/ingest.py

# Start the development server
python backend/app/main.py
```
The backend API documentation will be available at [http://localhost:8080/docs](http://localhost:8080/docs).

### 4. Frontend Setup
Navigate to the frontend directory, install npm packages, and start the Vite dev server:
```bash
# Navigate to frontend
cd frontend

# Install packages
npm install

# Start Vite dev server
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser to interact with the application.

---

## 🤖 Ollama Setup (Local LLMs)
To run the assistant completely offline:
1. Download and install [Ollama](https://ollama.com/).
2. Pull the embedding model and LLM model of choice:
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3
   ```
3. Ensure Ollama is running (`ollama serve`). The backend will automatically recognize it via `http://localhost:11434`.
4. Switch the model selector in the sidebar of the web application to `llama3 (Local)`.

---

## 🧪 Testing
Run the Python test suite to verify backend correctness:
```bash
# Run database repository unit tests
python -m unittest backend/tests/test_repository.py

# Run API integration tests
python -m unittest backend/tests/test_api.py

# Run RAG ingestion smoke test
python backend/tests/test_rag.py
```

---

## 📚 Deep Dive Documentation
Check out the detailed files inside `docs/` for architectural breakdowns:
1. **[docs/PRD.md](file:///d:/AI-eng(task)/docs/PRD.md)**: Product Requirement details.
2. **[docs/architecture.md](file:///d:/AI-eng(task)/docs/architecture.md)**: Multi-Agent routing layouts.
3. **[docs/API.md](file:///d:/AI-eng(task)/docs/API.md)**: API paths and SSE stream contracts.
4. **[docs/DATABASE.md](file:///d:/AI-eng(task)/docs/DATABASE.md)**: Schema layouts and indexing strategy.
5. **[docs/SETUP.md](file:///d:/AI-eng(task)/docs/SETUP.md)**: Setup guides for production staging.
6. **[docs/video_checklist.md](file:///d:/AI-eng(task)/docs/video_checklist.md)**: Markdown checklist for the final evaluation demo video.
