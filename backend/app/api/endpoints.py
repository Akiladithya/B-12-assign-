import logging
import uuid
import requests
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.db.database import get_db
from backend.app.repositories.repository import ChatRepository
from backend.app.schemas.schemas import (
    SessionCreate, SessionUpdate, SessionResponse, 
    MessageResponse, SettingResponse, SettingCreate,
    HealthResponse, ModelSetting, ArtifactResponse
)
from backend.app.models.models import User
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

def get_chat_repo(db: Session = Depends(get_db)) -> ChatRepository:
    return ChatRepository(db)

def get_current_user(repo: ChatRepository = Depends(get_chat_repo)) -> User:
    """
    Dependency that ensures a default user exists and returns it.
    Makes the API multi-tenant ready while remaining zero-auth for developers.
    """
    try:
        return repo.get_or_create_default_user()
    except Exception as e:
        logger.error(f"Error fetching current default user: {e}")
        # Return a mock user object with a fixed UUID if DB is totally offline
        class MockUser:
            id = uuid.UUID("00000000-0000-0000-0000-000000000000")
            email = "offline-fallback@lennygrowth.com"
        return MockUser()

@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    """
    Health check verifying PostgreSQL, ChromaDB, and Ollama connections.
    """
    # Check Database
    db_status = "healthy"
    from sqlalchemy import text
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = f"unhealthy ({type(e).__name__})"

    # Check Vector DB
    vector_db_status = "healthy"
    try:
        from backend.app.services.vector_service import vector_service
        vector_service.get_or_create_collection()
    except Exception as e:
        logger.error(f"Vector DB health check failed: {e}")
        vector_db_status = f"unhealthy ({type(e).__name__})"

    # Check local runners (Ollama and LM Studio/Llamafile)
    ollama_ok = False
    local_server_ok = False
    
    # Try Ollama
    try:
        response = requests.get(f"{settings.OLLAMA_URL}/api/tags", timeout=2)
        if response.status_code == 200:
            ollama_ok = True
    except Exception:
        pass
        
    # Try Local Server (LM Studio / Llamafile)
    try:
        response = requests.get(f"{settings.LOCAL_OPENAI_URL}/models", timeout=2)
        if response.status_code == 200:
            local_server_ok = True
    except Exception:
        pass

    if local_server_ok:
        combined_local_status = "healthy (Local Server)"
    elif ollama_ok:
        combined_local_status = "healthy (Ollama)"
    else:
        combined_local_status = "offline"

    overall_status = "healthy"
    if db_status != "healthy" or vector_db_status != "healthy":
        overall_status = "degraded"
        
    return HealthResponse(
        status=overall_status,
        database=db_status,
        vector_db=vector_db_status,
        ollama=combined_local_status
    )

# --- Session Endpoints ---

@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    session_in: SessionCreate,
    current_user: User = Depends(get_current_user),
    repo: ChatRepository = Depends(get_chat_repo)
):
    try:
        return repo.create_session(user_id=current_user.id, title=session_in.title)
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(status_code=500, detail="Database write failure.")

@router.get("/sessions", response_model=List[SessionResponse])
def list_sessions(
    current_user: User = Depends(get_current_user),
    repo: ChatRepository = Depends(get_chat_repo)
):
    try:
        return repo.get_user_sessions(user_id=current_user.id)
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        # Return empty list on db error rather than crashing, for UX resilience
        return []

@router.patch("/sessions/{session_id}", response_model=SessionResponse)
def rename_session(
    session_id: uuid.UUID,
    session_in: SessionUpdate,
    repo: ChatRepository = Depends(get_chat_repo)
):
    session = repo.rename_session(session_id, session_in.title)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session

@router.delete("/sessions/{session_id}")
def delete_session(session_id: uuid.UUID, repo: ChatRepository = Depends(get_chat_repo)):
    success = repo.delete_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"message": "Session successfully deleted"}

# --- Message & History Endpoints ---

@router.get("/sessions/{session_id}/messages", response_model=List[MessageResponse])
def get_session_history(session_id: uuid.UUID, repo: ChatRepository = Depends(get_chat_repo)):
    session = repo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return repo.get_session_messages(session_id)

@router.get("/sessions/{session_id}/artifacts", response_model=List[ArtifactResponse])
def get_session_artifacts(session_id: uuid.UUID, repo: ChatRepository = Depends(get_chat_repo)):
    session = repo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return repo.get_session_artifacts(session_id)

# --- Settings Endpoints ---

@router.get("/settings", response_model=List[SettingResponse])
def get_user_settings(
    current_user: User = Depends(get_current_user),
    repo: ChatRepository = Depends(get_chat_repo)
):
    try:
        # Fetch active model
        active_model = repo.get_setting(current_user.id, "model") or settings.MODEL_NAME
        return [SettingResponse(key="model", value=active_model)]
    except Exception as e:
        logger.error(f"Error getting settings: {e}")
        # Fallback response
        return [SettingResponse(key="model", value=settings.MODEL_NAME)]

@router.post("/settings", response_model=SettingResponse)
def update_user_setting(
    setting_in: SettingCreate,
    current_user: User = Depends(get_current_user),
    repo: ChatRepository = Depends(get_chat_repo)
):
    try:
        setting = repo.set_setting(user_id=current_user.id, key=setting_in.key, value=setting_in.value)
        return SettingResponse(key=setting.key, value=setting.value)
    except Exception as e:
        logger.error(f"Error setting configuration: {e}")
        raise HTTPException(status_code=500, detail="Database write failure.")

# --- Chat Streaming Endpoint ---
from fastapi.responses import StreamingResponse
from backend.app.agents.agent_service import agent_service
from backend.app.core.rate_limiter import rate_limit
from pydantic import BaseModel

class ChatRequest(BaseModel):
    session_id: uuid.UUID
    content: str

@router.post("/chat", dependencies=[Depends(rate_limit)])
def chat_stream(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    repo: ChatRepository = Depends(get_chat_repo),
    db: Session = Depends(get_db)
):
    """
    Streams the conversational response using Server-Sent Events (SSE).
    Dynamically routes query based on active model settings.
    """
    session = repo.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
        
    # Determine the model configured for the current user
    try:
        active_model = repo.get_setting(current_user.id, "model") or settings.MODEL_NAME
    except Exception as e:
        logger.warning(f"Failed to fetch active model from settings, using env default: {e}")
        active_model = settings.MODEL_NAME
        
    logger.info(f"Initiating agent flow for session {request.session_id} using model {active_model}")
    
    def generate_events():
        try:
            tokens_gen = agent_service.execute_chat_stream(
                session_id=request.session_id,
                query=request.content,
                model_name=active_model,
                db=db
            )
            for token in tokens_gen:
                # SSE format: data: <token>
                # Use double newlines to split messages in SSE protocol
                yield f"data: {token}\n\n"
        except Exception as e:
            logger.critical(f"SSE generator failed: {e}")
            yield f"data: [Critical Server Error: {e}]\n\n"
            
    return StreamingResponse(generate_events(), media_type="text/event-stream")

