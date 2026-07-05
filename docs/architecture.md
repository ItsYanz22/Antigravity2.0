# Gemma Nexus — Architecture & Agent Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Frontend as Next.js UI (Glassmorphic)
    participant Agent as Agent Orchestrator (AgentLoop)
    participant Gemma as Gemma 4 LLM (Ollama / AI Studio)
    participant Registry as Tool Registry
    participant Safety as Safety Guardrail
    participant DB as SQLite DB

    User->>Frontend: Submit prompt ("Find my resume and summarize it")
    Frontend->>Agent: POST /api/chat/message (SSE Stream)
    
    rect rgb(20, 20, 35)
        Note over Agent,Gemma: 1. Task Planning Phase
        Agent->>Gemma: Request high-level execution plan
        Gemma-->>Agent: Returns 3-step plan
        Agent->>Frontend: SSE Event: plan_ready
    end

    rect rgb(30, 25, 45)
        Note over Agent,Registry: 2. Autonomous Reasoning & Tool Call Loop (Max 5 Iterations)
        loop Tool Loop
            Agent->>Gemma: Prompt + Conversation History + Function Declarations
            Gemma-->>Agent: Function Call Request: search_files(query="resume")
            Agent->>Frontend: SSE Event: tool_call_start
            
            alt Is Tool Destructive?
                Agent->>Safety: Check tool.destructive
                Safety-->>Frontend: Trigger Confirmation Modal UI
                User->>Safety: Approve Action
            end

            Agent->>Registry: Execute search_files()
            Registry-->>Agent: Tool Result: ["/sample_data/resume_johndoe.pdf"]
            Agent->>Frontend: SSE Event: tool_call_result
            
            Agent->>Gemma: Tool Output + Read PDF Request
            Gemma-->>Agent: Function Call Request: read_pdf(path="...")
            Agent->>Registry: Execute read_pdf()
            Registry-->>Agent: Extracted Resume Text
        end
    end

    rect rgb(20, 35, 25)
        Note over Agent,Frontend: 3. Final Synthesis & Citations
        Agent->>Gemma: Generate grounded summary with file citations
        Gemma-->>Agent: Final Cited Response
        Agent->>DB: Persist Chat Message & Tool Logs
        Agent->>Frontend: SSE Event: final_response
    end
```

## System Component Overview

1. **Frontend UI**: Built with Next.js App Router, TypeScript, TailwindCSS, Framer Motion, and Lucide React icons. Features real-time SSE streaming, live Activity Execution Timeline, interactive file preview drawer, and destructive confirmation modals.
2. **FastAPI Backend**: Async Python web server managing API endpoints, SSE event streaming, database migrations, and tool execution pipelines.
3. **Agent Pipeline**: Consists of modular components:
   - `Planner`: Breaks down complex prompts into sub-tasks.
   - `Reasoner`: Evaluates task context and decides tool invocation.
   - `ToolRegistry`: Auto-generates OpenAI/Ollama compatible function schemas.
   - `Executor`: Sandboxed tool executor with destructive safety check.
   - `Validator`: Checks output integrity and limits loop iterations to max 5 passes.
4. **RAG Vector Database**: Local document chunker, sentence-transformers embedding model, and FAISS vector index with mtime caching.
