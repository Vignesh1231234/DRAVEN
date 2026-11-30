"""Real hardware and backend detection. No fabricated capabilities."""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from typing import Any

import psutil


@dataclass
class HardwareProfile:
    os_name: str
    cpu: str
    physical_cores: int
    logical_cores: int
    ram_gb: float
    free_ram_gb: float
    gpu_name: str | None
    gpu_vram_gb: float | None
    cuda_available: bool
    ollama_available: bool
    llama_cpp_available: bool
    recommended_model_size_b: float
    recommended_quant: str
    recommended_threads: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _nvidia_smi() -> tuple[str | None, float | None, bool]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None, None, False
    try:
        out = subprocess.run(
            [exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=8,
        )
        if out.returncode != 0 or not out.stdout.strip():
            return None, None, False
        parts = [ln.strip() for ln in out.stdout.strip().splitlines() if ln.strip()]
        name = parts[0].split(",")[0].strip()
        vram = 0.0
        if "," in parts[0]:
            try:
                vram = round(float(parts[0].split(",")[1].strip()) / 1024, 2)
            except ValueError:
                vram = None
        return name, vram, True
    except Exception:
        return None, None, False


def _ollama_present() -> bool:
    if shutil.which("ollama"):
        return True
    # Detect a running Ollama daemon even if the CLI is not on PATH.
    import urllib.request

    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def detect_hardware() -> HardwareProfile:
    import platform

    mem = psutil.virtual_memory()
    cuda_name, vram, cuda = _nvidia_smi()
    try:
        llama_cpp = bool(
            __import__("importlib.util", fromlist=["find_spec"]).find_spec("llama_cpp")
        )
    except Exception:
        llama_cpp = False

    ram_gb = round(mem.total / (1024**3), 2)
    free_gb = round(mem.available / (1024**3), 2)
    phys = psutil.cpu_count(logical=False) or 4
    logical = psutil.cpu_count(logical=True) or phys

    # Hardware-aware recommendation. VRAM dominates when usable (>=6 GB),
    # otherwise system RAM. Deliberately conservative.
    budget = vram if (cuda and vram and vram >= 6) else free_gb
    if budget >= 48:
        size, quant = 32.0, "Q4_K_M"
    elif budget >= 24:
        size, quant = 14.0, "Q4_K_M"
    elif budget >= 12:
        size, quant = 7.0, "Q4_K_M"
    elif budget >= 6:
        size, quant = 7.0, "Q4_K_S"
    elif budget >= 3:
        size, quant = 3.0, "Q4_K_M"
    else:
        size, quant = 1.5, "Q4_K_M"
    # Keep threads below logical count to avoid context switching overhead.
    threads = max(2, min(logical - 1, 12))

    return HardwareProfile(
        os_name=platform.platform(),
        cpu=platform.processor() or platform.machine(),
        physical_cores=phys,
        logical_cores=logical,
        ram_gb=ram_gb,
        free_ram_gb=free_gb,
        gpu_name=cuda_name,
        gpu_vram_gb=vram,
        cuda_available=cuda,
        ollama_available=_ollama_present(),
        llama_cpp_available=llama_cpp,
        recommended_model_size_b=size,
        recommended_quant=quant,
        recommended_threads=threads,
    )


if __name__ == "__main__":
    print(json.dumps(detect_hardware().to_dict(), indent=2))
