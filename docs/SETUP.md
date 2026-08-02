# Setup & Deployment Guide - The Lenny Growth Assistant

This document guides you through setting up and deploying the Lenny Growth Assistant in local development and production-ready staging environments.

---

## 1. Local Development (Docker & Dev Servers)

### A. Environment Settings
Make sure your root `.env` file is configured at `d:\AI-eng(task)\.env`. Reference `d:\AI-eng(task)\.env.template` for available options.

### B. Booting Databases
Run PostgreSQL and ChromaDB containers:
```bash
docker-compose up -d
```
Check that ports `5432` (Postgres) and `8000` (ChromaDB) are open.

### C. Seeding Pod Transcripts (RAG)
To populate ChromaDB with Lenny's Podcast transcripts:
```bash
pip install -r backend/requirements.txt
python backend/scripts/ingest.py
```
This script downloads, cleans, chunks, embeds, and saves the transcripts.

### D. Launching backend and frontend
- **Backend (FastAPI)**:
  ```bash
  python backend/app/main.py
  ```
  API listens on `http://localhost:8080`.
- **Frontend (Vite + React)**:
  ```bash
  cd frontend
  npm install
  npm run dev
  ```
  App UI runs on `http://localhost:5173`.

---

## 2. Production / Cloud Deployments

### A. Database (Supabase / Postgres Staging)
1. Register a project on [Supabase](https://supabase.com/).
2. Navigate to **Project Settings** -> **Database** and copy your **Connection String (Transaction URL)**.
3. Replace the `DATABASE_URL` key in your `.env` settings:
   ```env
   DATABASE_URL=postgresql://postgres.yourprojectref:yourpassword@aws-0-us-east-1.pooler.supabase.com:6543/postgres?pgbouncer=true
   ```

### B. Vector Database (ChromaDB Cloud / Local Staging)
1. Deploy ChromaDB as a service on a cloud provider (e.g. Railway or AWS EC2).
2. Configure `CHROMADB_HOST` and `CHROMADB_PORT` in your backend environment settings:
   ```env
   CHROMADB_HOST=chromadb-prod-service.railway.app
   CHROMADB_PORT=443
   ```
3. Run the ingest script to initialize database indexes.

---

## 3. Troubleshooting
- **Database Unavailable**: If Postgres is offline, the app defaults to in-memory SQLite storage. A red status indicator will show at the bottom-left sidebar.
- **Ollama Offline Warning**: Make sure `ollama serve` is running in your command line and that you have pre-pulled models using `ollama pull llama3` and `ollama pull nomic-embed-text`.
- **API Key Missings**: If cloud LLM keys are blank, the backend will reject chat actions with descriptive text asking to configure environment variables.
