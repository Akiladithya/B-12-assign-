import os
import sys
# Add parent directory of backend to Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.api.endpoints import router as api_router
from backend.app.db.database import Base, engine

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("main")

# Create Database tables on startup
try:
    logger.info("Initializing database schemas...")
    from backend.app.db.database import shard_engines
    Base.metadata.create_all(bind=engine)
    for shard_eng in shard_engines:
        Base.metadata.create_all(bind=shard_eng)
    logger.info("Database schemas initialized successfully.")
except Exception as e:
    logger.error(f"Error creating database schemas on startup: {e}. Ensure PostgreSQL is running.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend services for Lenny Growth Assistant RAG and Agentic Chat app.",
    version="1.0.0"
)

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

@app.exception_handler(OperationalError)
def db_operational_exception_handler(request: Request, exc: OperationalError):
    logger.error(f"Database operational error encountered: {exc}")
    return JSONResponse(
        status_code=503,
        content={
            "error": "Database Unavailable",
            "message": "The system is currently unable to reach the database. Active sessions and message history cannot be modified."
        }
    )

@app.exception_handler(Exception)
def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled system exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": f"An unexpected error occurred: {str(exc)}"
        }
    )


# CORS configuration
# Allows requests from Vite (default: localhost:5173 or localhost:3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Attach API endpoints
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/")
def read_root():
    return {
        "message": "Welcome to The Lenny Growth Assistant API",
        "docs": "/docs",
        "health": f"{settings.API_V1_STR}/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8080, reload=True)
