import asyncio
import json
from backend.agent.gemma_client import gemma_client
from backend.agent.tool_registry import registry

# Import tools
import backend.tools.file_tools
import backend.tools.vision_tools
import backend.tools.productivity_tools

async def main():
    print("--- 1. Testing Health Check ---")
    health = await gemma_client.check_health()
    print("Health Status:", json.dumps(health, indent=2))

    print("\n--- 2. Testing Chat with Tools ---")
    tools = registry.get_gemma_tools_schema()
    messages = [
        {"role": "user", "content": "Find my resume and summarize it."}
    ]
    
    res = await gemma_client.chat(messages=messages, tools=tools)
    print("\nChat Response Result:")
    print("Status:", res.get("status"))
    print("Content:", res.get("content"))
    print("Tool Calls:", res.get("tool_calls"))
    print("Last Error:", res.get("last_error"))
    if res.get("debug_payload"):
        print("Debug Payload Sent:", res.get("debug_payload")[:500])

if __name__ == "__main__":
    asyncio.run(main())
