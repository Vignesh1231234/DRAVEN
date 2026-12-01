<!-- readme-polish:start -->
<p align="center">
  <img src="assets/readme-polish-banner.svg" alt="Animated DRAVEN project banner" width="100%">
</p>
<p align="center">
  <a href="https://github.com/Vignesh1231234/DRAVEN"><img alt="GitHub repo" src="https://img.shields.io/badge/GitHub-Vignesh1231234%2FDRAVEN-181717?style=for-the-badge&logo=github"></a>
  <a href="https://github.com/Vignesh1231234/DRAVEN"><img alt="Default branch" src="https://img.shields.io/badge/branch-main-2ea44f?style=for-the-badge&logo=git&logoColor=white"></a>
  <a href="https://github.com/Vignesh1231234/DRAVEN"><img alt="Top language" src="https://img.shields.io/github/languages/top/Vignesh1231234/DRAVEN?style=for-the-badge"></a>
  <a href="https://github.com/Vignesh1231234/DRAVEN/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/Vignesh1231234/DRAVEN?style=for-the-badge&logo=github"></a>
  <a href="https://github.com/Vignesh1231234/DRAVEN/forks"><img alt="Forks" src="https://img.shields.io/github/forks/Vignesh1231234/DRAVEN?style=for-the-badge&logo=github"></a>
  <a href="https://github.com/Vignesh1231234/DRAVEN/issues"><img alt="Issues" src="https://img.shields.io/github/issues/Vignesh1231234/DRAVEN?style=for-the-badge&logo=github"></a>
  <a href="https://github.com/Vignesh1231234/DRAVEN/commits"><img alt="Last commit" src="https://img.shields.io/github/last-commit/Vignesh1231234/DRAVEN?style=for-the-badge&logo=github"></a>
  <a href="https://github.com/Vignesh1231234/DRAVEN/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/github/license/Vignesh1231234/DRAVEN?style=for-the-badge"></a>
</p>

## 🎬 Project showcase

_No project photos/videos found in this repo yet. Add real screenshots or a short recording here when available._

<!-- readme-polish:end -->

<div align="center">

<img src="docs/assets/banner.svg" alt="DRAVEN — Beyond Intelligence" width="100%" />

# DRAVEN

### **Beyond Intelligence.**

A local-first, open-source artificial intelligence platform built around adaptive reasoning, autonomous execution, real tools, and an interface designed like a piece of cinematic engineering.

<br>

