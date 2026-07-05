import httpx
import json

url = "http://localhost:11434/api/chat"

print("--- Test 1: Sending model='gemma4' ---")
try:
    r1 = httpx.post(url, json={"model": "gemma4", "messages": [{"role": "user", "content": "Hello"}], "stream": False}, timeout=10.0)
    print("Status code:", r1.status_code)
    print("Response text:", r1.text[:200])
except Exception as e:
    print("Error:", e)

print("\n--- Test 2: Sending model='gemma4:latest' ---")
try:
    r2 = httpx.post(url, json={"model": "gemma4:latest", "messages": [{"role": "user", "content": "Hello"}], "stream": False}, timeout=10.0)
    print("Status code:", r2.status_code)
    print("Response text:", r2.text[:200])
except Exception as e:
    print("Error:", e)

print("\n--- Test 3: Sending model='gemma4:latest' WITH tools ---")
tools = [{
    "type": "function",
    "function": {
        "name": "search_files",
        "description": "Search files in workspace",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": []
        }
    }
}]
try:
    r3 = httpx.post(url, json={"model": "gemma4:latest", "messages": [{"role": "user", "content": "Find my resume"}], "tools": tools, "stream": False}, timeout=20.0)
    print("Status code:", r3.status_code)
    print("Response text:", r3.text[:500])
except Exception as e:
    print("Error:", e)
