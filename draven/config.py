"""Configuration for DRAVEN. Local-first: everything defaults to on-disk paths."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


@dataclass
class Config:
    root: Path = field(default_factory=_project_root)

    # Data / memory
    @property
    def data_dir(self) -> Path:
        return Path(os.getenv("DRAVEN_DATA", str(self.root / "data")))

    @property
    def db_path(self) -> Path:
        return self.data_dir / "draven.sqlite3"

    @property
    def key_path(self) -> Path:
        return self.data_dir / "memory.key"

    @property
    def graph_path(self) -> Path:
        return self.data_dir / "knowledge_graph.json"

    @property
    def workspace(self) -> Path:
        """Only files under this path may be touched by filesystem tools."""
        return Path(os.getenv("DRAVEN_WORKSPACE", str(self.root / "workspace")))

    @property
    def models_dir(self) -> Path:
        return Path(os.getenv("DRAVEN_MODELS", str(self.root / "models")))

    @property
    def artifacts_dir(self) -> Path:
        return self.data_dir / "artifacts"

    # Server
    @property
    def host(self) -> str:
        return os.getenv("DRAVEN_HOST", "127.0.0.1")

    @property
    def port(self) -> int:
        return int(os.getenv("DRAVEN_PORT", "8777"))

    # Inference
    @property
    def context_length(self) -> int:
        return int(os.getenv("DRAVEN_CTX", "4096"))

    @property
    def default_model(self) -> str:
        return os.getenv("DRAVEN_MODEL", "auto")

    @property
    def ollama_url(self) -> str:
        return os.getenv("DRAVEN_OLLAMA_URL", "http://127.0.0.1:11434")

    @property
    def cloud_base_url(self) -> str:
        return os.getenv("DRAVEN_CLOUD_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")

    @property
    def cloud_api_key(self) -> str:
        return os.getenv("DRAVEN_CLOUD_API_KEY", "")

    @property
    def cloud_model(self) -> str:
        return os.getenv("DRAVEN_CLOUD_MODEL", "llama-3.1-8b-instant")

    @property
    def max_tool_rounds(self) -> int:
        return int(os.getenv("DRAVEN_MAX_TOOL_ROUNDS", "8"))

    @property
    def require_approval(self) -> bool:
        return os.getenv("DRAVEN_REQUIRE_APPROVAL", "1") != "0"

    def ensure_dirs(self) -> None:
        for p in (
            self.data_dir,
            self.workspace,
            self.models_dir,
            self.artifacts_dir,
        ):
            p.mkdir(parents=True, exist_ok=True)


config = Config()
