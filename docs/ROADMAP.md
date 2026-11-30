# DRAVEN Roadmap — status truthfully recorded

## Implemented and verified
- Python cognitive engine with adaptive routing and 11 configured divisions
- Real streaming inference via Ollama; optional llama.cpp GGUF backend
- Honest deterministic computation core (no fabricated language output)
- Permission-gated tools: calculator, files, terminal, Python, web, documents
- AES-GCM encrypted SQLite memory, recall, sessions, conversation branching, audit, checkpoints
- Verification pipeline with real arithmetic re-checking and model critique
- Evidence-first research with citations only for retrieved URLs
- Artifact engine: text, HTML, CSV, JSON, SVG, PDF, DOCX, XLSX, ZIP
- Sandboxed code workspace with real file browse / read / write
- React/TypeScript/Three.js command center, cinematic landing, runtime-state sphere
- Rust orchestration source with unit tests (scheduler, routing, sandbox)
- C++ tensor/KV/attention/sampling engine with self-check
- Reproducible benchmark harness that publishes only measured results

## Partially implemented
- Speculative decoding — design only, no backend hook yet
- Prompt caching — recomputation avoidance exists in llama.cpp backend; explicit cache not exposed
- Browser automation — tool interface exists; Playwright integration not wired
- Desktop automation — not implemented
- Fine-tuning lab — no training pipeline yet
- Vector database — token-overlap recall implemented; embeddings not wired

## Planned (not claimed)
- LoRA/QLoRA training with licensed datasets and attribution
- Preference optimization and reproducible evaluation suites
- Monaco editor, repository indexing, semantic code search, live preview
- Playwright-backed PHANTOM workflows with approval checkpoints
- vLLM backend where supported
- Distributed multi-agent collaboration with budget enforcement
- Official benchmark runs (SWE-bench, HumanEval, LiveCodeBench, GPQA, MMLU-Pro, MATH)

## Explicitly not promised
- Frontier-model parity without measured evidence
- Unlimited free cloud inference (only actual free tiers, respecting their terms)
- Any bypass of authentication, licensing, quotas or payment requirements
