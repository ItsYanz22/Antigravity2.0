import os
import asyncio
from pathlib import Path
from typing import List
from sqlalchemy import select

from backend.config.settings import settings
from backend.rag.chunker import chunk_text
from backend.rag.vector_store import vector_store
from backend.database.session import AsyncSessionLocal
from backend.database.models import IndexedFile

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".csv", ".py", ".json", ".html"}
EXCLUDE_DIRS = {"node_modules", ".git", "venv", "__pycache__", "build", "dist", ".cache"}

class WorkspaceIndexer:
    def __init__(self):
        self.is_indexing = False

    async def scan_and_index(self, roots: List[str] = None) -> dict:
        if self.is_indexing:
            return {"status": "already_indexing"}

        self.is_indexing = True
        project_root = Path(__file__).resolve().parent.parent.parent
        sample_data_dir = project_root / "sample_data"
        # In DEMO_MODE, only index bundled sample_data so we never scan the cloud server filesystem
        if settings.demo_mode:
            scan_roots = roots or [str(sample_data_dir)]
        else:
            scan_roots = roots or [str(sample_data_dir), str(Path.cwd() / "sample_data"), str(Path.cwd())]
        indexed_count = 0
        skipped_count = 0

        try:
            async with AsyncSessionLocal() as db:
                for root in scan_roots:
                    root_path = Path(root).resolve()
                    if not root_path.exists():
                        continue

                    try:
                        files_list = list(root_path.rglob("*"))
                    except Exception:
                        continue

                    for idx, file_path in enumerate(files_list):
                        if not file_path.is_file():
                            continue

                        # Yield to asyncio loop every 20 files to keep HTTP server on port 8000 instantly responsive
                        if idx % 20 == 0:
                            await asyncio.sleep(0)

                        if any(ex in file_path.parts for ex in EXCLUDE_DIRS):
                            continue

                        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                            continue

                        try:
                            mtime = file_path.stat().st_mtime
                            str_path = str(file_path)

                            stmt = select(IndexedFile).where(IndexedFile.file_path == str_path)
                            res = await db.execute(stmt)
                            existing = res.scalar_one_or_none()

                            if existing and existing.mtime >= mtime:
                                skipped_count += 1
                                continue

                            text = self._extract_text(file_path)
                            if not text or not text.strip():
                                continue

                            chunks = chunk_text(text, chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap)
                            vector_store.add_chunks(chunks, file_path=str_path, mtime=mtime)

                            if existing:
                                existing.mtime = mtime
                                existing.chunk_count = len(chunks)
                            else:
                                record = IndexedFile(
                                    file_path=str_path,
                                    file_name=file_path.name,
                                    file_extension=file_path.suffix.lower(),
                                    file_size=file_path.stat().st_size,
                                    mtime=mtime,
                                    chunk_count=len(chunks)
                                )
                                db.add(record)

                            indexed_count += 1
                        except Exception:
                            continue

                await db.commit()

            return {
                "status": "completed",
                "indexed_files": indexed_count,
                "skipped_files": skipped_count
            }
        finally:
            self.is_indexing = False

    def _extract_text(self, path: Path) -> str:
        ext = path.suffix.lower()
        if ext in [".txt", ".md", ".py", ".csv", ".json", ".html"]:
            return path.read_text(encoding="utf-8", errors="ignore")
        elif ext == ".pdf":
            try:
                import fitz
                doc = fitz.open(str(path))
                text = "\n".join(p.get_text() for p in doc)
                doc.close()
                return text
            except Exception:
                return ""
        elif ext == ".docx":
            try:
                import docx
                doc = docx.Document(str(path))
                return "\n".join(p.text for p in doc.paragraphs)
            except Exception:
                return ""
        return ""

workspace_indexer = WorkspaceIndexer()
