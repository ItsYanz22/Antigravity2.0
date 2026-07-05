import pytest
from backend.agent.tool_registry import registry
from backend.tools.file_tools import SearchFilesTool, ReadTxtTool, MoveFileTool
from backend.tools.productivity_tools import CalculateTool

@pytest.mark.asyncio
async def test_tool_registry_registration():
    tools = registry.list_tools()
    assert len(tools) > 0
    names = [t.name for t in tools]
    assert "search_files" in names
    assert "calculate" in names

@pytest.mark.asyncio
async def test_calculate_tool():
    tool = CalculateTool()
    res = await tool.execute(expression="25 * 4 + 15")
    assert res.success is True
    assert res.data["result"] == 115

@pytest.mark.asyncio
async def test_destructive_flag():
    move_tool = MoveFileTool()
    assert move_tool.destructive is True
    
    search_tool = SearchFilesTool()
    assert search_tool.destructive is False
