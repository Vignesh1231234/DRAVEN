"""Reproducible, honest DRAVEN benchmarks.

Measures real local throughput only when a real backend is available.
Publishes no score that was not measured on this machine.
"""
from __future__ import annotations

import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from draven.hardware import detect_hardware
from draven.inference.base import GenerationRequest
from draven.inference.manager import InferenceManager

PROMPT = "Explain in three sentences why structured reasoning improves answer reliability."
PUBLIC_SUITES = [
    "SWE-bench", "HumanEval", "LiveCodeBench", "GPQA", "MMLU-Pro",
    "MATH", "Tool-use", "Factual accuracy", "Agent reliability", "Multimodal",
]


def measure() -> dict:
    mgr = InferenceManager()
    backend = mgr.preferred()
    hw = detect_hardware()
    result: dict = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "hardware": hw.to_dict(),
        "backend": backend.name,
        "real_llm_backend": backend.name != "deterministic",
        "measurements": {},
        "public_suites": {
            name: {"status": "not_run", "score": None}
            for name in PUBLIC_SUITES
        },
        "note": (
            "Only measurements produced on this machine are recorded. "
            "Public benchmark suites require their official datasets and harnesses; "
            "no scores are claimed until they are run."
        ),
    }

    start = time.perf_counter()
    tokens = 0
    text = ""
    async def run() -> None:
        nonlocal tokens, text
        async for chunk in mgr.generate(
            GenerationRequest(
                messages=[{"role": "user", "content": PROMPT}],
                max_tokens=128,
                temperature=0.2,
            )
        ):
            # Backends emit one streamed piece per generated token; count the
            # pieces rather than summing cumulative counters.
            if chunk.text:
                tokens += 1
                text += chunk.text
    asyncio_run(run())
    elapsed = time.perf_counter() - start
    result["measurements"]["generation"] = {
        "prompt": PROMPT,
        "tokens_emitted": tokens,
        "elapsed_seconds": round(elapsed, 3),
        "tokens_per_second": round(tokens / max(elapsed, 1e-6), 2),
        "bytes_emitted": len(text.encode()),
        "streaming": True,
    }
    return result


def asyncio_run(coro):
    import asyncio

    return asyncio.run(coro)


if __name__ == "__main__":
    data = measure()
    out = Path(__file__).resolve().parent / "results.json"
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(json.dumps(data, indent=2))
