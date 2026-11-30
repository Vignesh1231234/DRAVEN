"""Optional OpenAI-compatible cloud backend.

Respects actual provider quotas and terms. Only active when the user supplies
an API key via DRAVEN_CLOUD_API_KEY. Never bypasses authentication, licensing
or payment requirements.
"""
from __future__ import annotations

import json
import time
from typing import AsyncIterator

import httpx

from ..config import config
from .base import BackendInfo, GenerationChunk, GenerationRequest, InferenceBackend


class CloudBackend(InferenceBackend):
    name = "cloud"

    def info(self) -> BackendInfo:
        available = bool(config.cloud_api_key)
        return BackendInfo(
            name=self.name,
            available=available,
            description=(
                "OpenAI-compatible cloud inference (optional, user-provided API key). "
                "Respects provider quotas and terms."
            ),
            models=[config.cloud_model] if available else [],
        )

    def list_models(self) -> list[str]:
        return [config.cloud_model] if config.cloud_api_key else []

    async def generate(self, req: GenerationRequest) -> AsyncIterator[GenerationChunk]:
        start = time.perf_counter()
        if not config.cloud_api_key:
            yield GenerationChunk(
                backend=self.name,
                done=True,
                unavailable=True,
                error="No cloud API key configured (set DRAVEN_CLOUD_API_KEY).",
                elapsed_ms=(time.perf_counter() - start) * 1000,
            )
            return

        model = req.model if req.model != "auto" else config.cloud_model
        messages = list(req.messages)
        if req.system:
            messages.insert(0, {"role": "system", "content": req.system})
        headers = {
            "Authorization": f"Bearer {config.cloud_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": messages,
            "temperature": req.temperature,
            "top_p": req.top_p,
            "max_tokens": req.max_tokens,
            "stream": True,
        }
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream(
                    "POST", f"{config.cloud_base_url}/chat/completions",
                    json=payload, headers=headers,
                ) as response:
                    response.raise_for_status()
                    n = 0
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                        except json.JSONDecodeError:
                            continue
                        delta = chunk["choices"][0].get("delta", {})
                        piece = delta.get("content") or ""
                        if piece:
                            n += 1
                            yield GenerationChunk(
                                text=piece,
                                model=model,
                                backend=self.name,
                                tokens=n,
                                elapsed_ms=(time.perf_counter() - start) * 1000,
                            )
                    yield GenerationChunk(
                        model=model,
                        backend=self.name,
                        tokens=n,
                        done=True,
                        elapsed_ms=(time.perf_counter() - start) * 1000,
                    )
        except Exception as exc:
            yield GenerationChunk(
                backend=self.name,
                model=model,
                done=True,
                error=f"Cloud request failed: {exc}",
                elapsed_ms=(time.perf_counter() - start) * 1000,
            )
