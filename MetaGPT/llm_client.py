import os
from typing import Dict, List, Optional
import httpx


class LLMClient:
    def __init__(
        self,
        provider: str = "openai",
        model: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        anthropic_api_key: Optional[str] = None,
        timeout: float = 90.0,
    ) -> None:
        self.provider = provider.lower()
        self.model = model
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self.anthropic_api_key = anthropic_api_key or os.getenv("ANTHROPIC_API_KEY")
        self.timeout = timeout

    async def a_chat(self, messages: List[Dict[str, str]]) -> str:
        if self.provider in {"openai", "openai_compatible", "azure_openai"}:
            return await self._a_chat_openai(messages)
        if self.provider == "anthropic":
            return await self._a_chat_anthropic(messages)
        raise ValueError(f"Unsupported provider: {self.provider}")

    async def _a_chat_openai(self, messages: List[Dict[str, str]]) -> str:
        base = self.base_url or "https://api.openai.com/v1"
        url = f"{base.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
            return data["choices"][0]["message"]["content"].strip()

    async def _a_chat_anthropic(self, messages: List[Dict[str, str]]) -> str:
        # Convert OpenAI-like messages to Anthropic format
        system = ""
        conv: List[Dict[str, str]] = []
        for m in messages:
            role = m.get("role")
            if role == "system":
                system = system + "\n" + m.get("content", "")
            elif role in {"user", "assistant"}:
                conv.append({"role": role, "content": m.get("content", "")})
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.anthropic_api_key or "",
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        # Anthropic expects only user messages with context; we stitch minimal context.
        content = "\n\n".join([f"{m['role']}: {m['content']}" for m in conv])
        payload = {
            "model": self.model or "claude-3-5-sonnet-latest",
            "max_tokens": 2048,
            "system": system.strip() or None,
            "messages": [{"role": "user", "content": content}],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
            # messages[0].content[0].text
            return (data.get("content", [{}])[0].get("text") or "").strip()

