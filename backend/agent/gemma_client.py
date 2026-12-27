import json
import base64
import re
import asyncio
import httpx
from typing import AsyncGenerator, Optional, Any
from backend.config.settings import settings

class GemmaClient:
    """Unified client abstracting both Ollama local Gemma 4 and Google AI Studio cloud API."""

    def __init__(self):
        self.provider = self._normalize_provider(settings.gemma_provider)
        self.ollama_url = settings.ollama_base_url.rstrip('/')
        self.ollama_model = settings.ollama_model
        self.google_ai_key = settings.google_ai_api_key
        self.google_ai_model = settings.google_ai_model
        self.offline_mode = settings.offline_mode

    def _normalize_provider(self, provider: str) -> str:
        p = (provider or "ollama").strip().lower()
        if p in ("google_ai_studio", "google", "gemini"):
            return "google_ai"
        return p

    def reload_config(self):
        self.provider = self._normalize_provider(settings.gemma_provider)
        self.ollama_url = settings.ollama_base_url.rstrip('/')
        self.ollama_model = settings.ollama_model
        self.google_ai_key = settings.google_ai_api_key
        self.google_ai_model = settings.google_ai_model
        self.offline_mode = settings.offline_mode

    async def auto_resolve_ollama_model(self) -> str:
        url = f"{self.ollama_url}/api/tags"
        async with httpx.AsyncClient(timeout=5.0) as client:
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    models = [m.get("name", "") for m in resp.json().get("models", [])]
                    if not models:
                        return self.ollama_model
                    if self.ollama_model in models:
                        return self.ollama_model
                    target = self.ollama_model.lower()
                    for m in models:
                        if target in m.lower() or m.lower().startswith(target):
                            self.ollama_model = m
                            settings.ollama_model = m
                            return m
                    return models[0]
            except Exception:
                pass
        return self.ollama_model

    async def check_health(self) -> dict[str, Any]:
        self.reload_config()
        if self.offline_mode or self.provider == "ollama":
            resolved_model = await self.auto_resolve_ollama_model()
            url = f"{self.ollama_url}/api/tags"
            async with httpx.AsyncClient(timeout=5.0) as client:
                try:
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        models = [m.get("name", "") for m in resp.json().get("models", [])]
                        has_model = any(resolved_model.lower() in m.lower() for m in models)
                        if has_model or len(models) > 0:
                            return {"status": "ok", "message": f"Connected to Ollama ({resolved_model})"}
                        else:
                            return {
                                "status": "missing_model",
                                "message": f"Ollama is running at {self.ollama_url}, but '{resolved_model}' isn't pulled yet.",
                                "available_models": models
                            }
                    else:
                        return {"status": "unreachable", "message": f"Ollama returned HTTP {resp.status_code} at {self.ollama_url}"}
                except Exception as e:
                    return {
                        "status": "unreachable",
                        "message": f"Can't reach Ollama at {self.ollama_url} — make sure Ollama application is running."
                    }
        else:
            if not self.google_ai_key:
                return {"status": "missing_key", "message": "Google AI Studio API key is not configured."}
            return {"status": "ok", "message": f"Configured for Google AI Studio ({self.google_ai_model})"}

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        temperature: Optional[float] = None
    ) -> dict[str, Any]:
        self.reload_config()
        temp = temperature if temperature is not None else settings.temperature

        if self.offline_mode or self.provider == "ollama":
            return await self._chat_ollama_with_retry(messages, tools, temp)
        else:
            return await self._chat_google_ai(messages, tools, temp)

    async def _chat_ollama_with_retry(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]],
        temperature: float = 0.2
    ) -> dict[str, Any]:
        target_model = await self.auto_resolve_ollama_model()
        max_retries = 2
        backoff_delays = [1.0, 3.0]
        last_error = ""
        last_status_code = None
        payload_debug = ""

        # Prepare messages with prompt-based tool declarations to avoid CUDA llama-server 500 crash
        formatted_messages = []
        for m in messages:
            formatted_messages.append({"role": m.get("role", "user"), "content": m.get("content", "")})

        if tools:
            tool_signatures = []
            for t in tools:
                fn = t.get("function", {})
                tool_signatures.append(f"- {fn.get('name')}: {fn.get('description')}")
            
            tool_instruction = (
                "\n\nAVAILABLE TOOLS:\n" + "\n".join(tool_signatures) +
                "\n\nTo call a tool, format your line exactly as: Tool Call: tool_name({\"arg\": \"val\"})\n"
                "Example: Tool Call: search_files({\"query\": \"resume\"})"
            )
            
            if formatted_messages and formatted_messages[0]["role"] == "system":
                formatted_messages[0]["content"] += tool_instruction
            else:
                formatted_messages.insert(0, {"role": "system", "content": tool_instruction})

        for attempt in range(max_retries + 1):
            url = f"{self.ollama_url}/api/chat"
            # Omit native 'tools' parameter in payload to prevent Ollama llama-server CUDA crash
            payload = {
                "model": target_model,
                "messages": formatted_messages,
                "stream": False,
                "options": {"temperature": temperature}
            }

            payload_debug = json.dumps(payload, indent=2)

            async with httpx.AsyncClient(timeout=60.0) as client:
                try:
                    resp = await client.post(url, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        msg = data.get("message", {})
                        content = msg.get("content", "")
                        
                        tool_calls = []
                        # Extract tool calls from text
                        if content:
                            extracted_calls = self._extract_text_tool_calls(content)
                            if extracted_calls:
                                tool_calls.extend(extracted_calls)

                        return {
                            "status": "success",
                            "content": content,
                            "tool_calls": tool_calls,
                            "usage": {"total_tokens": data.get("eval_count", 0)}
                        }
                    else:
                        last_status_code = resp.status_code
                        last_error = f"Ollama HTTP {resp.status_code}: {resp.text}"
                        print(f"[Ollama Error] Attempt {attempt+1}/{max_retries+1} HTTP {resp.status_code}")
                except Exception as e:
                    last_error = str(e)
                    print(f"[Ollama Exception] Attempt {attempt+1}/{max_retries+1}: {str(e)}")

            if attempt < max_retries:
                await asyncio.sleep(backoff_delays[attempt])

        return {
            "status": "error",
            "error_type": "connection_failed" if last_status_code is None else f"http_{last_status_code}",
            "content": f"Can't reach or parse Ollama at {self.ollama_url}. {last_error}",
            "tool_calls": [],
            "usage": {"total_tokens": 0},
            "debug_payload": payload_debug,
            "last_error": last_error
        }

    def _extract_text_tool_calls(self, content: str) -> list[dict[str, Any]]:
        calls = []
        pattern_1 = r"Tool Call:\s*(\w+)\((.*?)\)"
        matches_1 = re.findall(pattern_1, content, re.DOTALL)
        for name, args_str in matches_1:
            try:
                args = json.loads(args_str.strip())
            except Exception:
                args = {}
            calls.append({"id": name, "name": name, "arguments": args})

        if not calls:
            pattern_2 = r"\{\s*\"name\"\s*:\s*\"(\w+)\"\s*,\s*\"arguments\"\s*:\s*(\{.*?\})\s*\}"
            matches_2 = re.findall(pattern_2, content, re.DOTALL)
            for name, args_str in matches_2:
                try:
                    args = json.loads(args_str.strip())
                    calls.append({"id": name, "name": name, "arguments": args})
                except Exception:
                    continue

        return calls

    async def chat_stream(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]] = None,
        temperature: Optional[float] = None
    ) -> AsyncGenerator[dict[str, Any], None]:
        self.reload_config()
        temp = temperature if temperature is not None else settings.temperature

        if self.offline_mode or self.provider == "ollama":
            async for item in self._stream_ollama(messages, tools, temp):
                yield item
        else:
            async for item in self._stream_google_ai(messages, tools, temp):
                yield item

    async def vision(
        self,
        prompt: str,
        image_bytes: bytes,
        mime_type: str = "image/png"
    ) -> str:
        self.reload_config()
        b64_image = base64.b64encode(image_bytes).decode("utf-8")
        messages = [{"role": "user", "content": prompt, "images": [b64_image]}]

        if self.offline_mode or self.provider == "ollama":
            res = await self.chat(messages, tools=None)
            return res.get("content", "Vision call completed.")
        else:
            return await self._vision_google_ai(prompt, b64_image, mime_type)

    async def _stream_ollama(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]],
        temperature: float = 0.2
    ) -> AsyncGenerator[dict[str, Any], None]:
        res = await self.chat(messages, tools, temperature)
        if res.get("status") == "error":
            yield {"type": "error", "error": res}
            yield {"type": "done"}
            return

        if res.get("tool_calls"):
            yield {"type": "tool_call", "tool_calls": res["tool_calls"]}
        if res.get("content"):
            yield {"type": "token", "content": res["content"]}
        yield {"type": "done"}

    async def _chat_google_ai(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]],
        temperature: float = 0.2
    ) -> dict[str, Any]:
        if not self.google_ai_key:
            return {
                "status": "error",
                "error_type": "missing_key",
                "content": "Google AI Studio API Key not configured. Please add your key in Agent Settings.",
                "tool_calls": [],
                "usage": {"total_tokens": 0}
            }

        url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.google_ai_key}",
            "Content-Type": "application/json"
        }
        
        formatted_msgs = [{"role": m.get("role", "user"), "content": m.get("content", "")} for m in messages]
        payload = {"model": self.google_ai_model, "messages": formatted_msgs, "temperature": temperature}
        if tools:
            payload["tools"] = tools

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                choice = data["choices"][0]["message"]
                
                tool_calls = []
                if "tool_calls" in choice and choice["tool_calls"]:
                    for tc in choice["tool_calls"]:
                        fn = tc.get("function", {})
                        args = fn.get("arguments", "{}")
                        if isinstance(args, str):
                            try:
                                args = json.loads(args)
                            except Exception:
                                args = {}
                        tool_calls.append({
                            "id": tc.get("id", fn.get("name")),
                            "name": fn.get("name"),
                            "arguments": args
                        })

                return {
                    "status": "success",
                    "content": choice.get("content") or "",
                    "tool_calls": tool_calls,
                    "usage": data.get("usage", {"total_tokens": 0})
                }
            except Exception as e:
                return {
                    "status": "error",
                    "error_type": "cloud_error",
                    "content": f"Google AI Studio Error: {str(e)}",
                    "tool_calls": [],
                    "usage": {"total_tokens": 0}
                }

    async def _stream_google_ai(
        self,
        messages: list[dict[str, Any]],
        tools: Optional[list[dict[str, Any]]],
        temperature: float = 0.2
    ) -> AsyncGenerator[dict[str, Any], None]:
        res = await self._chat_google_ai(messages, tools, temperature)
        if res.get("status") == "error":
            yield {"type": "error", "error": res}
            yield {"type": "done"}
            return

        if res.get("tool_calls"):
            yield {"type": "tool_call", "tool_calls": res["tool_calls"]}
        if res.get("content"):
            yield {"type": "token", "content": res["content"]}
        yield {"type": "done"}

    async def _vision_google_ai(self, prompt: str, b64_image: str, mime_type: str) -> str:
        if not self.google_ai_key:
            return "[Error: Google AI API Key missing for vision call]"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.google_ai_model}:generateContent?key={self.google_ai_key}"
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": b64_image}}
                ]
            }]
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    return "".join(p.get("text", "") for p in parts)
                return "Vision call returned empty result."
            except Exception as e:
                return f"[Vision API Error: {str(e)}]"

gemma_client = GemmaClient()
