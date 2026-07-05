import httpx
import json

try:
    r = httpx.get("http://localhost:11434/api/tags", timeout=3.0)
    print("Ollama API Status:", r.status_code)
    print("Downloaded Models:", json.dumps(r.json(), indent=2))
except Exception as e:
    print("Ollama Connection Exception:", str(e))
