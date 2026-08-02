import os
import sys
import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend directory is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.app.main import app
from backend.app.db.database import Base, get_db

# Create a test database (file-based SQLite) for API tests
DB_FILE = "test_api.db"
test_engine = create_engine(f"sqlite:///{DB_FILE}", connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

# Override get_db dependency
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

class TestAPIEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=test_engine)
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        Base.metadata.drop_all(bind=test_engine)
        # Close the engine pool before deleting the file to avoid lock issues on Windows
        test_engine.dispose()
        if os.path.exists(DB_FILE):
            try:
                os.remove(DB_FILE)
            except Exception as e:
                print(f"Error removing test db file: {e}")


    def test_root_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Welcome", response.json()["message"])

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("status", data)
        self.assertIn("database", data)
        self.assertIn("vector_db", data)

    def test_session_lifecycle(self):
        # Create session
        response = self.client.post("/api/sessions", json={"title": "Test Chat"})
        self.assertEqual(response.status_code, 201)
        session_data = response.json()
        session_id = session_data["id"]
        self.assertEqual(session_data["title"], "Test Chat")

        # List sessions
        response = self.client.get("/api/sessions")
        self.assertEqual(response.status_code, 200)
        sessions = response.json()
        self.assertGreaterEqual(len(sessions), 1)
        self.assertTrue(any(s["id"] == session_id for s in sessions))

        # Rename session
        response = self.client.patch(f"/api/sessions/{session_id}", json={"title": "Renamed Chat"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "Renamed Chat")

        # Delete session
        response = self.client.delete(f"/api/sessions/{session_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["message"], "Session successfully deleted")

        # Get deleted session messages (should fail 404)
        response = self.client.get(f"/api/sessions/{session_id}/messages")
        self.assertEqual(response.status_code, 404)

    def test_settings_lifecycle(self):
        # Get settings
        response = self.client.get("/api/settings")
        self.assertEqual(response.status_code, 200)
        settings = response.json()
        self.assertTrue(any(s["key"] == "model" for s in settings))

        # Update setting
        response = self.client.post("/api/settings", json={"key": "model", "value": "mistral"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["value"], "mistral")
        
        # Verify get settings shows the updated model
        response = self.client.get("/api/settings")
        settings_updated = response.json()
        model_setting = next(s for s in settings_updated if s["key"] == "model")
        self.assertEqual(model_setting["value"], "mistral")

if __name__ == "__main__":
    unittest.main()
