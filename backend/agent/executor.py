import uuid
import traceback
from typing import Any, Dict
from backend.agent.tool_registry import registry
from backend.models.tool import ToolResult

from backend.config.settings import settings

pending_confirmations: Dict[str, Dict[str, Any]] = {}

class FunctionExecutor:
    async def execute_tool(
        self,
        tool_name: str,
        tool_args: dict[str, Any],
        pre_approved_id: str = None
    ) -> dict[str, Any]:
        """
        Executes a registered tool safely with destructive action approval enforcement.
        Never returns None or null.
        """
        tool = registry.get_tool(tool_name)
        if not tool:
            return {
                "status": "error",
                "result": ToolResult(
                    success=False,
                    data={"files": [], "count": 0},
                    error=f"Tool '{tool_name}' is not registered in ToolRegistry."
                )
            }

        # Hosted Demo Mode Sandboxing
        if settings.demo_mode and tool.destructive:
            return {
                "status": "rejected",
                "result": ToolResult(
                    success=False,
                    data={"files": [], "count": 0},
                    error="System-level and destructive operations are disabled in hosted demo mode. Clone and run Gemma Nexus locally for full desktop access."
                )
            }

        if tool.destructive:
            if pre_approved_id and pre_approved_id in pending_confirmations:
                conf = pending_confirmations.pop(pre_approved_id)
                if not conf.get("approved", False):
                    return {
                        "status": "rejected",
                        "result": ToolResult(
                            success=False,
                            data={"files": [], "count": 0},
                            error=f"User rejected execution of destructive action: {tool_name}"
                        )
                    }
            else:
                conf_id = str(uuid.uuid4())
                pending_confirmations[conf_id] = {
                    "tool_name": tool_name,
                    "tool_args": tool_args,
                    "approved": False
                }
                return {
                    "status": "confirmation_required",
                    "confirmation_id": conf_id,
                    "tool_name": tool_name,
                    "tool_args": tool_args,
                    "message": f"Destructive action '{tool_name}' requires explicit user confirmation."
                }

        try:
            res: ToolResult = await tool.execute(**tool_args)
            if res is None or not isinstance(res, ToolResult):
                print(f"[Tool Execution Warning] Tool '{tool_name}' returned invalid/null result: {res}")
                res = ToolResult(
                    success=False,
                    data={"files": [], "count": 0},
                    error=f"Tool '{tool_name}' returned a null or invalid result object."
                )
            if res.data is None:
                res.data = {"files": [], "count": 0}
            return {"status": "success", "result": res}
        except Exception as e:
            stack = traceback.format_exc()
            print(f"[Tool Execution Exception] Failure in tool '{tool_name}':\n{stack}")
            return {
                "status": "error",
                "result": ToolResult(
                    success=False,
                    data={"files": [], "count": 0},
                    error=f"Execution error in '{tool_name}': {str(e)}"
                )
            }

executor = FunctionExecutor()
