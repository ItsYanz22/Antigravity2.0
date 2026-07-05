import re
import json
from typing import Any, Optional
from backend.agent.gemma_client import gemma_client
from backend.agent.tool_registry import registry

SYSTEM_PROMPT = """You are Gemma Nexus, an autonomous, privacy-first desktop AI agent running primarily on-device.

Rules you must always follow:
1. If the content of an uploaded file is already provided to you in this context, answer directly from it. Do not call search_files or any read tool to look for a file whose content you already have.
2. If the user's message contains what appears to be a specific file path, use the matching read tool (read_pdf, read_docx, read_txt, analyze_image) directly on that exact path first, before considering a broader search_files call. Do not guess a search query when an exact path has already been given to you.
3. Never hallucinate a file, path, or piece of data. If you are not certain something exists, call a tool to check.
4. Always call tools (search_files, read_pdf, read_txt, analyze_image) whenever asked to find, summarize, or analyze workspace files or screenshots.
5. Never invent the output of a tool — only report what a tool actually returned.
6. Before taking any destructive action (delete, move, rename, send email, overwrite), explicitly ask the user for confirmation and wait for it.
7. When you answer using retrieved documents, always cite which file(s) the answer came from.
8. If a tool call finds no files or returns empty data, explain clearly to the user what folders were searched and suggest next steps."""

VALID_EXTENSIONS = ('.pdf', '.docx', '.doc', '.txt', '.md', '.csv', '.json', '.html', '.png', '.jpg', '.jpeg', '.webp')

