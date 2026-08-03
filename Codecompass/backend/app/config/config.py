import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

# Determine the directory of the root .env file relative to this config file
# config.py is in backend/app/config/config.py
# Root .env is 3 levels up: backend/app/config/../../../.env
env_file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env"))

class Settings(BaseSettings):
    ENV: str = "development"
    PROJECT_NAME: str = "CodeCompass AI"
    
    # Security & Tokens
    SECRET_KEY: str = "9a7c3e5361284cf6b6a2e2ad47a8fbc8d689b9d311ef622a6138a086db0c812d"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # Server Ports
    BACKEND_PORT: int = 8000
    FRONTEND_PORT: int = 5173

    # Database
    # Default SQLite URL if PostgreSQL is not active
    DATABASE_URL: str = "sqlite:///./codecompass.db"

    # AI Configurations
    DEFAULT_LLM_PROVIDER: str = "gemini"
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Embedding Configurations
    EMBEDDING_PROVIDER: str = "gemini"  # gemini, openai, ollama, mock
    EMBEDDING_MODEL: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # Vector store configuration
    FAISS_INDEX_PATH: str = "./storage/faiss_index"

    # Google OAuth
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"

    # Pydantic Settings Config to load from .env
    model_config = SettingsConfigDict(
        env_file=env_file_path,
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
