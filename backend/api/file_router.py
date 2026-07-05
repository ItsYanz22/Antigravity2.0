import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

from backend.rag.indexer import workspace_indexer
from backend.rag.vector_store import vector_store
from backend.agent.gemma_client import gemma_client
from backend.tools.file_tools import ReadPdfTool, ReadTxtTool, ReadDocxTool

router = APIRouter(prefix="/api", tags=["Files & RAG"])

UPLOAD_DIR = Path.cwd() / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# In-memory store for eagerly ingested uploaded files to be attached to turn context
eager_uploaded_files_queue: List[Dict[str, Any]] = []
chat_uploaded_files_store: Dict[str, List[Dict[str, Any]]] = {}

class PdfReadRequest(BaseModel):
    path: Optional[str] = None

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    chat_id: Optional[str] = Form(None)
):
    target_path = UPLOAD_DIR / file.filename
    try:
        with open(target_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        abs_path = str(target_path.resolve())
        ext = target_path.suffix.lower()
        extracted_text = ""

        # Eager Server-Side Document Text Extraction
        if ext == ".pdf":
            pdf_tool = ReadPdfTool()
            res = await pdf_tool.execute(path=abs_path)
            if res.success and res.data and "text" in res.data:
                extracted_text = res.data["text"]
        elif ext in [".docx", ".doc"]:
            docx_tool = ReadDocxTool()
            res = await docx_tool.execute(path=abs_path)
            if res.success and res.data and "text" in res.data:
                extracted_text = res.data["text"]
        elif ext in [".txt", ".md", ".csv", ".json", ".py", ".html"]:
            txt_tool = ReadTxtTool()
            res = await txt_tool.execute(path=abs_path)
            if res.success and res.data and "text" in res.data:
                extracted_text = res.data["text"]

        payload = {
            "filename": file.filename,
            "path": abs_path,
            "text": extracted_text[:10000],  # Truncate to 10k chars for optimal prompt window
            "size": target_path.stat().st_size
        }

        eager_uploaded_files_queue.append(payload)

        if chat_id:
            if chat_id not in chat_uploaded_files_store:
                chat_uploaded_files_store[chat_id] = []
            chat_uploaded_files_store[chat_id].append(payload)

        print(f"[Eager Upload Ingest] Ingested '{file.filename}' ({len(extracted_text)} chars extracted) for chat_id={chat_id}")

        return {
            "filename": file.filename,
            "path": abs_path,
            "size": target_path.stat().st_size,
            "text_length": len(extracted_text)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")

@router.get("/search")
async def search_rag(q: str, limit: int = 5):
    results = vector_store.search(q, top_k=limit)
    return {"query": q, "results": results}

@router.post("/index")
async def trigger_index():
    res = await workspace_indexer.scan_and_index()
    return res

@router.post("/image")
async def analyze_image_endpoint(
    prompt: Optional[str] = Form("Analyze this image and describe details"),
    file: UploadFile = File(...)
):
    try:
        content = await file.read()
        analysis = await gemma_client.vision(prompt=prompt, image_bytes=content)
        return {"filename": file.filename, "analysis": analysis}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image vision processing error: {str(e)}")

@router.post("/pdf")
async def read_pdf_endpoint(
    body: Optional[PdfReadRequest] = None,
    path: Optional[str] = None
):
    target_path = path or (body.path if body else None)
    if not target_path:
        raise HTTPException(status_code=400, detail="Missing required 'path' parameter")
    pdf_tool = ReadPdfTool()
    res = await pdf_tool.execute(path=target_path)
    return res.model_dump()
