import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    app_name: str = "Gemma Nexus"
    app_version: str = "1.0.0"
    debug: bool = True
    
    # Gemma Client Configuration
    gemma_provider: str = Field(default="ollama", description="ollama or google_ai")
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma4"
    
    google_ai_api_key: str = Field(default="")
    google_ai_model: str = "gemini-3.5-flash-lite"
    
    temperature: float = 0.2
    max_tokens: int = 2048
    offline_mode: bool = False
    demo_mode: bool = Field(default=False)
    cors_origins: str = Field(default="*")
    
    # Database & Storage
    database_url: str = "sqlite+aiosqlite:///./gemma_nexus.db"
    workspace_roots: list[str] = [
        str(Path.home() / "Desktop"),
        str(Path.home() / "Downloads"),
        str(Path.home() / "Documents"),
        str(Path.cwd() / "sample_data"),
        str(Path.cwd()),
    ]
    
    # RAG / Vector Store
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    vector_store_path: str = "./faiss_index"
    chunk_size: int = 500
    chunk_overlap: int = 50
    
    # Security Sandbox
    allowed_paths: list[str] = [
        str(Path.home()),
        str(Path.cwd()),
        "C:\\Users",
        "D:\\",
        "E:\\",
        "F:\\"
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
