import fitz
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

def create_sample_pdf():
    pdf_path = Path("sample_data/resume_johndoe.pdf")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    
    doc = fitz.open()
    page = doc.new_page()

    text = """
    JOHN DOE
    Senior AI Systems Architect & Full-Stack Engineer
    Email: john.doe@example.com | Location: San Francisco, CA

    SUMMARY:
    Experienced AI Engineer with 8+ years specializing in distributed machine learning pipelines,
    LLM function calling architectures, local-first vector search, and high-throughput microservices.

    TECHNICAL SKILLS:
    - Languages: Python, TypeScript, Rust, C++
    - AI & ML: PyTorch, Gemma 4, Ollama, FAISS, Sentence-Transformers, OpenCV
    - Backend: FastAPI, SQLAlchemy, PostgreSQL, Redis, gRPC, Docker
    - Frontend: React, Next.js, TailwindCSS, Framer Motion

    EXPERIENCE:
    Principal AI Engineer - Nexus Labs (2023 - Present)
    - Designed on-device agentic tool calling engine using Gemma models.
    - Optimized local RAG retrieval latency by 45% using FAISS index compression.

    Lead Software Engineer - DeepData Inc (2020 - 2023)
    - Built multi-modal image processing pipeline handling 5M+ daily API calls.
    """

    rect = fitz.Rect(50, 50, 550, 800)
    page.insert_textbox(rect, text, fontsize=11, fontname="helv")
    doc.save(str(pdf_path))
    doc.close()
    print(f"Created {pdf_path}")

def create_sample_image():
    img_path = Path("sample_data/system_error_trace.png")
    img_path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGB", (800, 450), color=(24, 24, 27))
    draw = ImageDraw.Draw(img)

    # Draw mock terminal error trace
    draw.rectangle([20, 20, 780, 430], outline=(239, 68, 68), width=2)
    draw.text((40, 40), "SYSTEM CRITICAL ERROR - Gemma Nexus Service", fill=(239, 68, 68))
    draw.text((40, 80), "Traceback (most recent call last):", fill=(244, 244, 245))
    draw.text((40, 110), "  File 'backend/agent/executor.py', line 42, in execute_tool", fill=(161, 161, 170))
    draw.text((40, 140), "    result = await tool.execute(**tool_args)", fill=(161, 161, 170))
    draw.text((40, 170), "  File 'backend/tools/file_tools.py', line 112, in read_pdf", fill=(161, 161, 170))
    draw.text((40, 200), "FileNotFoundError: [Errno 2] No such file or directory: '/tmp/missing_invoice.pdf'", fill=(248, 113, 113))
    draw.text((40, 250), "SUGGESTED ACTION:", fill=(59, 130, 246))
    draw.text((40, 280), "1. Check if file exists at target workspace directory.", fill=(244, 244, 245))
    draw.text((40, 310), "2. Run search_files() tool before passing absolute path.", fill=(244, 244, 245))

    img.save(str(img_path))
    print(f"Created {img_path}")

if __name__ == "__main__":
    create_sample_pdf()
    create_sample_image()
