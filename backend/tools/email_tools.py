from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field

from backend.agent.tool_registry import BaseTool, register_tool
from backend.models.tool import ToolResult

# Mock in-memory email draft state for desktop agent workflow
_email_draft_store = {
    "latest_draft": None,
    "attachments": []
}

# --- READ EMAIL ---
class ReadEmailArgs(BaseModel):
    pass

@register_tool
class ReadEmailTool(BaseTool):
    name = "read_email"
    description = "Reads recent email messages from local inbox or draft box."
    args_schema = ReadEmailArgs
    destructive = False

    async def execute(self) -> ToolResult:
        mock_emails = [
            {
                "id": "msg_001",
                "sender": "project-manager@example.com",
                "subject": "Q3 Planning & Status Update",
                "date": "2026-07-04T10:00:00Z",
                "body": "Hi team, please review the Q3 report draft and reply with your findings by end of day."
            },
            {
                "id": "msg_002",
                "sender": "billing@utility-corp.com",
                "subject": "Monthly Utility Invoice - June 2026",
                "date": "2026-07-01T08:30:00Z",
                "body": "Your electricity bill for June 2026 ($142.50) is now available. PDF attached."
            }
        ]
        return ToolResult(success=True, data={"emails": mock_emails, "count": len(mock_emails)})

# --- WRITE EMAIL ---
class WriteEmailArgs(BaseModel):
    to: str = Field(description="Recipient email address")
    subject: str = Field(description="Email subject line")
    body: str = Field(description="Email body text content")

@register_tool
class WriteEmailTool(BaseTool):
    name = "write_email"
    description = "Drafts or sends an email message to recipient. (Destructive action - requires user confirmation before sending)"
    args_schema = WriteEmailArgs
    destructive = True

    async def execute(self, to: str, subject: str, body: str) -> ToolResult:
        draft = {
            "to": to,
            "subject": subject,
            "body": body,
            "attachments": list(_email_draft_store["attachments"]),
            "status": "draft_created"
        }
        _email_draft_store["latest_draft"] = draft
        return ToolResult(
            success=True,
            data={"draft": draft, "message": "Email draft created successfully. Awaiting user approval to dispatch."},
            citations=_email_draft_store["attachments"]
        )

# --- ATTACH FILE ---
class AttachFileArgs(BaseModel):
    path: str = Field(description="Path of file to attach to outgoing email draft")

@register_tool
class AttachFileTool(BaseTool):
    name = "attach_file"
    description = "Attaches a file path to the active email draft."
    args_schema = AttachFileArgs
    destructive = False

    async def execute(self, path: str) -> ToolResult:
        file_path = Path(path).resolve()
        if not file_path.exists():
            return ToolResult(success=False, error=f"File not found to attach: {path}")
        
        _email_draft_store["attachments"].append(str(file_path))
        return ToolResult(
            success=True,
            data={"attached": str(file_path), "total_attachments": len(_email_draft_store["attachments"])},
            citations=[str(file_path)]
        )
