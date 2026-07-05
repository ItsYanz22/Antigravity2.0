import asyncio
import json
from backend.agent.agent_loop import agent_loop
from backend.database.session import init_db, AsyncSessionLocal

import backend.tools.file_tools
import backend.tools.vision_tools
import backend.tools.productivity_tools

async def main():
    await init_db()
    async with AsyncSessionLocal() as db:
        print("=== Test 1: Positive Resume Search ===")
        async for sse_line in agent_loop.run_chat_loop("test_chat_1", "Find my resume and summarize it.", db):
            if "event:" in sse_line or "final_response" in sse_line:
                print(sse_line.strip())

        print("\n=== Test 2: Negative Non-Existent File Search ===")
        async for sse_line in agent_loop.run_chat_loop("test_chat_2", "Find non_existent_doc_9999", db):
            if "event:" in sse_line or "final_response" in sse_line:
                print(sse_line.strip())

if __name__ == "__main__":
    asyncio.run(main())
