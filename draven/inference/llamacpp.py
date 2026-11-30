"""Real local inference through llama.cpp (llama-cpp-python bindings).

Runs GGUF models on CPU or CUDA/GPU backends if the compiled binding supports
it. If the binding is absent, ``info().available`` is False and the manager
falls back to another real backend. No output is ever synthesized here.
"""
from __future__ import annotations

import asyncio
import time
from importlib.util import find_spec
from pathlib import Path
from typing import AsyncIterator

from ..config import config
from .base import BackendInfo, GenerationChunk, GenerationRequest, InferenceBackend


class LlamaCppBackend(InferenceBackend):
    name = "llama.cpp"

    def __init__(self) -> None:
        self._llama = None
        self._model_path: str | None = None
        self._Llama = None
        self._error: str | None = None
        self._available = False
        if find_spec("llama_cpp") is not None:
            try:
                from llama_cpp import Llama  # type: ignore

                self._Llama = Llama
                self._available = True
            except Exception as exc:
                # Import can fail when the native DLL is blocked by an OS
                # application-control policy. Report it instead of crashing.
                self._error = str(exc)

    def info(self) -> BackendInfo:
        desc = "Local GGUF inference via llama-cpp-python (CPU / optional GPU)."
        if self._error:
            desc += f" Unavailable: {self._error[:160]}"
        return BackendInfo(
            name=self.name,
            available=self._available,
            description=desc,
            models=self.list_models(),
        )

    def list_models(self) -> list[str]:
        config.models_dir.mkdir(parents=True, exist_ok=True)
        return sorted(
            str(p) for p in config.models_dir.glob("**/*.gguf") if p.is_file()
        )

    def _load(self, model: str) -> tuple[object | None, str | None]:
        if not self._available or self._Llama is None:
            return None, None

        candidates: list[Path] = []
        if model and Path(model).is_file():
            candidates.append(Path(model))
        if model and model != "auto":
            candidates.append(config.models_dir / model)
        for p in self.list_models():
            candidates.append(Path(p))
        if not candidates:
            return None, None

        path = next((p for p in candidates if p.is_file()), None)
        if path is None:
            return None, None
        if self._model_path == str(path) and self._llama is not None:
            return self._llama, str(path)

        if self._llama is not None:
            try:
                self._llama.__del__()
            except Exception:
                pass
            self._llama = None

        self._llama = self._Llama(
            model_path=str(path),
            n_ctx=config.context_length,
            n_threads=max(2, min(12, __import__("os").cpu_count() or 4)),
            verbose=False,
        )
        self._model_path = str(path)
        return self._llama, str(path)

    async def generate(self, req: GenerationRequest) -> AsyncIterator[GenerationChunk]:
        start = time.perf_counter()
        llm, path = await asyncio.to_thread(self._load, req.model)
        if llm is None:
            yield GenerationChunk(
                backend=self.name,
                model=req.model,
                done=True,
                unavailable=True,
                error=(
                    "llama-cpp-python is not installed or no GGUF model is present "
                    f"in {config.models_dir}. Install a model to enable real local inference."
                ),
                elapsed_ms=(time.perf_counter() - start) * 1000,
            )
            return

        messages = list(req.messages)
        if req.system:
            messages.insert(0, {"role": "system", "content": req.system})
        try:
            stream = await asyncio.to_thread(
                llm.create_chat_completion,
                messages=messages,
                temperature=req.temperature,
                top_p=req.top_p,
                max_tokens=req.max_tokens,
                stop=req.stop or None,
                stream=True,
            )
            n = 0
            text = ""
            for part in stream:
                delta = part["choices"][0].get("delta", {})
                piece = delta.get("content") or ""
                if not piece:
                    continue
                n += 1
                text += piece
                yield GenerationChunk(
                    text=piece,
                    model=Path(path).name if path else req.model,
                    backend=self.name,
                    tokens=n,
                    elapsed_ms=(time.perf_counter() - start) * 1000,
                )
            yield GenerationChunk(
                model=Path(path).name if path else req.model,
                backend=self.name,
                tokens=n,
                elapsed_ms=(time.perf_counter() - start) * 1000,
                done=True,
            )
        except Exception as exc:  # real failure, reported honestly
            yield GenerationChunk(
                backend=self.name,
                model=req.model,
                error=f"llama.cpp inference failed: {exc}",
                done=True,
                elapsed_ms=(time.perf_counter() - start) * 1000,
            )
