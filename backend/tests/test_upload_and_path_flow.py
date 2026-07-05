import asyncio
import pytest
from pathlib import Path

from backend.agent.agent_loop import agent_loop
from backend.agent.reasoner import reason_next_action
from backend.database.session import init_db, AsyncSessionLocal
from backend.api.file_router import eager_uploaded_files_queue

import backend.tools.file_tools
import backend.tools.vision_tools

@pytest.mark.asyncio
async def test_stated_path_direct_dispatch():
    sample_path = str((Path.cwd() / "sample_data" / "resume_johndoe.pdf").resolve())
    messages = [{"role": "user", "content": f'Please summarize this file for me at path: "{sample_path}"'}]
    
    res = await reason_next_action(messages)
    assert res["status"] == "success"
    assert len(res["tool_calls"]) == 1
    tool_call = res["tool_calls"][0]
    assert tool_call["name"] == "read_pdf"
    assert tool_call["arguments"]["path"] == sample_path
    print("Test Stated Path Direct Dispatch PASSED!")

@pytest.mark.asyncio
async def test_eager_upload_ingestion_flow():
    await init_db()
    
    sample_pdf = str((Path.cwd() / "sample_data" / "resume_johndoe.pdf").resolve())
    eager_uploaded_files_queue.append({
        "filename": "Research Resume.pdf",
        "path": sample_pdf,
        "text": "John Doe Senior Software Engineer Experience Python FastAPI Next.js",
        "size": 1024
    })

    events = []
    async with AsyncSessionLocal() as db:
        async for sse_line in agent_loop.run_chat_loop("test_upload_chat_2", "Summarize its contents"):
            events.append(sse_line)

    full_output = "".join(events)
    assert "file_ingested" in full_output
    assert "Research Resume.pdf" in full_output
    assert "agent_loop.py" not in full_output
    print("Test Eager Upload Ingestion Flow PASSED!")

if __name__ == "__main__":
    asyncio.run(test_stated_path_direct_dispatch())
    asyncio.run(test_eager_upload_ingestion_flow())
