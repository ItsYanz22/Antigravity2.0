import uuid
import asyncio
from typing import Dict
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.database.session import get_db
from backend.database.models import Chat, Message
from backend.models.chat import ChatMessageRequest, ChatResponse, ChatCreateRequest, MessageSchema
from backend.agent.agent_loop import agent_loop
from backend.agent.gemma_client import set_request_overrides, reset_request_overrides

router = APIRouter(prefix="/api/chat", tags=["Chat"])
session_locks: Dict[str, asyncio.Lock] = {}

def get_session_lock(chat_id: str) -> asyncio.Lock:
    if chat_id not in session_locks:
        session_locks[chat_id] = asyncio.Lock()
    return session_locks[chat_id]

@router.post("/new", response_model=ChatResponse)
async def create_chat(req: ChatCreateRequest, db: AsyncSession = Depends(get_db)):
    chat_id = str(uuid.uuid4())
    chat = Chat(id=chat_id, title=req.title or "New Conversation")
    db.add(chat)
    await db.commit()
    return ChatResponse(id=chat.id, title=chat.title, created_at=chat.created_at, messages=[])

@router.get("/history")
async def get_chat_history(db: AsyncSession = Depends(get_db)):
    stmt = select(Chat).order_by(Chat.updated_at.desc())
    res = await db.execute(stmt)
    chats = res.scalars().all()
    result = []
    for c in chats:
        msg_stmt = select(Message).where(Message.chat_id == c.id).order_by(Message.created_at.asc())
        msg_res = await db.execute(msg_stmt)
        msgs = msg_res.scalars().all()
        msg_schemas = [
            MessageSchema(
                id=m.id,
                chat_id=m.chat_id,
                role=m.role,
                content=m.content,
                citations=m.citations.get("files") if m.citations else None,
                created_at=m.created_at
            ) for m in msgs
        ]
        result.append(ChatResponse(id=c.id, title=c.title, created_at=c.created_at, messages=msg_schemas))
    return result

@router.get("/{chat_id}", response_model=ChatResponse)
async def get_chat(chat_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Chat).where(Chat.id == chat_id)
    res = await db.execute(stmt)
    chat = res.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat session not found")

    msg_stmt = select(Message).where(Message.chat_id == chat_id).order_by(Message.created_at.asc())
    msg_res = await db.execute(msg_stmt)
    msgs = msg_res.scalars().all()
    msg_schemas = [
        MessageSchema(
            id=m.id,
            chat_id=m.chat_id,
            role=m.role,
            content=m.content,
            citations=m.citations.get("files") if m.citations else None,
            created_at=m.created_at
        ) for m in msgs
    ]
    return ChatResponse(id=chat.id, title=chat.title, created_at=chat.created_at, messages=msg_schemas)

@router.post("/message")
async def send_message(req: ChatMessageRequest, db: AsyncSession = Depends(get_db)):
    stmt = select(Chat).where(Chat.id == req.chat_id)
    res = await db.execute(stmt)
    chat = res.scalar_one_or_none()
    if not chat:
        chat = Chat(id=req.chat_id, title=req.message[:30] or "New Chat")
        db.add(chat)

    turn_id = str(uuid.uuid4())
    user_msg_id = str(uuid.uuid4())
    user_msg = Message(id=user_msg_id, chat_id=req.chat_id, role="user", content=req.message)
    db.add(user_msg)
    await db.commit()

    overrides = {
        "provider": req.provider,
        "google_ai_model": req.google_ai_model,
        "google_ai_api_key": req.google_ai_api_key,
        "ollama_base_url": req.ollama_base_url,
        "ollama_model": req.ollama_model,
        "offline_mode": req.offline_mode,
    }
    overrides = {k: v for k, v in overrides.items() if v is not None and v != ""}

    async def locked_stream_generator():
        lock = get_session_lock(req.chat_id)
        async with lock:
            token = set_request_overrides(overrides or None)
            try:
                async for chunk in agent_loop.run_chat_loop(req.chat_id, req.message, turn_id=turn_id):
                    yield chunk
            finally:
                reset_request_overrides(token)

    return StreamingResponse(
        locked_stream_generator(),
        media_type="text/event-stream"
    )

@router.delete("/{chat_id}")
async def delete_chat_session(chat_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(Chat).where(Chat.id == chat_id)
    res = await db.execute(stmt)
    chat = res.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat session not found")

    await db.delete(chat)
    await db.commit()
    return {"status": "success", "message": f"Session {chat_id} deleted cleanly."}
