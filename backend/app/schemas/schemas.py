from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
import uuid

class SessionCreate(BaseModel):
    title: Optional[str] = "New Chat"

class SessionUpdate(BaseModel):
    title: str

class SessionResponse(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class MessageCreate(BaseModel):
    content: str

class MessageResponse(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

class ArtifactResponse(BaseModel):
    id: uuid.UUID
    identifier: str
    type: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

class SettingCreate(BaseModel):
    key: str
    value: str

class SettingResponse(BaseModel):
    key: str
    value: str

    class Config:
        from_attributes = True

class ModelSetting(BaseModel):
    model_name: str

class HealthResponse(BaseModel):
    status: str
    database: str
    vector_db: str
    ollama: str
