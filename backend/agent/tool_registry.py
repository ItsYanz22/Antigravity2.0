import inspect
import json
from typing import Type, Callable, Any, Optional
from pydantic import BaseModel
from backend.models.tool import ToolResult, ToolMetadata

class BaseTool:
    name: str
    description: str
    args_schema: Optional[Type[BaseModel]] = None
    returns_schema: Optional[Type[BaseModel]] = None
    destructive: bool = False

    async def execute(self, **kwargs) -> ToolResult:
        raise NotImplementedError("Tools must implement the async execute method.")

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool_cls: Type[BaseTool]):
        instance = tool_cls()
        self._tools[instance.name] = instance
        return tool_cls

    def get_tool(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def list_tools(self) -> list[BaseTool]:
        return list(self._tools.values())

    def get_gemma_tools_schema(self) -> list[dict[str, Any]]:
        """
        Converts registered tools into OpenAI / Ollama standard function declaration format.
        """
        tools_schema = []
        for name, tool in self._tools.items():
            parameters = {"type": "object", "properties": {}, "required": []}
            if tool.args_schema:
                schema = tool.args_schema.model_json_schema()
                properties = schema.get("properties", {})
                required = schema.get("required", [])
                
                # Clean up schema for OpenAI / Ollama / Google AI Studio function calling compatibility
                cleaned_props = {}
                for prop_name, prop_data in properties.items():
                    prop_copy = self._clean_json_schema_prop(prop_data)
                    cleaned_props[prop_name] = prop_copy

                parameters = {
                    "type": "object",
                    "properties": cleaned_props,
                    "required": [r for r in required if r in cleaned_props]
                }

            tools_schema.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": parameters
                }
            })
        return tools_schema

    def _clean_json_schema_prop(self, prop_data: dict[str, Any]) -> dict[str, Any]:
        """Strip Pydantic v2 JSON Schema keywords rejected by Google AI Studio OpenAI endpoint."""
        prop = dict(prop_data)
        description = prop.get("description")

        # Collapse Optional/Union `anyOf` (e.g. [{"type": "array", ...}, {"type": "null"}])
        if "anyOf" in prop:
            non_null = [branch for branch in prop["anyOf"] if isinstance(branch, dict) and branch.get("type") != "null"]
            if non_null:
                prop = dict(non_null[0])
                if description and "description" not in prop:
                    prop["description"] = description
            else:
                prop = {"type": "string"}
                if description:
                    prop["description"] = description

        prop.pop("title", None)
        prop.pop("default", None)
        prop.pop("anyOf", None)
        prop.pop("$defs", None)

        if "type" not in prop:
            prop["type"] = "string"
        if prop.get("type") == "array" and "items" in prop and isinstance(prop["items"], dict):
            prop["items"] = self._clean_json_schema_prop(prop["items"])
        return prop

    def get_tools_metadata(self) -> list[dict[str, Any]]:
        """
        Returns rich metadata for frontend tool documentation and inspection.
        """
        metadata = []
        for name, tool in self._tools.items():
            param_schema = tool.args_schema.model_json_schema() if tool.args_schema else {}
            return_schema = tool.returns_schema.model_json_schema() if tool.returns_schema else {}
            metadata.append({
                "name": tool.name,
                "description": tool.description,
                "parameters": param_schema,
                "returns": return_schema,
                "destructive": tool.destructive
            })
        return metadata

registry = ToolRegistry()

def register_tool(cls: Type[BaseTool]):
    """Decorator to register a tool class into the global ToolRegistry."""
    registry.register(cls)
    return cls
