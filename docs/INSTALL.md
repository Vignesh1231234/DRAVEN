# DRAVEN Installation

## Supported platforms
Windows 11, Linux, macOS (where Python, Node and optional toolchains are available).

## Core (required)
```bash
python -m pip install -r requirements.txt
python -m draven.cli status
```

## Optional: real local LLM inference

### Ollama
Install and start Ollama, pull a model, then DRAVEN detects it via
`GET /api/tags`. No configuration is needed.

```bash
ollama pull qwen2.5:1.5b
```

If the Ollama CLI is not on PATH but the daemon is running, DRAVEN still
connects to `http://127.0.0.1:11434`. Override with `DRAVEN_OLLAMA_URL`.

### llama.cpp
Install `llama-cpp-python` and place at least one `.gguf` file in `models/`.
DRAVEN loads the first available model and streams real tokens.

> On machines without a C/C++ toolchain, pip may fail to build
> `llama-cpp-python`. Ollama is the simpler path in that case.

## Frontend
```bash
cd app
npm install
npm run build
```
The built UI is served by the Python API at `http://127.0.0.1:8777`.
For development: `npm run dev` and use the Vite proxy to the API.

> Note: on systems where native Rollup binaries are blocked by policy,
> `app/package.json` overrides Rollup with `@rollup/wasm-node`.

## Rust neural core (optional)
```bash
cd rust
cargo test
cargo run --release
```
Listens on `127.0.0.1:8788` and proxies `/api/chat` to the Python engine.
Set `DRAVEN_PYTHON_URL` if the Python server is elsewhere.

## C++ inference engine (optional)
```bash
cd cpp
cmake -S . -B build
cmake --build build
ctest --test-dir build --output-on-failure
```
To enable real token generation via llama.cpp:
```bash
cmake -S . -B build -DDRAVEN_WITH_LLAMA=ON -DLLAMA_CPP_DIR=/path/to/llama.cpp
```

## Environment variables
| Variable | Default | Purpose |
|---|---|---|
| `DRAVEN_DATA` | `./data` | Encrypted memory / artifacts directory |
| `DRAVEN_WORKSPACE` | `./workspace` | Sandbox root for file and terminal tools |
| `DRAVEN_MODELS` | `./models` | GGUF model directory |
| `DRAVEN_HOST` | `127.0.0.1` | API bind host |
| `DRAVEN_PORT` | `8777` | API port |
| `DRAVEN_CTX` | `4096` | Context length |
| `DRAVEN_MODEL` | `auto` | Preferred model |
| `DRAVEN_OLLAMA_URL` | `http://127.0.0.1:11434` | Ollama endpoint |
| `DRAVEN_REQUIRE_APPROVAL` | `1` | Require approval for sensitive tools |
| `DRAVEN_PYTHON_URL` | `http://127.0.0.1:8777` | Rust → Python upstream |