![License: MIT](https://img.shields.io/badge/license-MIT-7c4dff?style=for-the-badge)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)
![React 18](https://img.shields.io/badge/React-18-61dafb?style=for-the-badge&logo=react&logoColor=white)
![Rust](https://img.shields.io/badge/Rust-neural%20core-dea584?style=for-the-badge&logo=rust&logoColor=white)
![C++ 17](https://img.shields.io/badge/C%2B%2B-17-00599c?style=for-the-badge&logo=cplusplus&logoColor=white)

![Privacy: local-first](https://img.shields.io/badge/privacy-local--first-ff3b5c?style=for-the-badge)
![API key: optional](https://img.shields.io/badge/API%20key-optional-2ea043?style=for-the-badge)
![Tests: 13 passing](https://img.shields.io/badge/tests-13%20passing-2ea043?style=for-the-badge)
![Build: verified](https://img.shields.io/badge/build-verified-2ea043?style=for-the-badge)
![PRs welcome](https://img.shields.io/badge/PRs-welcome-7c4dff?style=for-the-badge)

<br>

**[Quick start](#-quick-start) · [Architecture](#-architecture) · [Divisions](#-intelligence-divisions) · [Validation](#-validation) · [Roadmap](#-roadmap)**

</div>

---

## ⚡ What it actually does

> DRAVEN is a working system, not a concept deck. It runs a real GGUF model locally, streams tokens through a cinematic command center, executes sandboxed tools, remembers encrypted context, verifies its own arithmetic, and produces genuine downloadable artifacts.

<div align="center">
<img src="docs/assets/neural-core.svg" alt="DRAVEN runtime state machine" width="100%" />
</div>

<div align="center">
<img src="docs/assets/terminal-demo.svg" alt="DRAVEN command engine demonstration" width="100%" />
</div>

<div align="center">
<img src="docs/assets/status.svg" alt="Implementation status" width="100%" />
</div>

---

## 📊 Status — honest, working foundation

| Area | Status | What actually works |
|---|---|---|
| Python cognitive engine | ✅ Verified | Adaptive routing, 11 divisions, agent loop, tool calling, verification pipeline |
| Local LLM inference | ✅ Verified | Real streaming GGUF via llama.cpp — Qwen2.5-0.5B Q8 CPU measured at ~55 tok/s; Ollama when a daemon exposes models |
| Deterministic core | ✅ Verified | Real math/unit/base/date computation with **explicit refusal** when no model is loaded |
| Persistent memory | ✅ Verified | SQLite + AES-GCM encryption, recall, conversation branching, audit log, checkpoints |
| Tools | ✅ Verified | Calculator, sandboxed files, terminal, Python, web fetch/search, document extraction |
| Artifacts | ✅ Verified | Text, HTML, CSV, JSON, SVG charts, PDF, DOCX, XLSX, project ZIP |
| Deep research | ✅ Verified | Live search + fetch, evidence extraction, citations only for retrieved URLs |
| Application engine | ✅ Verified | Cinematic landing, 3D runtime-state sphere, 10-panel command center |
| C++ inference engine | ✅ Built + tested | int8 quantization, matvec, bounded KV cache, attention, top-p sampling |
| Rust neural core | ✅ Source + tests | Scheduler, routing, sandbox, emergency stop, SSE proxy — full build needs an MSVC linker |
| Model development lab | 🚧 Planned | Dataset prep, LoRA/QLoRA, evaluation designed but not implemented |
| Public benchmarks | 🚧 Not run | Harness exists; no scores claimed until official suites are executed |

> If a capability is unavailable, DRAVEN says so. It never simulates a successful tool call, a nonexistent model or an invented citation.

---

## 🚀 Quick start

<details>
<summary><b>1 · Python cognitive engine</b> (click to expand)</summary>

```powershell
python -m pip install -r requirements.txt
python -m draven.cli status
python -m draven.cli serve          # API at http://127.0.0.1:8777
```

</details>

<details>
<summary><b>2 · Real local inference</b> (click to expand)</summary>

```powershell
# Option A — llama.cpp (verified on this machine)
python -m pip install llama-cpp-python
# place any .gguf file in models/ — DRAVEN loads it automatically

# Option B — Ollama
ollama pull qwen2.5:1.5b
```

Hardware is detected automatically and DRAVEN recommends a model size and quantization. Without a model it still runs — using the honest deterministic computation core.

</details>

<details>
<summary><b>3 · Application engine</b> (click to expand)</summary>

```powershell
cd app
npm install
npm run build
```

Open `http://127.0.0.1:8777` for the built UI, or `npm run dev` on `http://127.0.0.1:5173`.

</details>

<details>
<summary><b>4 · Verify everything</b> (click to expand)</summary>

```powershell
python -m unittest discover -s tests -v
python benchmarks/benchmark.py
cd app; npm run build
cd ../cpp; ctest --test-dir build --output-on-failure
```

Or run `scripts/validate.ps1` to do all of it in one shot.

</details>

---

## 🧠 Architecture

```mermaid
flowchart TD
    UI["React + TypeScript + Three.js<br/>Cinematic Command Center"] -->|SSE /api/chat| API["FastAPI Cognitive Engine"]
    API --> ROUTE["Adaptive Router<br/>complexity + division + hardware"]
    ROUTE --> MEM["Encrypted Memory<br/>SQLite + AES-GCM + Graph"]
    ROUTE --> INFER["Inference Manager"]
    INFER --> LLAMA["llama.cpp<br/>real GGUF streaming"]
    INFER --> OLLAMA["Ollama<br/>optional daemon"]
    INFER --> DET["Deterministic Core<br/>honest fallback"]
    ROUTE --> AGENT["Agent Loop<br/>tools + approvals + budgets"]
    AGENT --> TOOLS["Sandboxed Tools<br/>files · terminal · python · web"]
    AGENT --> VERIFY["Verification<br/>arithmetic + model critique"]
    VERIFY --> UI
    RUST["Rust Neural Core<br/>scheduler · sandbox · emergency stop"] -.proxies.-> API
```

### Five languages, real roles

1. **Rust** — async concurrently-bounded agent scheduler, model routing, sandbox path validation, emergency stop, SSE proxy.
2. **Python** — reasoning orchestration, tools, memory, retrieval, evaluation, research, artifacts.
3. **C++** — int8 quantization, quantized matvec, bounded KV cache, scaled dot-product attention, nucleus sampling; optional llama.cpp FFI.
4. **TypeScript** — real-time SSE client, ten-panel command center, agent/model management, live visualizations.
5. **HTML/CSS** — semantic structure, cinematic motion, holographic surfaces, reduced-motion and low-performance modes.

<details>
<summary><b>Full request lifecycle</b></summary>

```
UI (React/TS)
   │ SSE /api/chat
   ▼
FastAPI server ──► AgentEngine
   │                  ├─ choose_division() → prompt, tools, temperature
   │                  ├─ MemoryStore.recall() → relevant stored context
   │                  ├─ InferenceManager → llama.cpp | Ollama | deterministic
   │                  ├─ tool calls → permission gate → sandboxed execution
   │                  └─ verify() → arithmetic check + optional model critique
   ▼
SSE events: status · token · tool · tool_result · verification · approval · done
```

</details>

---

## 🛰️ Intelligence divisions

`PRIME · TITAN · FORGE · SENTINEL · ORACLE · VISION · PHANTOM · NEXUS · GENESIS · FLASH · CREATOR · ATLAS`

Each division has a distinct system prompt, temperature, tool allowlist and verification policy. Routing uses explicit mention first, then keyword signals. Simple tasks get one fast pass; hard tasks get tools and verification. Multi-agent execution is deliberately avoided unless the task benefits.

<details>
<summary><b>Division matrix</b></summary>

| Division | Specialty | Verification |
|---|---|---|
| PRIME | General-purpose advanced intelligence | yes |
| TITAN | Complex reasoning / scientific problems | yes |
| FORGE | Autonomous software engineering | yes |
| SENTINEL | Defensive cybersecurity | yes |
| ORACLE | Deep research / evidence verification | yes |
| VISION | Image and multimodal intelligence | yes |
| PHANTOM | Authorized computer / browser automation | yes |
| NEXUS | Multi-agent coordination | yes |
| GENESIS | Model development / experimentation | yes |
| FLASH | Ultra-fast responses | no |
| CREATOR | Creative content / design | no |
| ATLAS | Data analysis / mathematical computation | yes |

</details>

---

## 🔐 Security and privacy

- **Local-first:** conversations and memory never leave the machine by default.
- **Encrypted memory:** AES-GCM at rest with a local key, never committed.
- **Sandboxed tools:** workspace-confined paths; traversal rejected in Python *and* Rust.
- **Approval checkpoints:** terminal, Python, file writes and network access require explicit approval.
- **Audit log:** every sensitive action recorded and inspectable from the command center.
- **Honest research:** citations only for URLs actually retrieved.
- **Emergency stop:** exposed by the Rust orchestrator.

---

## 📈 Benchmarks

`benchmarks/benchmark.py` records only measurements taken on the current machine, including backend, hardware and real token throughput. Results are written to `benchmarks/results.json`.

Public suites (SWE-bench, HumanEval, LiveCodeBench, GPQA, MMLU-Pro, MATH, tool-use, factual accuracy, agent reliability, multimodal) are listed as **not run** until their official datasets and harnesses are executed.

**No score is fabricated and no frontier parity is claimed.**

<details>
<summary><b>Measured on the development machine</b></summary>

| Metric | Value |
|---|---|
| Hardware | Ryzen 5 7600X (6C/12T), 31.2 GB RAM, GT 710 2 GB |
| Backend | llama.cpp 0.3.38, CPU |
| Model | Qwen2.5-0.5B-Instruct Q8_0 GGUF |
| Throughput | ~54.5 tokens/s (including model load) |
| Public suites | not run |

</details>

---

## 🗺️ Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md) for implemented, partial and planned work, and [docs/VALIDATION.md](docs/VALIDATION.md) for the verification record.

### Planned, not claimed

- LoRA/QLoRA training with licensed datasets and attribution
- Playwright-backed browser automation with approval checkpoints
- Monaco editor, repository indexing, semantic code search
- vLLM backend where supported
- Official benchmark runs

### Explicitly not promised

- Frontier-model parity without measured evidence
- Unlimited free cloud inference — only actual free tiers, respecting their terms
- Any bypass of authentication, licensing, quotas or payment requirements

---

## 📚 Documentation

- [Installation](docs/INSTALL.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Validation record](docs/VALIDATION.md)

---

## 🤝 Contributing

Contributions that add real functionality, tests, or honest measurements are welcome. Open an issue or pull request — no template-only changes, no fabricated capabilities.

---

<div align="center">

**MIT License** · Model weights retain their own licenses and attribution. DRAVEN does not redistribute them.

### DRAVEN — Beyond Intelligence.

<img src="docs/assets/banner.svg" width="60%" alt="DRAVEN" />

</div>

<!-- readme-detail:start -->
## 🧩 Detailed project map

<table>
  <tr>
    <td width="42%" align="center">
      <img src="assets/readme-polish-banner.svg" alt="Animated DRAVEN project banner" width="100%">
    </td>
    <td width="58%" valign="middle">
      <h3>DRAVEN</h3>
      <p><b>GitHub repo:</b> <a href="https://github.com/Vignesh1231234/DRAVEN">Vignesh1231234/DRAVEN</a><br><b>Default branch:</b> <code>main</code></p>
      <p>This section is generated from <b>real repository contents</b>; no fake screenshots, videos, tests, licenses, or commands are added.</p>
    </td>
  </tr>
</table>

### 🔎 What to inspect first

**README files found**
- `README.md`

**Source / docs / asset directories found**
- `app`
- `docs`
- `tests`
- `scripts`
- `assets`

**Build / project manifests found**
- `pyproject.toml`
- `requirements.txt`
- `Makefile`

**License files found**
- `LICENSE`

### 🎬 Photos, videos, and animation

**Generated animation**
- `assets/readme-polish-banner.svg` — GitHub-safe animated SVG banner, with `prefers-reduced-motion` support.

**Real project photos / videos already in the repo** (4 found)
- `docs/assets/banner.svg`
- `docs/assets/neural-core.svg`
- `docs/assets/status.svg`
- `docs/assets/terminal-demo.svg`

**Rule:** real attached photos/videos are referenced only when present; repos without source media keep a “add real screenshot/recording” note instead of fabricated media.

### 🚀 Review flow

1. Start with this repo's original **README.md** and `docs/`.
2. Inspect the actual source/manifests listed above.
3. Use the repo's own documented install / build / test commands; nothing here invents commands.
4. Check `git diff`, run tests, and review media paths before publishing.

### ✅ Review checklist

- [ ] README stays accurate after adding badges/media/animation
- [ ] No fake screenshots, recordings, CI status, license, or install commands
- [ ] Real photos/videos are committed in-repo and linked with working relative paths
- [ ] Animated SVG is valid XML and respects `prefers-reduced-motion`
- [ ] `git diff --check` is clean
<!-- readme-detail:end -->
