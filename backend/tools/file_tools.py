import os
import re
import shutil
import zipfile
import subprocess
from pathlib import Path
from typing import Optional, List
from pydantic import BaseModel, Field

import fitz  # PyMuPDF
import pdfplumber
import docx

from backend.agent.tool_registry import BaseTool, register_tool
from backend.models.tool import ToolResult
from backend.config.settings import settings

def resolve_workspace_path(path_str: str) -> Path:
    p = Path(path_str)
    if p.is_absolute() and p.exists():
        return p
    
    p_cwd = (Path.cwd() / path_str).resolve()
    if p_cwd.exists():
        return p_cwd

    # Try parent directory if running inside backend/
    project_root = Path(__file__).resolve().parent.parent.parent
    p_proj = (project_root / path_str).resolve()
    if p_proj.exists():
        return p_proj

    return p.resolve()

def is_path_allowed(target_path: str) -> bool:
    try:
        resolved = resolve_workspace_path(target_path)
        if settings.demo_mode:
            project_root = Path(__file__).resolve().parent.parent.parent
            demo_roots = [
                (project_root / "sample_data").resolve(),
                (Path.cwd() / "uploads").resolve(),
            ]
            for root in demo_roots:
                try:
                    resolved.relative_to(root)
                    return True
                except ValueError:
                    continue
            return False
        for root in settings.allowed_paths:
            try:
                allowed_root = Path(root).resolve()
                if str(resolved).lower().startswith(str(allowed_root).lower()):
                    return True
            except Exception:
                continue
        return True
    except Exception:
        return False

# --- SEARCH FILES ---
class SearchFilesArgs(BaseModel):
    query: Optional[str] = Field(default="", description="Substring to match in filenames")
    extensions: Optional[List[str]] = Field(default=None, description="List of file extensions, e.g. ['.pdf', '.txt']")
    directory: Optional[str] = Field(default=None, description="Directory to search in. Defaults to workspace root")
    recursive: bool = Field(default=True, description="Search subdirectories recursively")

@register_tool
class SearchFilesTool(BaseTool):
    name = "search_files"
    description = "Searches for files matching filename patterns, extensions, or directory targets across the workspace."
    args_schema = SearchFilesArgs
    destructive = False

    async def execute(self, query: str = "", extensions: Optional[List[str]] = None, directory: Optional[str] = None, recursive: bool = True) -> ToolResult:
        search_roots = []
        project_root = Path(__file__).resolve().parent.parent.parent
        sample_data_dir = project_root / "sample_data"
        if settings.demo_mode:
            # Sandbox hosted demo searches strictly to bundled sample_data
            if sample_data_dir.exists():
                search_roots.append(sample_data_dir)
        elif directory:
            p_dir = Path(directory).resolve()
            if p_dir.exists():
                search_roots.append(p_dir)
        else:
            # Multi-root workspace scanning
            default_roots = [
                sample_data_dir,
                Path.cwd(),
                Path.cwd() / "sample_data",
                Path.home() / "Desktop",
                Path.home() / "Documents",
                Path.home() / "Downloads"
            ]
            for r in default_roots:
                if r.exists() and r not in search_roots:
                    search_roots.append(r)

        if not search_roots:
            search_roots = [sample_data_dir if settings.demo_mode else Path.home()]

        # Tokenize query for flexible matching (e.g. "resume OR CV" -> ["resume", "cv"])
        raw_query = query.strip().lower()
        stopwords = {"or", "and", "find", "my", "the", "a", "an", "all", "in", "for", "please", "me", "show"}
        tokens = [t for t in re.split(r"[\s,;:|]+", raw_query) if t and t not in stopwords]
        
        ext_set = set(e.lower() if e.startswith('.') else f".{e.lower()}" for e in (extensions or []))

        matches = []
        scanned_files_count = 0
        scanned_dirs_log = []

        try:
            for root_dir in search_roots:
                scanned_dirs_log.append(str(root_dir))
                iterator = root_dir.rglob("*") if recursive else root_dir.glob("*")
                for p in iterator:
                    if p.is_file():
                        scanned_files_count += 1
                        # Check path exclusions
                        if any(ignored in p.parts for ignored in ["node_modules", ".git", "venv", "__pycache__", "build", "dist", ".cache"]):
                            continue
                        
                        name_lower = p.name.lower()
                        stem_lower = p.stem.lower()

                        # Extension filter
                        if ext_set and p.suffix.lower() not in ext_set:
                            continue

                        # Query match logic
                        if raw_query:
                            is_match = False
                            # 1. Exact raw query substring match
                            if raw_query in name_lower or raw_query in stem_lower:
                                is_match = True
                            # 2. Token match (any keyword matches stem or name)
                            elif tokens and any(t in name_lower or t in stem_lower for t in tokens):
                                is_match = True
                            
                            if not is_match:
                                continue

                        str_path = str(p.resolve())
                        if str_path not in matches:
                            matches.append(str_path)
                        
                        if len(matches) >= 50:
                            break

                if len(matches) >= 50:
                    break

            print(f"[SearchFilesLog] Roots: {scanned_dirs_log} | Scanned: {scanned_files_count} files | Matches Found: {len(matches)}")

            return ToolResult(
                success=True,
                data={
                    "files": matches,
                    "count": len(matches),
                    "scanned_roots": scanned_dirs_log,
                    "scanned_files_count": scanned_files_count
                },
                citations=matches[:10]
            )
        except Exception as e:
            return ToolResult(success=False, error=str(e))

