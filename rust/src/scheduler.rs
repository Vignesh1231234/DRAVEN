//! Concurrent agent execution with bounded resources and emergency stop.
use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use tokio::sync::{Semaphore, RwLock};
use tokio::task::JoinHandle;

#[derive(Debug, Clone)]
pub struct TaskRecord {
    pub id: String,
    pub state: String,
    pub started_at: u64,
}

pub struct Scheduler {
    permits: Arc<Semaphore>,
    tasks: Arc<RwLock<HashMap<String, TaskRecord>>>,
    stopped: Arc<AtomicBool>,
}

impl Scheduler {
    pub fn new(max_concurrent: usize) -> Self {
        Self {
            permits: Arc::new(Semaphore::new(max_concurrent)),
            tasks: Arc::new(RwLock::new(HashMap::new())),
            stopped: Arc::new(AtomicBool::new(false)),
        }
    }

    pub fn emergency_stop(&self) {
        self.stopped.store(true, Ordering::SeqCst);
    }

    pub fn resume(&self) {
        self.stopped.store(false, Ordering::SeqCst);
    }

    pub fn is_stopped(&self) -> bool {
        self.stopped.load(Ordering::SeqCst)
    }

    /// Spawn a bounded async task. Returns immediately; tracks real state.
    pub fn spawn<F>(&self, id: String, work: F) -> JoinHandle<()>
    where
        F: std::future::Future<Output = ()> + Send + 'static,
    {
        let permits = self.permits.clone();
        let tasks = self.tasks.clone();
        let stopped = self.stopped.clone();
        let task_id = id.clone();
        tokio::spawn(async move {
            let _permit = permits.acquire().await.expect("scheduler semaphore closed");
            if stopped.load(Ordering::SeqCst) {
                return;
            }
            tasks.write().await.insert(
                task_id.clone(),
                TaskRecord {
                    id: task_id.clone(),
                    state: "running".into(),
                    started_at: now_ms(),
                },
            );
            work.await;
            if let Some(record) = tasks.write().await.get_mut(&task_id) {
                record.state = "complete".into();
            }
        })
    }

    pub async fn list(&self) -> Vec<TaskRecord> {
        self.tasks.read().await.values().cloned().collect()
    }

    pub async fn available_permits(&self) -> usize {
        self.permits.available_permits()
    }
}

fn now_ms() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn tracks_real_task_state() {
        let s = Scheduler::new(2);
        s.spawn("a".into(), async { tokio::time::sleep(std::time::Duration::from_millis(20)).await }).await;
        let tasks = s.list().await;
        assert_eq!(tasks.len(), 1);
        assert_eq!(tasks[0].state, "complete");
    }

    #[tokio::test]
    async fn emergency_stop_blocks_new_work() {
        let s = Scheduler::new(1);
        s.emergency_stop();
        assert!(s.is_stopped());
        s.spawn("x".into(), async {}).await;
        assert!(s.list().await.is_empty());
    }
}
