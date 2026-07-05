from fastapi import APIRouter
from backend.agent.tool_registry import registry

# Import all tools to guarantee registry decorator population at startup
import backend.tools.file_tools
import backend.tools.vision_tools
import backend.tools.productivity_tools
import backend.tools.system_tools
import backend.tools.email_tools

router = APIRouter(prefix="/api/tools", tags=["Tools"])

@router.get("")
async def list_registered_tools():
    return {
        "tools": registry.get_tools_metadata(),
        "gemma_schema": registry.get_gemma_tools_schema()
    }
