//! DRAVEN Neural Core — high-performance orchestration layer.
mod proxy;
mod routing;
mod sandbox;
mod scheduler;

use axum::extract::{Query, State};
use axum::http::StatusCode;
use axum::routing::{get, post};
use axum::{Json, Router};
use routing::route;
use scheduler::Scheduler;
use serde::Deserialize;
use serde_json::{json, Value};
use std::sync::Arc;

#[derive(Clone)]
struct AppState {
    scheduler: Arc<Scheduler>,
    python_url: String,
}

#[derive(Deserialize)]
struct ChatBody {
    message: String,
    #[serde(default)]
    division: Option<String>,
}

#[derive(Deserialize)]
struct RouteQuery {
    message: String,
    division: Option<String>,
}

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt()
        .with_env_filter(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| "info".into()),
        )
        .init();

    let state = AppState {
        scheduler: Arc::new(Scheduler::new(8)),
        python_url: std::env::var("DRAVEN_PYTHON_URL")
            .unwrap_or_else(|_| "http://127.0.0.1:8777".into()),
    };

    let app = Router::new()
        .route("/health", get(|| async { Json(json!({"core": "rust", "status": "online"})) }))
        .route("/api/route", get(route_handler))
        .route("/api/tasks", get(task_list))
        .route("/api/tasks/stop", post(stop_all))
        .route("/api/tasks/resume", post(resume_all))
        .route("/api/chat", post(chat_handler))
        .with_state(state);

    let addr = "127.0.0.1:8788";
    tracing::info!("DRAVEN Neural Core listening on {addr}");
    let listener = tokio::net::TcpListener::bind(addr).await.expect("bind failed");
    axum::serve(listener, app).await.expect("server failed");
}

async fn route_handler(
    State(_state): State<AppState>,
    Query(q): Query<RouteQuery>,
) -> Json<Value> {
    Json(serde_json::to_value(route(&q.message, q.division.as_deref())).unwrap())
}

async fn task_list(State(state): State<AppState>) -> Json<Value> {
    Json(json!({
        "tasks": state.scheduler.list().await,
        "available_permits": state.scheduler.available_permits().await,
        "stopped": state.scheduler.is_stopped(),
    }))
}

async fn stop_all(State(state): State<AppState>) -> StatusCode {
    state.scheduler.emergency_stop();
    StatusCode::OK
}

async fn resume_all(State(state): State<AppState>) -> StatusCode {
    state.scheduler.resume();
    StatusCode::OK
}

async fn chat_handler(
    State(state): State<AppState>,
    Json(body): Json<ChatBody>,
) -> Response {
    if state.scheduler.is_stopped() {
        return StatusCode::SERVICE_UNAVAILABLE.into_response();
    }
    let decision = route(&body.message, body.division.as_deref());
    let payload = json!({
        "message": body.message,
        "division": decision.division,
        "mode": "agent",
    });
    proxy::stream_chat(&state.python_url, payload).await
}

use axum::response::IntoResponse;
