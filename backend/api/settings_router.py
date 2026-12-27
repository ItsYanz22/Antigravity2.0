from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.config.settings import settings
from backend.agent.gemma_client import gemma_client
from backend.models.settings import AppSettingsSchema
from backend.database.session import get_db
from backend.database.models import AppSettings

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.get("", response_model=AppSettingsSchema)
async def get_settings(db: AsyncSession = Depends(get_db)):
    if settings.demo_mode:
        # Never expose server API keys in hosted demo mode
        resolved_cloud_model = gemma_client._normalize_google_model(settings.google_ai_model)
        return AppSettingsSchema(
            gemma_provider=gemma_client._normalize_provider(settings.gemma_provider),
            ollama_base_url=settings.ollama_base_url,
            ollama_model=settings.ollama_model,
            google_ai_api_key="",
            google_ai_model=resolved_cloud_model,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            offline_mode=settings.offline_mode,
            demo_mode=True,
            workspace_roots=[]
        )

    stmt = select(AppSettings).where(AppSettings.key == "global_config")
    res = await db.execute(stmt)
    entry = res.scalar_one_or_none()
    if entry:
        data = dict(entry.value)
        data["demo_mode"] = settings.demo_mode
        return AppSettingsSchema(**data)
    
    return AppSettingsSchema(
        gemma_provider=settings.gemma_provider,
        ollama_base_url=settings.ollama_base_url,
        ollama_model=settings.ollama_model,
        google_ai_api_key=settings.google_ai_api_key,
        google_ai_model=settings.google_ai_model,
        temperature=settings.temperature,
        max_tokens=settings.max_tokens,
        offline_mode=settings.offline_mode,
        demo_mode=settings.demo_mode,
        workspace_roots=settings.workspace_roots
    )

@router.post("", response_model=AppSettingsSchema)
async def update_settings(req: AppSettingsSchema, db: AsyncSession = Depends(get_db)):
    if settings.demo_mode:
        raise HTTPException(
            status_code=403,
            detail="Settings cannot be modified in hosted demo mode. Run Gemma Nexus locally to configure providers and keys."
        )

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
