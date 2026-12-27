import os
import sys
from pathlib import Path

# Add project root to sys.path so 'backend' package imports work from any execution folder
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from backend.config.settings import settings
from backend.database.session import init_db
from backend.rag.indexer import workspace_indexer

from backend.api import chat_router, file_router, tools_router, settings_router, system_router


async def _safe_startup_index():
    try:
        await workspace_indexer.scan_and_index()
    except Exception as e:
        print(f"[Startup Index Warning] {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Database Tables
    await init_db()
    # Trigger initial workspace indexing in background without risking startup crash
    asyncio.create_task(_safe_startup_index())
    yield

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Gemma Nexus: Your Local AI Computer Agent powered by Gemma 4",
    lifespan=lifespan
)

# CORS Configuration
# allow_credentials=False is required by the CORS spec when allow_origins=["*"]
cors_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
allow_all = "*" in cors_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if allow_all else cors_origins,
    allow_credentials=False if allow_all else True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print(f"[Unhandled Error] {request.method} {request.url.path}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)},
    )

# Include Routers
app.include_router(chat_router.router)
app.include_router(file_router.router)
app.include_router(tools_router.router)
app.include_router(settings_router.router)
app.include_router(system_router.router)

@app.get("/")
async def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "build": "2026-12-27-v2",
        "provider": settings.gemma_provider,
        "status": "online"
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

