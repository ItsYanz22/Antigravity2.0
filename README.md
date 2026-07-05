# Gemma Nexus ⚡ Autonomous Desktop AI Agent Powered by Gemma 4

> **Privacy-First, On-Device Desktop AI Computer Agent with RAG Search, Multi-Step Tool Execution, Vision Diagnosis, and Human-in-the-Loop Safety.**

[![License: MIT](https://img.shields.io/badge/License-MIT-amber.svg)](LICENSE)
[![Gemma 4](https://img.shields.io/badge/Gemma_4-Local_8B_GGUF-blue.svg)](https://ollama.com/library/gemma4)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-15.1-black.svg)](https://nextjs.org)

---

## 💡 Motivation & Overview

Modern AI assistants live in the browser, isolated from your actual work environment. **Gemma Nexus** bridges this gap by serving as a **privacy-first, local-first autonomous desktop computer agent**. Running locally via **Ollama** (`gemma4:latest`), Gemma Nexus interacts directly with your operating system to search workspace files, extract document text, analyze screenshots, and manage productivity tasks — all while ensuring zero data leaves your machine.

---

## ✨ Key Features & Capabilities

- 🤖 **Local On-Device Intelligence**: Powered by `gemma4:latest` (8.0B parameter Q4_K_M GGUF) via local Ollama.
- 🔎 **Autonomous Multi-Step Tool Execution**: Dynamically chains 20+ desktop tools (`search_files`, `read_pdf`, `read_docx`, `read_txt`, `analyze_image`, `launch_application`).
- 📁 **Eager Server-Side File Ingestion**: Instant text extraction upon upload (PDF, DOCX, TXT, MD, CSV, JSON) injected into reasoning context without redundant search round-trips.
- 🛡️ **Human-in-the-Loop Security Sandbox**: Explicit modal approval required before executing destructive computer actions (`delete_file`, `move_file`, `write_email`, `launch_application`).
- ⚡ **Nexus SVG Node Graph**: Real-time visualization of agent reasoning convergence nodes (`Plan` ➔ `Reason` ➔ `Tools` ➔ `Grounded Response`).
- 📚 **Local RAG Vector Search**: Document chunking and `sentence-transformers` FAISS index with file `mtime` auto-indexing.

---

## 🏗️ Architecture & Flow

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant NextJS as Next.js Web UI
    participant FastAPI as FastAPI Backend
    participant Agent as Gemma 4 Agent Loop
    participant Tools as System Tools & Sandbox
    participant Ollama as Local Ollama (gemma4:latest)

    User->>NextJS: Submits query ("Find my resume and summarize it")
    NextJS->>FastAPI: POST /api/chat/message (SSE Stream)
    FastAPI->>Agent: Initialize Turn-Scoped Context (turn_id)
    Agent->>Agent: Instant Plan Generation (<1ms)
    Agent->>Ollama: Reason Next Action & Tool Declarations
    Ollama-->>Agent: Returns Tool Call (search_files)
    Agent->>Tools: Execute search_files(query="resume")
    Tools-->>Agent: Returns ["sample_data/resume_johndoe.pdf"]
    Agent->>Tools: Execute read_pdf("sample_data/resume_johndoe.pdf")
    Tools-->>Agent: Returns extracted text
    Agent->>Ollama: Synthesize Final Summary with Citations
    Ollama-->>Agent: Final Response Text
    Agent-->>NextJS: Stream SSE Events (plan, reason, tool_call, final_response)
    NextJS-->>User: Render Response & Nexus SVG Node Graph
```

---

## 🚀 Quickstart & Setup

### Option A: Local-First Mode (Recommended)

#### 1. Prerequisites
- **Python 3.10+**
- **Node.js 18+**
- **Ollama**: [Download Ollama](https://ollama.com/) and pull Gemma 4:
  ```bash
  ollama pull gemma4:latest
  ```

#### 2. Environment Setup
Clone the repository and copy the environment template:
```bash
git clone https://github.com/priyanshusahoo/gemma-nexus.git
cd gemma-nexus
cp .env.example .env
```

#### 3. Backend Setup
```bash
cd backend
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
python main.py
```
> 📍 Backend runs at `http://localhost:8000`.

#### 4. Frontend Setup
In a new terminal window:
```bash
cd frontend
npm install
npm run dev
```
> 📍 Dashboard runs at `http://localhost:3000`.

---

### Option B: Cloud Mode (Google AI Studio Fallback)

If you do not have Ollama installed locally, set your Google AI Studio API key in `.env`:
```env
GEMMA_PROVIDER=google_ai
GOOGLE_AI_API_KEY=your_google_ai_studio_api_key_here
GOOGLE_AI_MODEL=gemma-4
```

---

## 🧪 Current Status & Verification Summary

| Component | Status | Verification |
| :--- | :--- | :--- |
| **Gemma 4 Ollama Function Calling** | ✅ Verified | Prompt-injected tool signatures + regex extraction parser avoiding CUDA crashes. |
| **Eager Upload Text Ingestion** | ✅ Verified | Server-side text extraction on upload (`read_pdf`/`read_docx`/`read_txt`) injected into context. |
| **Multi-Root File Access** | ✅ Verified | Scans `Desktop`, `Downloads`, `Documents`, and custom paths across Windows drives (`C:\`, `D:\`, `E:\`). |
| **Turn-Scoped State Isolation** | ✅ Verified | `AgentTurnContext` per turn with `asyncio.Lock()` per session serialization (`test_concurrent_turns.py`). |
| **SQLite WAL Lock Prevention** | ✅ Verified | `PRAGMA journal_mode=WAL` + 30s busy timeout eliminating `database is locked` errors. |
| **Unit Test Suite** | ✅ Verified | All Pytest test suites passing (`python -m pytest backend/tests`). |

---

## 🛡️ Hosted Demo Mode Sandboxing

When deployed to cloud environments (Render / Vercel), set `DEMO_MODE=true` in `.env`:
- Sandboxes file operations strictly to `./sample_data`.
- Safely blocks destructive system operations (`delete_file`, `move_file`, `launch_application`) with a clear in-UI notification.

---

## 📜 License

Distributed under the MIT License. See [LICENSE](LICENSE) for details.
