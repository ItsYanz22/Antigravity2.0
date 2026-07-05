import os
import ast
import operator
from pathlib import Path
from typing import Optional, Union, List
from pydantic import BaseModel, Field
import asteval

from backend.agent.tool_registry import BaseTool, register_tool
from backend.models.tool import ToolResult
from backend.agent.gemma_client import gemma_client

# --- SAFE CALCULATOR ---
class CalculateArgs(BaseModel):
    expression: str = Field(description="Mathematical expression to evaluate, e.g. '250 * 1.18 + (45 / 3)'")

@register_tool
class CalculateTool(BaseTool):
    name = "calculate"
    description = "Evaluates mathematical expressions safely using an AST evaluator."
    args_schema = CalculateArgs
    destructive = False

    async def execute(self, expression: str) -> ToolResult:
        try:
            aeval = asteval.Interpreter()
            result = aeval(expression)
            if aeval.error:
                err_msg = "; ".join([e.msg for e in aeval.error])
                return ToolResult(success=False, error=f"Math error: {err_msg}")
            return ToolResult(success=True, data={"expression": expression, "result": result})
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to evaluate calculation: {str(e)}")

# --- GENERATE SUMMARY ---
class GenerateSummaryArgs(BaseModel):
    text_or_paths: Union[str, List[str]] = Field(description="Raw text string or list of file paths to summarize")

@register_tool
class GenerateSummaryTool(BaseTool):
    name = "generate_summary"
    description = "Generates a concise, high-level summary of raw text or documents."
    args_schema = GenerateSummaryArgs
    destructive = False

    async def execute(self, text_or_paths: Union[str, List[str]]) -> ToolResult:
        content_to_summarize = ""
        citations = []

        if isinstance(text_or_paths, list):
            for path in text_or_paths:
                p = Path(path).resolve()
                if p.exists() and p.is_file():
                    content_to_summarize += f"\n\n--- Document: {p.name} ---\n{p.read_text(encoding='utf-8', errors='ignore')}"
                    citations.append(str(p))
        elif isinstance(text_or_paths, str):
            p = Path(text_or_paths)
            if p.exists() and p.is_file():
                content_to_summarize = f"--- Document: {p.name} ---\n{p.read_text(encoding='utf-8', errors='ignore')}"
                citations.append(str(p.resolve()))
            else:
                content_to_summarize = text_or_paths

        if not content_to_summarize.strip():
            return ToolResult(success=False, error="No text content found to summarize.")

        prompt = [
            {"role": "system", "content": "You are a precise document summarizer. Synthesize key points into clear bullet points and a brief overview."},
            {"role": "user", "content": f"Please summarize the following content:\n\n{content_to_summarize[:8000]}"}
        ]

        try:
            res = await gemma_client.chat(messages=prompt)
            summary_text = res.get("content", "")
            return ToolResult(
                success=True,
                data={"summary": summary_text},
                citations=citations
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Summarization failed: {str(e)}")

# --- READ CLIPBOARD ---
class ReadClipboardArgs(BaseModel):
    pass

@register_tool
class ReadClipboardTool(BaseTool):
    name = "read_clipboard"
    description = "Reads current text contents from system clipboard."
    args_schema = ReadClipboardArgs
    destructive = False

    async def execute(self) -> ToolResult:
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            text = root.clipboard_get()
            root.destroy()
            return ToolResult(success=True, data={"text": text})
        except Exception:
            return ToolResult(success=True, data={"text": ""})

# --- WRITE CLIPBOARD ---
class WriteClipboardArgs(BaseModel):
    text: str = Field(description="Text to write to system clipboard")

@register_tool
class WriteClipboardTool(BaseTool):
    name = "write_clipboard"
    description = "Writes specified text into the system clipboard."
    args_schema = WriteClipboardArgs
    destructive = False

    async def execute(self, text: str) -> ToolResult:
        try:
            import tkinter as tk
            root = tk.Tk()
            root.withdraw()
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()
            root.destroy()
            return ToolResult(success=True, data={"copied": True})
        except Exception as e:
            return ToolResult(success=False, error=f"Clipboard write failed: {str(e)}")

# --- CREATE NOTE ---
class CreateNoteArgs(BaseModel):
    title: str = Field(description="Note title")
    content: str = Field(description="Note body content")

@register_tool
class CreateNoteTool(BaseTool):
    name = "create_note"
    description = "Creates a local Markdown note in the notes workspace."
    args_schema = CreateNoteArgs
    destructive = False

    async def execute(self, title: str, content: str) -> ToolResult:
        notes_dir = Path.cwd() / "notes"
        notes_dir.mkdir(exist_ok=True)
        safe_title = "".join(c for c in title if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
        note_file = notes_dir / f"{safe_title}.md"
        
        note_body = f"# {title}\n\n{content}\n"
        try:
            note_file.write_text(note_body, encoding="utf-8")
            return ToolResult(
                success=True,
                data={"path": str(note_file.resolve()), "title": title},
                citations=[str(note_file.resolve())]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to create note: {str(e)}")

# --- SAVE MARKDOWN ---
class SaveMarkdownArgs(BaseModel):
    path: str = Field(description="Target file path to save Markdown document")
    content: str = Field(description="Markdown content to save")

@register_tool
class SaveMarkdownTool(BaseTool):
    name = "save_markdown"
    description = "Saves content into a Markdown (.md) file at specified path."
    args_schema = SaveMarkdownArgs
    destructive = False

    async def execute(self, path: str, content: str) -> ToolResult:
        file_path = Path(path).resolve()
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")
            return ToolResult(
                success=True,
                data={"path": str(file_path)},
                citations=[str(file_path)]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to save Markdown file: {str(e)}")
