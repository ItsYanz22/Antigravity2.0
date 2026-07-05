import asyncio
import pytest
from backend.database.session import init_db, AsyncSessionLocal
from backend.database.models import Chat, Message, ToolExecutionLog
from sqlalchemy import select

@pytest.mark.asyncio
async def test_delete_session_cascade():
    await init_db()
    
    chat_id = "test_del_session_123"
    async with AsyncSessionLocal() as db:
        chat = Chat(id=chat_id, title="Test Delete Session")
        msg = Message(id="msg_123", chat_id=chat_id, role="user", content="Hello world")
        log = ToolExecutionLog(id="log_123", chat_id=chat_id, step_type="plan", reasoning="Planning")
        db.add_all([chat, msg, log])
        await db.commit()

    # Verify session exists
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Chat).where(Chat.id == chat_id))
        assert res.scalar_one_or_none() is not None

    # Delete session
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Chat).where(Chat.id == chat_id))
        chat_obj = res.scalar_one_or_none()
        await db.delete(chat_obj)
        await db.commit()

    # Assert session and cascaded records are gone
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Chat).where(Chat.id == chat_id))
        assert res.scalar_one_or_none() is None
        
        msg_res = await db.execute(select(Message).where(Message.chat_id == chat_id))
        assert len(msg_res.scalars().all()) == 0

    print("Test Delete Session Cascade PASSED!")

if __name__ == "__main__":
    asyncio.run(test_delete_session_cascade())
