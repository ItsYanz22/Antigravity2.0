from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.config.settings import settings
from backend.models.settings import AppSettingsSchema
from backend.database.session import get_db
from backend.database.models import AppSettings

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.get("", response_model=AppSettingsSchema)
async def get_settings(db: AsyncSession = Depends(get_db)):
    stmt = select(AppSettings).where(AppSettings.key == "global_config")
    res = await db.execute(stmt)
    entry = res.scalar_one_or_none()
    if entry:
        return AppSettingsSchema(**entry.value)
    
    return AppSettingsSchema(
        gemma_provider=settings.gemma_provider,
        ollama_base_url=settings.ollama_base_url,
        ollama_model=settings.ollama_model,
        google_ai_api_key=settings.google_ai_api_key,
        google_ai_model=settings.google_ai_model,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        offline_mode=settings.offline_mode,
        workspace_roots=settings.workspace_roots
    )

@router.post("", response_model=AppSettingsSchema)
async def update_settings(req: AppSettingsSchema, db: AsyncSession = Depends(get_db)):
    # Update global settings in memory
    settings.gemma_provider = req.gemma_provider
    settings.ollama_base_url = req.ollama_base_url
    settings.ollama_model = req.ollama_model
    settings.google_ai_api_key = req.google_ai_api_key
    settings.google_ai_model = req.google_ai_model
    settings.temperature = req.temperature
    settings.max_tokens = req.max_tokens
    settings.offline_mode = req.offline_mode
    if req.workspace_roots:
        settings.workspace_roots = req.workspace_roots

    # Persist to database
    stmt = select(AppSettings).where(AppSettings.key == "global_config")
    res = await db.execute(stmt)
    entry = res.scalar_one_or_none()
    if entry:
        entry.value = req.model_dump()
    else:
        entry = AppSettings(key="global_config", value=req.model_dump())
        db.add(entry)
    
    await db.commit()
    return req
