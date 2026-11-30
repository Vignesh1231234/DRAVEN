//! Path sandboxing and action audit for the neural core.
use serde::Serialize;
use std::path::{Component, Path, PathBuf};

#[derive(Debug, Clone, Serialize)]
pub struct AuditEntry {
    pub action: String,
    pub detail: String,
    pub allowed: bool,
}

#[derive(Debug, Default)]
pub struct Sandbox {
    root: PathBuf,
    audit: Vec<AuditEntry>,
}

impl Sandbox {
    pub fn new(root: impl Into<PathBuf>) -> Self {
        Self { root: root.into(), audit: Vec::new() }
    }

    /// Resolve a relative path and reject absolute paths or traversal.
    pub fn resolve(&mut self, rel: &str) -> Result<PathBuf, String> {
        let candidate = Path::new(rel);
        if candidate.is_absolute()
            || candidate.components().any(|c| matches!(c, Component::ParentDir | Component::RootDir | Component::Prefix(_)))
        {
            self.record("resolve", rel, false);
            return Err("path escapes sandbox: absolute path or parent traversal".into());
        }
        let base = self.root.canonicalize().unwrap_or_else(|_| self.root.clone());
        let joined = base.join(candidate);
        let resolved = joined.canonicalize().unwrap_or(joined);
        if !resolved.starts_with(&base) {
            self.record("resolve", rel, false);
            return Err("path escapes sandbox".into());
        }
        self.record("resolve", rel, true);
        Ok(resolved)
    }

    pub fn record(&mut self, action: &str, detail: &str, allowed: bool) {
        self.audit.push(AuditEntry {
            action: action.into(),
            detail: detail.chars().take(500).collect(),
            allowed,
        });
    }

    pub fn audit_log(&self) -> &[AuditEntry] {
        &self.audit
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_traversal() {
        let mut s = Sandbox::new("C:/draven/workspace");
        assert!(s.resolve("../secret.txt").is_err());
        assert!(!s.audit_log().last().unwrap().allowed);
    }

    #[test]
    fn accepts_relative_path() {
        let mut s = Sandbox::new("C:/draven/workspace");
        assert!(s.resolve("src/main.rs").is_ok());
    }
}
