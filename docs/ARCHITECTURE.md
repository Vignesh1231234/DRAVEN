# DRAVEN Architecture

## Design principles
1. **Honesty over theater** — unavailable capabilities are reported, never simulated.
2. **Local-first** — no mandatory subscription, API key, message cap or token quota.
3. **Adaptive computation** — simple tasks take one pass; hard tasks get tools and verification.
4. **Modularity** — every backend and tool is replaceable.
5. **Verified output** — arithmetic is re-checked; a second model critique runs when available.

## Request lifecycle

```
UI (React/TS)
   │ SSE /api/chat
   ▼
FastAPI server ──► AgentEngine
   │                  │
   │                  ├─ choose_division() → system prompt, tools, temperature
   │                  ├─ MemoryStore.recall() → relevant stored context
   │                  ├─ InferenceManager → llama.cpp | Ollama | deterministic
   │                  ├─ tool calls → permission gate → sandboxed execution
   │                  └─ verify() → arithmetic check + optional model critique
   ▼
SSE events: status · token · tool · tool_result · verification · approval · done
```

The Rust neural core can sit in front of the Python engine as a streaming
orchestrator with a bounded async scheduler, routing and emergency stop.

## Backends

| Backend | Availability | Behavior when absent |
|---|---|---|
| llama.cpp | `llama-cpp-python` + GGUF model | reports unavailable |
| Ollama | running daemon with pulled model | reports unavailable |
| Deterministic core | always | answers only verifiable computation; states limits |

## Data model
- `messages`: encrypted conversation turns keyed by session.
- `memories`: encrypted long-term/project facts with kind, scope, tags, importance.
- `audit`: every sensitive action with approval flag.
- `checkpoints`: encrypted snapshots for rollback.
- `knowledge_graph.json`: entities and relations (NetworkX).

## Security boundaries
- Filesystem tools resolve paths against `DRAVEN_WORKSPACE`; traversal is rejected.
- Terminal and Python tools require explicit approval and have hard timeouts.
- Network tools require `network.read` approval.
- Rust sandbox independently rejects absolute paths and `..` components.
- Memory encryption key is local with restricted permissions and never committed.
