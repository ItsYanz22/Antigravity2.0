import sys
from pathlib import Path

# Add project root to sys.path so 'backend' package imports work from any execution folder
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config.settings import settings
from backend.database.session import init_db
from backend.rag.indexer import workspace_indexer

from backend.api import chat_router, file_router, tools_router, settings_router, system_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize Database Tables
    await init_db()
    # Trigger initial workspace indexing in background
    asyncio.create_task(workspace_indexer.scan_and_index())
    yield

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Gemma Nexus: Your Local AI Computer Agent powered by Gemma 4",
    lifespan=lifespan
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
        "provider": settings.gemma_provider,
        "status": "online"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