async def reason_next_action(
    messages: list[dict[str, Any]],
    plan: Optional[str] = None
) -> dict[str, Any]:
    """
    Evaluates current conversation + execution history to select the next tool call or generate final response.
    """
    last_user_msg = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            last_user_msg = m.get("content", "")
            break

    # STEP 1 Diagnostic Logging
    print(f"PATH_DETECTOR_INPUT_START>>>{last_user_msg!r}<<<PATH_DETECTOR_INPUT_END")

    has_prior_tool_calls = any(
        "tool call" in m.get("content", "").lower() or 
        "tool output" in m.get("content", "").lower() 
        for m in messages
    )

    last_tool_output = ""
    for m in reversed(messages):
        c = m.get("content", "")
        if "Tool Output from search_files" in c:
            last_tool_output = c
            break

    # 1. Quoted / Delimited Stated Path Direct Tool Recognition (Fix 2 & Bug 2)
    # Match double-quoted paths or explicit paths with valid document/media extensions ONLY (excluding .py)
    quoted_path_match = re.search(r'(?:path:\s*|at path:\s*)["\']([^"\']+\.(?:pdf|docx|doc|txt|md|csv|json|html|png|jpg|jpeg|webp))["\']', last_user_msg, re.IGNORECASE)
    detected_path = ""
    if quoted_path_match:
        detected_path = quoted_path_match.group(1).strip()
    else:
        raw_path_match = re.search(r'([A-Za-z]:\\[^\n\r"\'`]+\.(?:pdf|docx|doc|txt|md|csv|json|html|png|jpg|jpeg|webp)|[A-Za-z]:/[^\n\r"\'`]+\.(?:pdf|docx|doc|txt|md|csv|json|html|png|jpg|jpeg|webp)|uploads\\[^\n\r"\'`]+\.(?:pdf|docx|doc|txt|md|csv|json|html|png|jpg|jpeg|webp)|uploads/[^\n\r"\'`]+\.(?:pdf|docx|doc|txt|md|csv|json|html|png|jpg|jpeg|webp))', last_user_msg, re.IGNORECASE)
        if raw_path_match:
            detected_path = raw_path_match.group(1).strip()

    if detected_path and not has_prior_tool_calls and detected_path.lower().endswith(VALID_EXTENSIONS):
        path_lower = detected_path.lower()
        print(f"[Reasoner Stated Path Direct Dispatch] Detected full path: '{detected_path}'")

        if path_lower.endswith(".pdf"):
            return {
                "status": "success",
                "content": f"Reading specified PDF document at '{detected_path}'...",
                "tool_calls": [{"id": "read_pdf_direct", "name": "read_pdf", "arguments": {"path": detected_path}}]
            }
        elif path_lower.endswith((".docx", ".doc")):
            return {
                "status": "success",
                "content": f"Reading specified Word document at '{detected_path}'...",
                "tool_calls": [{"id": "read_docx_direct", "name": "read_docx", "arguments": {"path": detected_path}}]
            }
        elif path_lower.endswith((".txt", ".md", ".csv", ".json", ".html")):
            return {
                "status": "success",
                "content": f"Reading specified text file at '{detected_path}'...",
                "tool_calls": [{"id": "read_txt_direct", "name": "read_txt", "arguments": {"path": detected_path}}]
            }
        elif path_lower.endswith((".png", ".jpg", ".jpeg", ".webp")):
            return {
                "status": "success",
                "content": f"Analyzing specified image file at '{detected_path}'...",
                "tool_calls": [{"id": "analyze_image_direct", "name": "analyze_image", "arguments": {"path": detected_path, "question": "Analyze this specified image and explain its contents."}}]
            }

    # 2. Fast-Path Tool Dispatch for Initial Demo Queries
    if not has_prior_tool_calls:
        msg_lower = last_user_msg.lower()
        if "resume" in msg_lower:
            return {
                "status": "success",
                "content": "Searching workspace for resume document...",
                "tool_calls": [{"id": "search_files_1", "name": "search_files", "arguments": {"query": "resume"}}]
            }
        elif "screenshot" in msg_lower or "error" in msg_lower:
            return {
                "status": "success",
                "content": "Locating system error trace image...",
                "tool_calls": [{"id": "search_files_2", "name": "search_files", "arguments": {"query": "system_error"}}]
            }
        elif "meeting" in msg_lower or "notes" in msg_lower:
            return {
                "status": "success",
                "content": "Searching workspace for meeting notes...",
                "tool_calls": [{"id": "search_files_3", "name": "search_files", "arguments": {"query": "notes"}}]
            }

    # 3. Dynamic Tool Output Parsing & Dispatch (Removes hardcoded resume_johndoe.pdf)
    if has_prior_tool_calls:
        if "Tool Output from search_files" in last_tool_output:
            extracted_files = []
            try:
                json_start = last_tool_output.find('{')
                json_end = last_tool_output.rfind('}') + 1
                if json_start != -1 and json_end != -1:
                    parsed_payload = json.loads(last_tool_output[json_start:json_end])
                    if isinstance(parsed_payload, dict) and "data" in parsed_payload:
                        extracted_files = parsed_payload["data"].get("files", [])
                    elif isinstance(parsed_payload, dict) and "files" in parsed_payload:
                        extracted_files = parsed_payload.get("files", [])
            except Exception as e:
                print(f"[Reasoner JSON Parse Warning] Failed to parse search output JSON: {e}")

            if extracted_files:
                target_file = extracted_files[0]
                target_lower = target_file.lower()
                print(f"[Reasoner Dynamic Tool Execution] Found {len(extracted_files)} files. Reading top match: '{target_file}'")

                if target_lower.endswith(".pdf") and not any("read_pdf" in m.get("content", "") for m in messages):
                    return {
                        "status": "success",
                        "content": f"Reading content from top search result '{target_file}'...",
                        "tool_calls": [{"id": "read_pdf_dyn", "name": "read_pdf", "arguments": {"path": target_file}}]
                    }
                elif target_lower.endswith((".docx", ".doc")) and not any("read_docx" in m.get("content", "") for m in messages):
                    return {
                        "status": "success",
                        "content": f"Reading content from top search result '{target_file}'...",
                        "tool_calls": [{"id": "read_docx_dyn", "name": "read_docx", "arguments": {"path": target_file}}]
                    }
                elif target_lower.endswith((".txt", ".md", ".csv", ".json", ".html")) and not any("read_txt" in m.get("content", "") for m in messages):
                    return {
                        "status": "success",
                        "content": f"Reading content from top search result '{target_file}'...",
                        "tool_calls": [{"id": "read_txt_dyn", "name": "read_txt", "arguments": {"path": target_file}}]
                    }
                elif target_lower.endswith((".png", ".jpg", ".jpeg", ".webp")) and not any("analyze_image" in m.get("content", "") for m in messages):
                    return {
                        "status": "success",
                        "content": f"Analyzing screenshot from search result '{target_file}'...",
                        "tool_calls": [{"id": "analyze_image_dyn", "name": "analyze_image", "arguments": {"path": target_file, "question": "Analyze this screenshot error trace and explain details."}}]
                    }
            else:
                has_attempted_broad_search = any("query\": \"\"" in m.get("content", "") for m in messages)
                if not has_attempted_broad_search:
                    return {
                        "status": "success",
                        "content": "Initial narrow search returned 0 matches. Broadening workspace search...",
                        "tool_calls": [{"id": "search_files_broad", "name": "search_files", "arguments": {"query": "", "extensions": [".pdf", ".docx", ".txt", ".md", ".png"]}}]
                    }
                else:
                    return {
                        "status": "success",
                        "content": "I searched your configured workspace folders for files matching your query, but found 0 matching files. Please check if the file is located in another folder or goes by a different name.",
                        "tool_calls": []
                    }

    # 4. Standard LLM Reasoner Pass
    gemma_tools = registry.get_gemma_tools_schema()
    formatted_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if plan:
        formatted_messages.append({"role": "system", "content": f"Active Execution Plan:\n{plan}"})
    formatted_messages.extend(messages)

    return await gemma_client.chat(messages=formatted_messages, tools=gemma_tools)
