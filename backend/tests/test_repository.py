import os
import sys
import unittest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend directory is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.app.db.database import Base
from backend.app.repositories.repository import ChatRepository
from backend.app.models.models import User, Session as ChatSession

class TestChatRepository(unittest.TestCase):
    def setUp(self):
        # Setup an in-memory SQLite database for unit testing
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        SessionLocal = sessionmaker(bind=self.engine)
        self.db = SessionLocal()
        self.repo = ChatRepository(self.db)

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(self.engine)

    def test_get_or_create_default_user(self):
        # Verify first call creates user
        user = self.repo.get_or_create_default_user()
        self.assertIsNotNone(user.id)
        self.assertEqual(user.email, "default@lennygrowth.com")

        # Verify subsequent call returns the same user
        user_count = self.db.query(User).count()
        self.assertEqual(user_count, 1)
        user_again = self.repo.get_or_create_default_user()
        self.assertEqual(user.id, user_again.id)

    def test_session_crud(self):
        user = self.repo.get_or_create_default_user()
        
        # Create session
        session = self.repo.create_session(user.id, "Growth Session")
        self.assertIsNotNone(session.id)
        self.assertEqual(session.title, "Growth Session")
        
        # Get session
        fetched = self.repo.get_session(session.id)
        self.assertEqual(fetched.id, session.id)
        
        # List sessions
        sessions = self.repo.get_user_sessions(user.id)
        self.assertEqual(len(sessions), 1)
        
        # Rename session
        renamed = self.repo.rename_session(session.id, "Renamed Session")
        self.assertEqual(renamed.title, "Renamed Session")
        
        # Delete session
        success = self.repo.delete_session(session.id)
        self.assertTrue(success)
        self.assertNil = self.repo.get_session(session.id)
        self.assertIsNone(self.repo.get_session(session.id))

    def test_message_creation(self):
        user = self.repo.get_or_create_default_user()
        session = self.repo.create_session(user.id)
        
        # Create messages
        msg1 = self.repo.create_message(session.id, "user", "Hello assistant!")
        msg2 = self.repo.create_message(session.id, "assistant", "Hello user!")
        
        messages = self.repo.get_session_messages(session.id)
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0].role, "user")
        self.assertEqual(messages[1].role, "assistant")

    def test_artifact_operations(self):
        user = self.repo.get_or_create_default_user()
        session = self.repo.create_session(user.id)
        
        # Create artifact
        art = self.repo.create_or_update_artifact(
            session_id=session.id,
            identifier="test-artifact",
            artifact_type="html",
            content="<h1>Test</h1>"
        )
        self.assertIsNotNone(art.id)
        
        # Update artifact
        updated_art = self.repo.create_or_update_artifact(
            session_id=session.id,
            identifier="test-artifact",
            artifact_type="html",
            content="<h1>Updated Test</h1>"
        )
        self.assertEqual(art.id, updated_art.id)
        self.assertEqual(updated_art.content, "<h1>Updated Test</h1>")
        
        # Retrieve artifact
        fetched = self.repo.get_artifact(session.id, "test-artifact")
        self.assertEqual(fetched.content, "<h1>Updated Test</h1>")

    def test_settings_operations(self):
        user = self.repo.get_or_create_default_user()
        
        # Set setting
        self.repo.set_setting(user.id, "model", "llama3")
        val = self.repo.get_setting(user.id, "model")
        self.assertEqual(val, "llama3")
        
        # Update setting
        self.repo.set_setting(user.id, "model", "gpt-4o")
        val_updated = self.repo.get_setting(user.id, "model")
        self.assertEqual(val_updated, "gpt-4o")

if __name__ == "__main__":
    unittest.main()
