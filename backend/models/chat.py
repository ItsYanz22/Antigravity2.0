from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime

class MessageSchema(BaseModel):
    id: str
    chat_id: str
    role: str
    content: str
    citations: Optional[list[str]] = None
    created_at: datetime

class ChatCreateRequest(BaseModel):
    title: Optional[str] = "New Conversation"

class ChatMessageRequest(BaseModel):
    chat_id: str
    message: str
    image_base64: Optional[str] = None
    file_path: Optional[str] = None
    # Optional per-request provider overrides (safe for multi-user hosted demo)
    provider: Optional[str] = None
    google_ai_model: Optional[str] = None
    google_ai_api_key: Optional[str] = None
    ollama_base_url: Optional[str] = None
    ollama_model: Optional[str] = None
    offline_mode: Optional[bool] = None

class ToolStepEvent(BaseModel):
    step_type: str  # plan, reason, tool_call_start, tool_call_result, confirmation_required, final_response, error
    turn_id: Optional[str] = None
    tool_name: Optional[str] = None
    tool_args: Optional[dict[str, Any]] = None
    tool_result: Optional[dict[str, Any]] = None
    reasoning: Optional[str] = None
    destructive: bool = False
    confirmation_id: Optional[str] = None
    citations: Optional[list[str]] = None
    token_count: Optional[int] = 0

class ChatResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    messages: list[MessageSchema] = []
