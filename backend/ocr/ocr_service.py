import os
from pathlib import Path
from PIL import Image
import pytesseract

class OCRService:
    def __init__(self):
        self.easyocr_reader = None

    async def extract_text(self, image_path: str, lang: str = "eng") -> str:
        """
        Extract text using Tesseract OCR primary, fallback to EasyOCR if installed/available.
        """
        img_path = Path(image_path).resolve()
        if not img_path.exists():
            raise FileNotFoundError(f"Image not found at {image_path}")

        # Primary: Tesseract OCR
        try:
            image = Image.open(str(img_path))
            text = pytesseract.image_to_string(image, lang=lang)
            if text.strip():
                return text.strip()
        except Exception:
            pass

        # Secondary fallback: EasyOCR
        try:
            if self.easyocr_reader is None:
                import easyocr
                self.easyocr_reader = easyocr.Reader(['en'], gpu=False)
            results = self.easyocr_reader.readtext(str(img_path), detail=0)
            return "\n".join(results)
        except Exception:
            pass

        return "[OCR extraction attempted, but no text could be parsed from the image]"

ocr_service = OCRService()