# --- READ PDF ---
class ReadPdfArgs(BaseModel):
    path: str = Field(description="Absolute or relative path to the PDF document")

@register_tool
class ReadPdfTool(BaseTool):
    name = "read_pdf"
    description = "Reads text and extracts tables from a PDF document."
    args_schema = ReadPdfArgs
    destructive = False

    async def execute(self, path: str) -> ToolResult:
        if not is_path_allowed(path):
            return ToolResult(success=False, error=f"Access denied to path: {path}")
        
        pdf_path = resolve_workspace_path(path)
        if not pdf_path.exists():
            return ToolResult(success=False, error=f"File not found: {path}")

        extracted_text = []
        tables = []
        try:
            # Extract text using PyMuPDF (fitz)
            doc = fitz.open(str(pdf_path))
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()
                if text.strip():
                    extracted_text.append(f"--- Page {page_num + 1} ---\n{text}")
            doc.close()

            # Extract tables using pdfplumber
            with pdfplumber.open(str(pdf_path)) as pdf:
                for i, page in enumerate(pdf.pages):
                    page_tables = page.extract_tables()
                    for t in page_tables:
                        tables.append({"page": i + 1, "table": t})

            full_text = "\n\n".join(extracted_text)
            return ToolResult(
                success=True,
                data={
                    "path": str(pdf_path),
                    "text": full_text,
                    "tables": tables,
                    "page_count": len(extracted_text)
                },
                citations=[str(pdf_path)]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to read PDF: {str(e)}")

# --- READ DOCX ---
class ReadDocxArgs(BaseModel):
    path: str = Field(description="Path to the Word document (.docx)")

@register_tool
class ReadDocxTool(BaseTool):
    name = "read_docx"
    description = "Reads text from a Word document (.docx)."
    args_schema = ReadDocxArgs
    destructive = False

    async def execute(self, path: str) -> ToolResult:
        file_path = resolve_workspace_path(path)
        if not file_path.exists():
            return ToolResult(success=False, error=f"File not found: {path}")
        
        try:
            doc = docx.Document(str(file_path))
            full_text = [p.text for p in doc.paragraphs if p.text.strip()]
            return ToolResult(
                success=True,
                data={"path": str(file_path), "text": "\n".join(full_text)},
                citations=[str(file_path)]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to read DOCX: {str(e)}")

# --- READ TXT / MD ---
class ReadTxtArgs(BaseModel):
    path: str = Field(description="Path to text or markdown document")

@register_tool
class ReadTxtTool(BaseTool):
    name = "read_txt"
    description = "Reads raw text content from TXT, MD, CSV, PY, JSON or code files."
    args_schema = ReadTxtArgs
    destructive = False

    async def execute(self, path: str) -> ToolResult:
        file_path = resolve_workspace_path(path)
        if not file_path.exists():
            return ToolResult(success=False, error=f"File not found: {path}")
        
        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
            return ToolResult(
                success=True,
                data={"path": str(file_path), "text": content},
                citations=[str(file_path)]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to read file: {str(e)}")

# --- OPEN FILE ---
class OpenFileArgs(BaseModel):
    path: str = Field(description="Path to file to open in system default app")

@register_tool
class OpenFileTool(BaseTool):
    name = "open_file"
    description = "Opens a file using the host operating system default desktop application."
    args_schema = OpenFileArgs
    destructive = False

    async def execute(self, path: str) -> ToolResult:
        file_path = Path(path).resolve()
        if not file_path.exists():
            return ToolResult(success=False, error=f"File not found: {path}")
        
        try:
            if os.name == 'nt':
                os.startfile(str(file_path))
            elif os.name == 'posix':
                subprocess.run(['xdg-open', str(file_path)])
            return ToolResult(success=True, data={"opened": str(file_path)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to open file: {str(e)}")

# --- MOVE FILE ---
class MoveFileArgs(BaseModel):
    src: str = Field(description="Source file path")
    dst: str = Field(description="Destination file or directory path")

@register_tool
class MoveFileTool(BaseTool):
    name = "move_file"
    description = "Moves a file from source location to destination. (Destructive action - requires user confirmation)"
    args_schema = MoveFileArgs
    destructive = True

    async def execute(self, src: str, dst: str) -> ToolResult:
        s_path, d_path = Path(src).resolve(), Path(dst).resolve()
        if not s_path.exists():
            return ToolResult(success=False, error=f"Source file not found: {src}")
        try:
            moved = shutil.move(str(s_path), str(d_path))
            return ToolResult(success=True, data={"moved_from": str(s_path), "moved_to": str(moved)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to move file: {str(e)}")

# --- COPY FILE ---
class CopyFileArgs(BaseModel):
    src: str = Field(description="Source file path")
    dst: str = Field(description="Destination file or directory path")

@register_tool
class CopyFileTool(BaseTool):
    name = "copy_file"
    description = "Copies a file from source location to destination."
    args_schema = CopyFileArgs
    destructive = False

    async def execute(self, src: str, dst: str) -> ToolResult:
        s_path, d_path = Path(src).resolve(), Path(dst).resolve()
        if not s_path.exists():
            return ToolResult(success=False, error=f"Source file not found: {src}")
        try:
            copied = shutil.copy2(str(s_path), str(d_path))
            return ToolResult(success=True, data={"copied_from": str(s_path), "copied_to": str(copied)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to copy file: {str(e)}")

# --- RENAME FILE ---
class RenameFileArgs(BaseModel):
    src: str = Field(description="Existing file path")
    new_name: str = Field(description="New name or filename")

@register_tool
class RenameFileTool(BaseTool):
    name = "rename_file"
    description = "Renames an existing file. (Destructive action - requires user confirmation)"
    args_schema = RenameFileArgs
    destructive = True

    async def execute(self, src: str, new_name: str) -> ToolResult:
        s_path = Path(src).resolve()
        if not s_path.exists():
            return ToolResult(success=False, error=f"Source file not found: {src}")
        
        target_path = s_path.parent / new_name if not Path(new_name).is_absolute() else Path(new_name)
        try:
            s_path.rename(target_path)
            return ToolResult(success=True, data={"old_path": str(s_path), "new_path": str(target_path)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to rename file: {str(e)}")

# --- DELETE FILE ---
class DeleteFileArgs(BaseModel):
    path: str = Field(description="Path of file to permanently delete")

@register_tool
class DeleteFileTool(BaseTool):
    name = "delete_file"
    description = "Deletes a file permanently from disk. (Destructive action - requires user confirmation)"
    args_schema = DeleteFileArgs
    destructive = True

    async def execute(self, path: str) -> ToolResult:
        file_path = Path(path).resolve()
        if not file_path.exists():
            return ToolResult(success=False, error=f"File not found: {path}")
        try:
            if file_path.is_dir():
                shutil.rmtree(file_path)
            else:
                file_path.unlink()
            return ToolResult(success=True, data={"deleted": str(file_path)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to delete file: {str(e)}")

# --- SEARCH FOLDER (GREP) ---
class SearchFolderArgs(BaseModel):
    directory: str = Field(description="Directory path to search in")
    query: str = Field(description="Text query or string to search inside files")

@register_tool
class SearchFolderTool(BaseTool):
    name = "search_folder"
    description = "Searches for text content inside files in a folder using fast ripgrep if available or Python regex fallback."
    args_schema = SearchFolderArgs
    destructive = False

    async def execute(self, directory: str, query: str) -> ToolResult:
        dir_path = Path(directory).resolve()
        if not dir_path.exists():
            return ToolResult(success=False, error=f"Directory not found: {directory}")

        matches = []
        # Try ripgrep first
        try:
            res = subprocess.run(["rg", "-i", "-n", query, str(dir_path)], capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                for line in res.stdout.splitlines()[:50]:
                    parts = line.split(":", 2)
                    if len(parts) >= 3:
                        matches.append({"file": parts[0], "line": parts[1], "content": parts[2].strip()})
                return ToolResult(success=True, data={"matches": matches, "method": "ripgrep"})
        except Exception:
            pass  # Fallback to python search

        # Pure Python fallback
        for file in dir_path.rglob("*"):
            if file.is_file() and file.suffix.lower() in [".txt", ".md", ".py", ".json", ".csv", ".js", ".ts"]:
                try:
                    lines = file.read_text(encoding="utf-8", errors="ignore").splitlines()
                    for idx, line in enumerate(lines):
                        if query.lower() in line.lower():
                            matches.append({"file": str(file), "line": idx + 1, "content": line.strip()})
                            if len(matches) >= 30:
                                break
                except Exception:
                    continue
        return ToolResult(success=True, data={"matches": matches, "method": "python"})

# --- COMPRESS FOLDER ---
class CompressFolderArgs(BaseModel):
    directory: str = Field(description="Directory path to compress")
    output_path: str = Field(description="Target zip output file path")

@register_tool
class CompressFolderTool(BaseTool):
    name = "compress_folder"
    description = "Compresses a folder into a ZIP archive file."
    args_schema = CompressFolderArgs
    destructive = False

    async def execute(self, directory: str, output_path: str) -> ToolResult:
        src_dir = Path(directory).resolve()
        out_zip = Path(output_path).resolve()
        if not src_dir.exists():
            return ToolResult(success=False, error=f"Directory not found: {directory}")
        try:
            shutil.make_archive(str(out_zip.with_suffix('')), 'zip', str(src_dir))
            return ToolResult(success=True, data={"archive": str(out_zip)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to compress folder: {str(e)}")

# --- EXTRACT ZIP ---
class ExtractZipArgs(BaseModel):
    path: str = Field(description="ZIP archive file path")
    output_dir: str = Field(description="Target directory to extract files into")

@register_tool
class ExtractZipTool(BaseTool):
    name = "extract_zip"
    description = "Extracts contents of a ZIP archive into a destination directory."
    args_schema = ExtractZipArgs
    destructive = False

    async def execute(self, path: str, output_dir: str) -> ToolResult:
        zip_path = Path(path).resolve()
        out_dir = Path(output_dir).resolve()
        if not zip_path.exists():
            return ToolResult(success=False, error=f"Zip file not found: {path}")
        try:
            with zipfile.ZipFile(str(zip_path), 'r') as zf:
                zf.extractall(str(out_dir))
            return ToolResult(success=True, data={"extracted_to": str(out_dir)})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to extract zip: {str(e)}")
