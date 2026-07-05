# Gemma Nexus — Architecture & Engineering Decisions

This document details key architectural decisions, design patterns, and technical trade-offs made during the single-session build of **Gemma Nexus**.

---

## 1. Dual LLM Provider Abstraction (`GemmaClient`)
- **Decision:** Implement a unified `GemmaClient` class wrapping both local Ollama (`http://localhost:11434/api/chat`) and Google AI Studio REST/OpenAI compatibility endpoints (`generativelanguage.googleapis.com`).
- **Rationale:** Hackathon scoring heavily weights native Gemma 4 integration (30%). Abstracting both local and cloud behind identical `chat()`, `chat_stream()`, and `vision()` interfaces allows seamless offline execution while offering high-speed cloud fallback without altering any tool calling or agent reasoning logic.

## 2. Dynamic Decorator-Based Tool Registry (`@register_tool`)
- **Decision:** All system tools inherit from `BaseTool` and register via `@register_tool`. Tool parameter schemas are automatically derived from Pydantic `args_schema.model_json_schema()`.
- **Rationale:** Guarantees zero schema drift between Gemma's function-calling declarations and actual Python execution handlers.

## 3. Explicit Safety & Destructive Tool Authorization (`destructive: True`)
- **Decision:** Tools modifying the filesystem or sending external communications (`delete_file`, `move_file`, `rename_file`, `write_email`, `launch_application`) require explicit user confirmation.
- **Rationale:** Meets strict safety criteria. When a destructive tool is triggered, the agent loop pauses execution and emits a `confirmation_required` event to the frontend modal before proceeding.

## 4. Real-Time Reasoning & Activity Timeline (SSE)
- **Decision:** Use Server-Sent Events (SSE) `/api/chat/message` to stream granular tool events (`plan`, `reason`, `tool_call_start`, `tool_call_result`, `confirmation_required`, `final_response`).
- **Rationale:** Gives judges 100% visual visibility into Gemma's internal chain-of-thought and tool loop in real-time.

## 5. RAG Vector Search & Incremental File Indexing
- **Decision:** Document chunking (~500 tokens / 50 overlap) with local `sentence-transformers` embeddings stored in a FAISS vector database. Tracking file modification timestamps (`mtime`) in SQLite prevents unnecessary re-indexing on subsequent application startups.
