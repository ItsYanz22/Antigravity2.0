from pydantic import BaseModel, Field
from typing import Any, Optional

class ToolMetadata(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]
    returns: dict[str, Any]
    destructive: bool

class ToolResult(BaseModel):
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    citations: list[str] = Field(default_factory=list)

class ConfirmationRequest(BaseModel):
    confirmation_id: str
    approved: bool
