import base64
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from PIL import Image, ImageGrab

from backend.agent.tool_registry import BaseTool, register_tool
from backend.models.tool import ToolResult
from backend.agent.gemma_client import gemma_client
from backend.ocr.ocr_service import ocr_service

# --- TAKE SCREENSHOT ---
class TakeScreenshotArgs(BaseModel):
    save_path: Optional[str] = Field(default=None, description="Optional path to save screenshot file")

@register_tool
class TakeScreenshotTool(BaseTool):
    name = "take_screenshot"
    description = "Captures a screenshot of the current user screen and saves or returns it for vision processing."
    args_schema = TakeScreenshotArgs
    destructive = False

    async def execute(self, save_path: Optional[str] = None) -> ToolResult:
        try:
            screenshot = ImageGrab.grab()
            out_file = Path(save_path) if save_path else Path.cwd() / "screenshot_temp.png"
            screenshot.save(out_file)
            
            # Base64 string for preview
            with open(out_file, "rb") as f:
                b64_str = base64.b64encode(f.read()).decode("utf-8")

            return ToolResult(
                success=True,
                data={
                    "path": str(out_file.resolve()),
                    "image_base64": b64_str,
                    "width": screenshot.width,
                    "height": screenshot.height
                },
                citations=[str(out_file.resolve())]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Failed to capture screenshot: {str(e)}")

# --- OCR IMAGE ---
class OcrImageArgs(BaseModel):
    path: str = Field(description="Path to image file for OCR text recognition")
    language: str = Field(default="eng", description="Language code e.g. eng, fra, deu")

@register_tool
class OcrImageTool(BaseTool):
    name = "ocr_image"
    description = "Performs Optical Character Recognition (OCR) on an image file to extract printed or handwritten text."
    args_schema = OcrImageArgs
    destructive = False

    async def execute(self, path: str, language: str = "eng") -> ToolResult:
        img_path = Path(path).resolve()
        if not img_path.exists():
            return ToolResult(success=False, error=f"Image file not found: {path}")

        try:
            extracted_text = await ocr_service.extract_text(str(img_path), lang=language)
            return ToolResult(
                success=True,
                data={"path": str(img_path), "text": extracted_text},
                citations=[str(img_path)]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"OCR processing failed: {str(e)}")

# --- ANALYZE IMAGE (GEMMA VISION) ---
class AnalyzeImageArgs(BaseModel):
    path: str = Field(description="Path to image file")
    question: str = Field(default="Describe what is in this image and highlight any errors or issues.", description="Question or analysis prompt for Gemma vision")

@register_tool
class AnalyzeImageTool(BaseTool):
    name = "analyze_image"
    description = "Routes an image directly to Gemma's multimodal vision endpoint to answer questions or analyze visual content."
    args_schema = AnalyzeImageArgs
    destructive = False

    async def execute(self, path: str, question: str = "Describe what is in this image") -> ToolResult:
        img_path = Path(path).resolve()
        if not img_path.exists():
            return ToolResult(success=False, error=f"Image file not found: {path}")

        try:
            image_bytes = img_path.read_bytes()
            analysis = await gemma_client.vision(prompt=question, image_bytes=image_bytes)
            return ToolResult(
                success=True,
                data={"path": str(img_path), "analysis": analysis},
                citations=[str(img_path)]
            )
        except Exception as e:
            return ToolResult(success=False, error=f"Vision analysis failed: {str(e)}")
