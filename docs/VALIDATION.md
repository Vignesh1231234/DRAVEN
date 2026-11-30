# DRAVEN Validation Record

Recorded on the development machine (Windows 11 Pro, Ryzen 5 7600X 6C/12T,
31.2 GB RAM, NVIDIA GT 710 2 GB). Results are not claims about other machines.

## Verified
- **Real local LLM inference**: llama.cpp backend 0.3.38 (CPU wheel) loaded a
  real Qwen2.5-0.5B-Instruct Q8_0 GGUF (379 MB) from `models/`. Generated real
  streamed tokens through `draven.cli chat` and through the `/api/chat` SSE
  endpoint. Verification pipeline ran on the generated answer.
- Measured throughput on this machine: **~54.5 tokens/s** (0.5B Q8, CPU,
  including model load), recorded in `benchmarks/results.json`. No public
  benchmark scores are claimed.
- `python -m unittest discover -s tests` — 13/13 passing.
- `python -m compileall -q draven tests benchmarks` — clean.
- FastAPI smoke test: `/api/health`, `/api/hardware`, `/api/divisions`,
  `/api/backends`, `/api/tools`, `/api/benchmarks`, `/` all HTTP 200;
  `/api/chat` streamed real SSE `status` → `done` events.
- Frontend: `npm run build` succeeded (TypeScript strict + Vite production bundle).
- C++ engine: CMake configure + build with MinGW-w64 succeeded;
  `ctest` self-check passed (quantization round-trip, matvec, KV-cache reuse,
  attention, top-p sampling).
- Deterministic core: real arithmetic, unit conversion and explicit refusal on
  unsupported tasks, verified in unit tests.
- Memory: ciphertext confirmed absent from raw SQLite file; recall and
  deletion verified.

## Environment limitations (honest)
- No usable CUDA compute device (GT 710, 2 GB) — CPU inference only.
- **Application-control policy:** on some Windows machines, native DLLs
  (e.g. `llama.dll`) and newly compiled executables can be blocked (WinError
  4551). DRAVEN no longer crashes: it reports the issue and falls back. Real
  llama.cpp inference is available when the library is allowed, or via the
  self-built `llama-cli`/`llama-completion` backend, or via optional cloud.
- Ollama daemon was present but its manifest catalog did not expose models
  during validation; the llama.cpp backend is the working local path.
- Rust neural core source compiles conceptually; a full build on this machine
  requires Visual Studio Build Tools (MSVC linker), which could not be
  installed without elevation. Unit tests are included for this layer.
- Public benchmark suites were not run; no scores are published.

## Re-run
```powershell
python -m unittest discover -s tests -v
python benchmarks/benchmark.py
cd app; npm run build
cd ../cpp; cmake -S . -B build -G "MinGW Makefiles"; cmake --build build; ctest --test-dir build
```
