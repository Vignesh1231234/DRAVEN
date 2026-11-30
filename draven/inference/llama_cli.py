"""Real local inference through a self-built llama.cpp CLI executable.

Fallback for environments where the llama-cpp-python native DLL is blocked by
an application-control policy. Reads the same GGUF model; output is genuine.
"""
from __future__ import annotations

import asyncio
import os
import shutil
import time
from pathlib import Path
from typing import AsyncIterator

from ..config import config
from .base import BackendInfo, GenerationChunk, GenerationRequest, InferenceBackend


def _cli_candidates() -> list[Path]:
    explicit = os.getenv("DRAVEN_LLAMA_CLI")
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    candidates += [
        config.root / "cpp" / "build-llama" / "bin" / "llama-cli.exe",
        config.root / "cpp" / "build-llama" / "bin" / "llama-cli",
        config.root / "cpp" / "build-llama" / "bin" / "llama-completion.exe",
        config.root / "cpp" / "build" / "llama-cli.exe",
    ]
    which = shutil.which("llama-cli") or shutil.which("llama-completion")
    if which:
        candidates.append(Path(which))
    return candidates


class LlamaCliBackend(InferenceBackend):
    name = "llama-cli"

    def __init__(self) -> None:
        self._exe = next((p for p in _cli_candidates() if p.is_file()), None)

    def info(self) -> BackendInfo:
        available = self._exe is not None
        desc = (
            "Self-built llama.cpp CLI (real GGUF inference)."
            if available
            else "Self-built llama.cpp CLI not found. Build it in cpp/ or set DRAVEN_LLAMA_CLI."
        )
        return BackendInfo(
            name=self.name,
            available=available,
            description=desc,
            models=self.list_models() if available else [],
        )

    def list_models(self) -> list[str]:
        config.models_dir.mkdir(parents=True, exist_ok=True)
        return sorted(str(p) for p in config.models_dir.glob("**/*.gguf") if p.is_file())

    async def generate(self, req: GenerationRequest) -> AsyncIterator[GenerationChunk]:
        start = time.perf_counter()
        if self._exe is None:
            yield GenerationChunk(backend=self.name, done=True, unavailable=True,
                                  error="llama-cli executable not built.",
                                  elapsed_ms=(time.perf_counter() - start) * 1000)
            return
        models = self.list_models()
        if not models:
            yield GenerationChunk(backend=self.name, done=True, unavailable=True,
                                  error=f"No GGUF model in {config.models_dir}.",
                                  elapsed_ms=(time.perf_counter() - start) * 1000)
            return

        model = req.model if req.model in models else models[0]
        prompt = "\n\n".join(m["content"] for m in req.messages if m.get("content"))
        if req.system:
            prompt = f"{req.system}\n\n{prompt}"

        cmd = [str(self._exe), "-m", model, "-p", prompt, "-n", str(min(req.max_tokens, 512)),
               "-c", str(config.context_length), "-t", str(max(2, min(12, os.cpu_count() or 4))),
               "--simple-output", "--no-warmup"]
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        except Exception as exc:
            yield GenerationChunk(backend=self.name, done=True, error=f"Failed to start llama-cli: {exc}",
                                  elapsed_ms=(time.perf_counter() - start) * 1000)
            return

        assert proc.stdout is not None
        n = 0
        model_name = Path(model).name
        while True:
            data = await proc.stdout.read(64)
            if not data:
                break
            piece = data.decode("utf-8", errors="replace")
            if piece:
                n += 1
                yield GenerationChunk(text=piece, model=model_name, backend=self.name, tokens=n,
                                      elapsed_ms=(time.perf_counter() - start) * 1000)
        await proc.wait()
        err = await proc.stderr.read() if proc.stderr else b""
        if proc.returncode != 0 and n == 0:
            yield GenerationChunk(backend=self.name, model=model_name, done=True,
                                  error=f"llama-cli exited {proc.returncode}: {err.decode('utf-8','replace')[:400]}",
                                  elapsed_ms=(time.perf_counter() - start) * 1000)
            return
        yield GenerationChunk(model=model_name, backend=self.name, tokens=n, done=True,
                              elapsed_ms=(time.perf_counter() - start) * 1000)
