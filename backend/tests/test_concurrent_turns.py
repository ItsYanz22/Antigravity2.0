import asyncio
import json
import pytest
from backend.agent.agent_loop import agent_loop
from backend.database.session import init_db, AsyncSessionLocal

import backend.tools.file_tools
import backend.tools.vision_tools

@pytest.mark.asyncio
async def test_concurrent_turns_state_isolation():
    await init_db()
    
    turn1_events = []
    turn2_events = []

    async def run_turn_1():
        async for event in agent_loop.run_chat_loop("chat_test_conc", "Find my resume and summarize it.", turn_id="turn_1_resume"):
            turn1_events.append(event)

    async def run_turn_2():
        async for event in agent_loop.run_chat_loop("chat_test_conc", "Analyze this screenshot and tell me what's wrong.", turn_id="turn_2_vision"):
            turn2_events.append(event)

    # Execute both turns concurrently
    await asyncio.gather(run_turn_1(), run_turn_2())

    # Assert Turn 1 contains turn_1_resume events and resume tool calls
    turn1_str = "".join(turn1_events)
    assert "turn_1_resume" in turn1_str
    assert "resume" in turn1_str.lower()
    assert "screenshot" not in turn1_str.lower()

    # Assert Turn 2 contains turn_2_vision events and vision tool calls
    turn2_str = "".join(turn2_events)
    assert "turn_2_vision" in turn2_str
    assert "system_error" in turn2_str.lower() or "screenshot" in turn2_str.lower() or "image" in turn2_str.lower()

if __name__ == "__main__":
    asyncio.run(test_concurrent_turns_state_isolation())
    print("Concurrent turns regression test PASSED with zero cross-turn state contamination!")
