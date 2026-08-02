import uuid
from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import User, Session as ChatSession, Message, Artifact, Setting

class ChatRepository:
    def __init__(self, db: Session):
        # We keep self.db for global/central operations like User and Settings
        self.db = db

    def get_shard_db(self, key_id: uuid.UUID) -> Session:
        """
        Determines the database shard session based on the integer representation of the UUID.
        """
        from backend.app.db.database import shards
        shard_idx = key_id.int % len(shards)
        return shards[shard_idx]()

    def get_or_create_default_user(self) -> User:
        """
        Retrieves or creates a default user in the central database.
        """
        default_email = "default@lennygrowth.com"
        user = self.db.query(User).filter(User.email == default_email).first()
        if not user:
            user = User(email=default_email)
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
        return user

    # --- Session Operations (Sharded) ---
    
    def create_session(self, user_id: uuid.UUID, title: str = "New Chat") -> ChatSession:
        session_id = uuid.uuid4()
        db = self.get_shard_db(session_id)
        try:
            session = ChatSession(id=session_id, user_id=user_id, title=title)
            db.add(session)
            db.commit()
            db.refresh(session)
            db.expunge(session)
            return session
        finally:
            db.close()

    def get_session(self, session_id: uuid.UUID) -> Optional[ChatSession]:
        db = self.get_shard_db(session_id)
        try:
            session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
            if session:
                db.expunge(session)
            return session
        finally:
            db.close()

    def get_user_sessions(self, user_id: uuid.UUID) -> List[ChatSession]:
        """
        Queries all shards for sessions belonging to this user and merges them.
        """
        from backend.app.db.database import shards
        sessions = []
        for shard_maker in shards:
            db = shard_maker()
            try:
                shard_sessions = db.query(ChatSession).filter(ChatSession.user_id == user_id).all()
                for s in shard_sessions:
                    db.expunge(s)
                sessions.extend(shard_sessions)
            finally:
                db.close()
        # Sort merged sessions by updated_at descending
        sessions.sort(key=lambda x: x.updated_at, reverse=True)
        return sessions

    def delete_session(self, session_id: uuid.UUID) -> bool:
        db = self.get_shard_db(session_id)
        try:
            session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
            if session:
                db.delete(session)
                db.commit()
                return True
            return False
        finally:
            db.close()

    def rename_session(self, session_id: uuid.UUID, title: str) -> Optional[ChatSession]:
        db = self.get_shard_db(session_id)
        try:
            session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
            if session:
                session.title = title
                db.commit()
                db.refresh(session)
                db.expunge(session)
                return session
            return None
        finally:
            db.close()

    # --- Message Operations (Sharded) ---
    
    def create_message(self, session_id: uuid.UUID, role: str, content: str) -> Message:
        db = self.get_shard_db(session_id)
        try:
            message = Message(session_id=session_id, role=role, content=content)
            db.add(message)
            
            # Touch updated_at for session
            session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
            if session:
                session.updated_at = message.created_at
                
            db.commit()
            db.refresh(message)
            db.expunge(message)
            return message
        finally:
            db.close()

    def get_session_messages(self, session_id: uuid.UUID) -> List[Message]:
        db = self.get_shard_db(session_id)
        try:
            messages = db.query(Message).filter(Message.session_id == session_id).order_by(Message.created_at.asc()).all()
            for m in messages:
                db.expunge(m)
            return messages
        finally:
            db.close()

    # --- Artifact Operations (Sharded) ---
    
    def create_or_update_artifact(self, session_id: uuid.UUID, identifier: str, artifact_type: str, content: str) -> Artifact:
        db = self.get_shard_db(session_id)
        try:
            artifact = db.query(Artifact).filter(
                Artifact.session_id == session_id,
                Artifact.identifier == identifier
            ).first()
            
            if artifact:
                artifact.content = content
                artifact.type = artifact_type
            else:
                artifact = Artifact(session_id=session_id, identifier=identifier, type=artifact_type, content=content)
                db.add(artifact)
                
            db.commit()
            db.refresh(artifact)
            db.expunge(artifact)
            return artifact
        finally:
            db.close()

    def get_session_artifacts(self, session_id: uuid.UUID) -> List[Artifact]:
        db = self.get_shard_db(session_id)
        try:
            artifacts = db.query(Artifact).filter(Artifact.session_id == session_id).all()
            for a in artifacts:
                db.expunge(a)
            return artifacts
        finally:
            db.close()

    def get_artifact(self, session_id: uuid.UUID, identifier: str) -> Optional[Artifact]:
        db = self.get_shard_db(session_id)
        try:
            artifact = db.query(Artifact).filter(
                Artifact.session_id == session_id,
                Artifact.identifier == identifier
            ).first()
            if artifact:
                db.expunge(artifact)
            return artifact
        finally:
            db.close()

    # --- Setting Operations (Central) ---
    
    def get_setting(self, user_id: uuid.UUID, key: str) -> Optional[str]:
        setting = self.db.query(Setting).filter(
            Setting.user_id == user_id,
            Setting.key == key
        ).first()
        return setting.value if setting else None

    def set_setting(self, user_id: uuid.UUID, key: str, value: str) -> Setting:
        setting = self.db.query(Setting).filter(
            Setting.user_id == user_id,
            Setting.key == key
        ).first()
        
        if setting:
            setting.value = value
        else:
            setting = Setting(user_id=user_id, key=key, value=value)
            self.db.add(setting)
            
        self.db.commit()
        self.db.refresh(setting)
        return setting
