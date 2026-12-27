from pydantic import BaseModel
from typing import Optional

class AppSettingsSchema(BaseModel):
    gemma_provider: str = "ollama"  # ollama or google_ai
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma4"
    google_ai_api_key: str = ""
    google_ai_model: str = "gemma-4"
    temperature: float = 0.2
    max_tokens: int = 2048
    offline_mode: bool = False
    demo_mode: bool = False
    ocr_language: str = "eng"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    workspace_roots: list[str] = []
