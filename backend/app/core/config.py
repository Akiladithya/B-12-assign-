import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables from the root .env file if it exists, or from parent directories
dotenv_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.env"))
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)
else:
    load_dotenv()

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/lenny_growth"
    CHROMADB_HOST: str = "localhost"
    CHROMADB_PORT: int = 8000
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    OLLAMA_URL: str = "http://localhost:11434"
    LOCAL_OPENAI_URL: str = "http://localhost:1234/v1"
    MODEL_NAME: str = "gpt-4o"
    
    # App Settings
    PROJECT_NAME: str = "The Lenny Growth Assistant"
    API_V1_STR: str = "/api"

    class Config:
        case_sensitive = True

settings = Settings()
