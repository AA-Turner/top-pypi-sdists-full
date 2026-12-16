use super::*;
use crate::networking::{NetworkClient, ReadKind, RequestArgs};
use reqwest::StatusCode;
use reqwest::header::{
    CONTENT_ENCODING, CONTENT_LENGTH, CONTENT_RANGE, CONTENT_TYPE, HeaderMap, HeaderValue,
    TRANSFER_ENCODING,
};
use std::collections::HashMap;
use wiremock::{Mock, MockServer, ResponseTemplate, matchers::method};

#[test]
fn snapshot_buffer_requires_an_exact_bounded_identity_response() {
    let mut headers = HeaderMap::new();
    let length = |h: &HeaderMap| response_length(StatusCode::OK, h);
    headers.insert(CONTENT_TYPE, HeaderValue::from_static(MEDIA_TYPE));
    assert_eq!(length(&headers), None);
    for value in ["0", "7", "+8", "8, 8", "999999999999999999999999999999999"] {
        headers.insert(CONTENT_LENGTH, HeaderValue::from_static(value));
        assert_eq!(length(&headers), None);
    }
    headers.insert(CONTENT_LENGTH, (MAX_IMAGE_BYTES + 1).into());
    assert_eq!(length(&headers), None);
    headers.insert(CONTENT_LENGTH, MAX_IMAGE_BYTES.into());
    assert_eq!(length(&headers), Some(MAX_IMAGE_BYTES));
    assert_eq!(response_length(StatusCode::PARTIAL_CONTENT, &headers), None);
    for (key, value) in [
        (CONTENT_LENGTH, "67108864"),
        (CONTENT_TYPE, MEDIA_TYPE),
        (CONTENT_RANGE, "bytes 0-7/8"),
        (TRANSFER_ENCODING, "chunked"),
        (CONTENT_ENCODING, "gzip"),
        (CONTENT_ENCODING, "identity, identity"),
    ] {
        let mut modified = headers.clone();
        modified.append(key, HeaderValue::from_static(value));
        assert_eq!(length(&modified), None);
    }
    headers.insert(CONTENT_ENCODING, HeaderValue::from_static("IDENTITY"));
    assert_eq!(length(&headers), Some(MAX_IMAGE_BYTES));
    headers.append(CONTENT_ENCODING, HeaderValue::from_static("identity"));
    assert_eq!(length(&headers), None);
    headers.remove(CONTENT_ENCODING);
    headers.insert(CONTENT_TYPE, HeaderValue::from_static("text/plain"));
    assert_eq!(length(&headers), None);
}

// Span multiple HTTP reads and end partway through a SHA-256 block.
const LENGTH: usize = 131_077;

async fn snapshot_server() -> (MockServer, Vec<u8>) {
    let server = MockServer::start().await;
    let bytes = (0..LENGTH).map(|i| (i % 251) as u8).collect::<Vec<_>>();
    Mock::given(method("GET"))
        .respond_with(ResponseTemplate::new(200).set_body_raw(bytes.clone(), MEDIA_TYPE))
        .mount(&server)
        .await;
    (server, bytes)
}

fn assert_body(data: &mut ResponseData, bytes: &[u8], hashed: bool) {
    assert_eq!(data.read_to_bytes().unwrap(), bytes);
    let body = data.take_verified_snapshot(|hash| {
        assert_eq!(hash[..], Sha256::digest(bytes)[..]);
        Ok(())
    });
    assert_eq!(
        body.transpose().unwrap().as_deref(),
        hashed.then_some(bytes)
    );
    assert!(
        data.take_verified_snapshot(|_| panic!("digest already consumed"))
            .is_none()
    );
}

#[tokio::test]
async fn snapshot_buffer_handoff_requires_an_offer_without_redirects() {
    let (server, bytes) = snapshot_server().await;
    let client = NetworkClient::new("stream-test", None, None);
    for (offer, disable_redirects) in [(true, true), (false, true), (true, false)] {
        let args = RequestArgs {
            url: server.uri(),
            headers: offer.then(|| HashMap::from([("Accept".into(), MEDIA_TYPE.into())])),
            ..Default::default()
        };
        let mut data = client
            .request_once(
                HttpMethod::GET,
                args,
                None,
                disable_redirects,
                ReadKind::File,
                0,
            )
            .await
            .unwrap()
            .data
            .unwrap();
        assert_body(&mut data, &bytes, offer && disable_redirects);
    }
}

#[tokio::test]
async fn snapshot_buffer_rejects_short_and_long_bodies() {
    let (server, _) = snapshot_server().await;
    static BUDGET: Semaphore = Semaphore::const_new(LENGTH);
    for length in [LENGTH - 1, LENGTH + 1] {
        let response = reqwest::get(server.uri()).await.unwrap();
        assert!(
            collect_snapshot(response, length, &BUDGET, true)
                .await
                .is_err()
        );
        assert_eq!(BUDGET.available_permits(), LENGTH);
    }
}

#[tokio::test]
async fn snapshot_budget_spills_on_contention_and_recovers_after_validation() {
    static BUDGET: Semaphore = Semaphore::const_new(LENGTH);
    let (server, bytes) = snapshot_server().await;
    let load = async |can_spill| {
        let response = reqwest::get(server.uri()).await.unwrap();
        collect_snapshot(response, LENGTH, &BUDGET, can_spill)
            .await
            .unwrap()
    };
    let mut first = load(true).await;
    assert!(first.buffered_stream().is_some());
    assert_eq!(BUDGET.available_permits(), 0);
    let mut spilled = load(true).await;
    assert!(spilled.buffered_stream().is_none());
    let mut disk_disabled = load(false).await;
    assert!(disk_disabled.buffered_stream().is_some());
    assert_body(&mut disk_disabled, &bytes, false);
    assert_body(&mut spilled, &bytes, true);
    assert_body(&mut first, &bytes, true);
    assert_eq!(BUDGET.available_permits(), 0);
    drop(first);
    assert_eq!(BUDGET.available_permits(), LENGTH);
    assert!(load(true).await.buffered_stream().is_some());
}
