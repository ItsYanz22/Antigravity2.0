from fastapi import APIRouter
from backend.agent.executor import pending_confirmations
from backend.models.tool import ConfirmationRequest
from backend.tools.system_tools import SystemInfoTool
from backend.agent.gemma_client import gemma_client

router = APIRouter(prefix="/api/system", tags=["System & Confirmations"])

@router.get("")
async def get_system_metrics():
    tool = SystemInfoTool()
    res = await tool.execute()
    return res.model_dump()

@router.get("/health")
async def health_check():
    """
    Performs runtime health check verifying Ollama / Google AI Studio availability & model status.
    """
    return await gemma_client.check_health()

@router.post("/confirm")
async def process_confirmation(req: ConfirmationRequest):
    if req.confirmation_id in pending_confirmations:
        pending_confirmations[req.confirmation_id]["approved"] = req.approved
        return {
            "status": "received",
            "confirmation_id": req.confirmation_id,
            "approved": req.approved
        }
    return {"status": "expired_or_not_found", "confirmation_id": req.confirmation_id}
