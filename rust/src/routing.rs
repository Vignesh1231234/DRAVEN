//! Adaptive model/task routing. Pure logic, unit-tested below.
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RouteDecision {
    pub division: String,
    pub complexity: f32,
    pub use_tools: bool,
    pub verify: bool,
    pub reasoning_budget: u8,
    pub rationale: String,
}

const CUES: &[&str] = &[
    "prove", "derive", "why", "compare", "analyze", "design", "architect",
    "debug", "research", "optimize", "evaluate", "strategy", "contradiction",
];

/// Score task complexity from prompt length and reasoning cues.
pub fn route(text: &str, division_hint: Option<&str>) -> RouteDecision {
    let low = text.to_ascii_lowercase();
    let length_factor = (text.len() as f32 / 2000.0).min(1.0);
    let cue_count = CUES.iter().filter(|c| low.contains(**c)).count() as f32;
    let cue_factor = (cue_count / 4.0).min(1.0);
    let complexity = (0.15 + 0.45 * length_factor + 0.40 * cue_factor).min(1.0);

    let division = division_hint
        .map(str::to_string)
        .unwrap_or_else(|| infer_division(&low));
    let use_tools = complexity > 0.35
        || matches!(division.as_str(), "forge" | "oracle" | "atlas" | "titan");
    let verify = complexity > 0.5;
    let reasoning_budget = if complexity < 0.3 { 1 } else if complexity < 0.6 { 2 } else { 4 };

    RouteDecision {
        division,
        complexity,
        use_tools,
        verify,
        reasoning_budget,
        rationale: format!(
            "complexity={:.2}, division={}, tools={}, verify={}",
            complexity, division, use_tools, verify
        ),
    }
}

fn infer_division(low: &str) -> String {
    let groups: [(&str, &[&str]); 8] = [
        ("titan", &["prove", "derive", "physics", "logic"]),
        ("forge", &["code", "debug", "repo", "test", "function"]),
        ("sentinel", &["security", "vulnerab", "threat", "harden"]),
        ("oracle", &["research", "source", "citation", "paper", "evidence"]),
        ("vision", &["image", "screenshot", "photo"]),
        ("phantom", &["browser", "automate", "click", "desktop"]),
        ("atlas", &["data", "csv", "statistics", "regression"]),
        ("flash", &["quick", "fast", "brief", "tl;dr"]),
    ];
    for (id, cues) in groups {
        if cues.iter().any(|c| low.contains(c)) {
            return id.to_string();
        }
    }
    "prime".to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn simple_task_gets_small_budget() {
        let r = route("what is 2+2", None);
        assert_eq!(r.reasoning_budget, 1);
        assert!(!r.verify);
    }

    #[test]
    fn complex_task_gets_tools_and_verification() {
        let r = route(
            "Analyze and compare the architecture, prove correctness and evaluate tradeoffs in depth",
            None,
        );
        assert!(r.use_tools);
        assert!(r.verify);
        assert!(r.reasoning_budget >= 2);
    }

    #[test]
    fn division_hint_is_respected() {
        let r = route("hi", Some("forge"));
        assert_eq!(r.division, "forge");
        assert!(r.use_tools);
    }
}
