async def generate_plan(user_request: str) -> str:
    """
    Generates a fast, non-blocking execution plan for the task.
    """
    req_lower = user_request.lower()
    if "resume" in req_lower:
        return "1. Search workspace for resume documents (.pdf/.docx)\n2. Extract document text & career sections\n3. Synthesize summary with grounded file citations"
    elif "screenshot" in req_lower or "error" in req_lower or "image" in req_lower:
        return "1. Locate target screenshot/error trace\n2. Run vision analysis & error trace diagnosis\n3. Provide root cause analysis and resolution steps"
    elif "meeting" in req_lower or "notes" in req_lower:
        return "1. Search workspace for meeting notes (.md/.txt)\n2. Read and aggregate note content\n3. Synthesize multi-file summary with citations"
    else:
        return f"1. Analyze request intent\n2. Execute necessary computer tools\n3. Formulate grounded response"
