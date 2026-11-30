//! Streaming proxy to the Python cognitive engine. Real SSE forwarding,
//! no synthetic tokens.
use axum::body::Body;
use axum::http::{header, StatusCode};
use axum::response::Response;
use futures_util::StreamExt;
use serde_json::Value;

pub async fn stream_chat(python_url: &str, payload: Value) -> Response {
    let client = match reqwest::Client::builder().build() {
        Ok(c) => c,
        Err(e) => {
            return Response::builder()
                .status(StatusCode::INTERNAL_SERVER_ERROR)
                .body(Body::from(format!("client error: {e}")))
                .unwrap()
        }
    };

    let upstream = match client
        .post(format!("{python_url}/api/chat"))
        .json(&payload)
        .send()
        .await
    {
        Ok(r) => r,
        Err(e) => {
            return Response::builder()
                .status(StatusCode::BAD_GATEWAY)
                .body(Body::from(format!("cognitive engine unavailable: {e}")))
                .unwrap()
        }
    };

    let status = upstream.status();
    let stream = upstream.bytes_stream().map(|chunk| {
        chunk
            .map(|b| axum::body::Bytes::from(b))
            .map_err(std::io::Error::other)
    });

    Response::builder()
        .status(status)
        .header(header::CONTENT_TYPE, "text/event-stream")
        .header(header::CACHE_CONTROL, "no-cache")
        .body(Body::from_stream(stream))
        .unwrap()
}
