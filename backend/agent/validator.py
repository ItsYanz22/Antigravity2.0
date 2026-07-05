from backend.models.tool import ToolResult
from typing import Optional

class ResultValidator:
    def validate(self, tool_result: Optional[ToolResult]) -> tuple[bool, str]:
        """
        Validates that tool returned non-null, valid schema data.
        Returns (is_valid: bool, feedback_message: str)
        """
        if tool_result is None or not isinstance(tool_result, ToolResult):
            return False, "Validation Error: Tool returned null or invalid result object."

        if not tool_result.success:
            return False, f"Tool execution failed with error: {tool_result.error or 'Unknown error'}"
        
        if tool_result.data is None:
            return False, "Validation Error: Tool returned empty/null data payload."
        
        if isinstance(tool_result.data, dict) and "text" in tool_result.data:
            if not str(tool_result.data["text"]).strip():
                return False, "Tool returned empty text content."

        return True, "Tool output validated successfully."

validator = ResultValidator()
