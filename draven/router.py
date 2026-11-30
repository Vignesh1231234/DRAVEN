"""Adaptive intelligence router: complexity scoring and model selection."""
from __future__ import annotations

from dataclasses import asdict, dataclass

from .agents.divisions import Division, choose_division
from .hardware import HardwareProfile, detect_hardware
from .inference.manager import InferenceManager


@dataclass
class RouteDecision:
    division: str
    backend: str
    model: str
    complexity: float
    reasoning_budget: int
    use_tools: bool
    verify: bool
    rationale: str

    def to_dict(self) -> dict:
        return asdict(self)


_COMPLEXITY_CUES = (
    "prove", "derive", "why", "compare", "analyze", "design", "architect",
    "debug", "research", "optimize", "evaluate", "strategy", "contradiction",
)


def route(
    text: str,
    manager: InferenceManager,
    hardware: HardwareProfile | None = None,
) -> RouteDecision:
    hw = hardware or detect_hardware()
    div: Division = choose_division(text)
    low = text.lower()
    length_factor = min(len(text) / 2000, 1.0)
    cue_factor = min(sum(c in low for c in _COMPLEXITY_CUES) / 4, 1.0)
    complexity = round(0.15 + 0.45 * length_factor + 0.40 * cue_factor, 3)

    backend = manager.preferred()
    model = backend.list_models()[0] if backend.list_models() else "auto"
    # Adaptive computation: cheap tasks get a single pass; hard tasks get tools
    # and verification. We do not spin up multiple agents unnecessarily.
    use_tools = complexity > 0.35 or div.id in {"forge", "oracle", "atlas", "titan"}
    verify = complexity > 0.5 and div.verification
    budget = 1 if complexity < 0.3 else (2 if complexity < 0.6 else 4)

    rationale = (
        f"division={div.id} by keyword; complexity={complexity} from length/cues; "
        f"backend={backend.name} (available={backend.info().available}); "
        f"hardware recommends {hw.recommended_model_size_b}B {hw.recommended_quant}"
    )
    return RouteDecision(
        division=div.id,
        backend=backend.name,
        model=model,
        complexity=complexity,
        reasoning_budget=budget,
        use_tools=use_tools,
        verify=verify,
        rationale=rationale,
    )
