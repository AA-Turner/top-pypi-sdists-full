use super::*;
use crate::networking::{NetworkClient, NetworkProvider, RequestArgs, Response};
use crate::observability::ops_stats::OpsStatsEvent;
use crate::specs_adapter::{SpecsAdapter, SpecsUpdate, SpecsUpdateListener};
use crate::{SpecsSource, StatsigOptions};
use GrpcRecoveryKind::{Compatibility, DeltaOnly};
use GrpcRecoveryResponse::{Data, ResyncRequired, TemporaryUnavailable};
use async_trait::async_trait;
use std::future::ready;
use std::sync::{Arc, atomic::Ordering};
use std::time::Duration;
use wiremock::matchers::method;
use wiremock::{Mock, MockServer, ResponseTemplate};

fn info() -> SpecsInfo {
    SpecsInfo {
        lcut: Some(100),
        checksum: Some("base/checksum+100".into()),
        source: SpecsSource::Network,
        source_api: None,
    }
}

fn adapter(server: &MockServer, options: StatsigOptions) -> StatsigHttpSpecsAdapter {
    let url = format!(
        "{}/v1/download_config_specs/secret-url-key.json",
        server.uri()
    );
    StatsigHttpSpecsAdapter::new(
        "secret-grpc-recovery",
        Some(&StatsigOptions {
            sdk_instance_id: Some(url.clone()),
            disable_all_logging: Some(true),
            disable_remote_telemetry: Some(true),
            enable_dcs_deltas: Some(true),
            fallback_to_statsig_api: Some(false),
            ..options
        }),
        Some(url),
    )
}

async fn serve(server: &MockServer, response: ResponseTemplate, count: u64) {
    Mock::given(method("GET"))
        .respond_with(response)
        .expect(count)
        .mount(server)
        .await;
}

fn errors(events: &mut tokio::sync::broadcast::Receiver<OpsStatsEvent>) -> Vec<(String, String)> {
    std::iter::from_fn(|| events.try_recv().ok())
        .filter_map(|event| match event {
            OpsStatsEvent::SDKError(error) => {
                let extra = error.extra.unwrap();
                Some((extra["status_code"].clone(), extra["request_path"].clone()))
            }
            _ => None,
        })
        .collect()
}

#[tokio::test]
async fn bootstrap_retries_the_get_and_install_together_without_reporting_transient_errors() {
    for status in [503, 204, 410, 200] {
        let server = MockServer::start().await;
        Mock::given(method("GET"))
            .respond_with(ResponseTemplate::new(status).set_body_string("first"))
            .up_to_n_times(1)
            .expect(1)
            .mount(&server)
            .await;
        serve(
            &server,
            ResponseTemplate::new(200).set_body_string("full"),
            1,
        )
        .await;
        let adapter = adapter(&server, StatsigOptions::default());
        let mut events = adapter.ops_stats.subscribe_for_test();
        let body = adapter
            .bootstrap_full(1024, |mut response| {
                let body = response.data.read_to_string().unwrap();
                ready(if body == "first" {
                    Err(StatsigErr::SerializationError("body interrupted".into()))
                } else {
                    Ok(body)
                })
            })
            .await
            .unwrap();
        assert_eq!(body, "full");
        assert!(errors(&mut events).is_empty());
    }
}

#[tokio::test]
async fn bootstrap_uses_fallback_only_after_exhausting_the_primary() {
    for status in [503, 200] {
        let primary = MockServer::start().await;
        let fallback = MockServer::start().await;
        let mut reply = ResponseTemplate::new(status);
        if status == 200 {
            reply = reply.set_delay(Duration::from_millis(500));
        }
        serve(&primary, reply, 2).await;
        serve(
            &fallback,
            ResponseTemplate::new(200).set_body_string("full"),
            1,
        )
        .await;
        let mut adapter = adapter(
            &primary,
            StatsigOptions {
                init_timeout_ms: Some(100),
                ..Default::default()
            },
        );
        let url = format!("{}/v2/download_config_specs", fallback.uri());
        adapter.fallback_url = Some(url.clone());
        let mut events = adapter.ops_stats.subscribe_for_test();
        let mut response = adapter
            .bootstrap_full(1024, |r| ready(Ok(r)))
            .await
            .unwrap();
        assert_eq!(response.request_url, url);
        assert_eq!(response.data.read_to_string().unwrap(), "full");
        let requests = fallback.received_requests().await.unwrap();
        assert_eq!(
            requests[0].headers["statsig-api-key"],
            "secret-grpc-recovery"
        );
        if status == 503 {
            assert_eq!(
                errors(&mut events),
                [("503".into(), "/v1/download_config_specs".into())]
            );
        }
    }
}

#[tokio::test]
async fn bootstrap_without_timeout_omits_the_cursor_and_keeps_the_keyed_path() {
    let server = MockServer::start().await;
    serve(
        &server,
        ResponseTemplate::new(200)
            .set_body_string("full")
            .set_delay(Duration::from_millis(50)),
        1,
    )
    .await;
    let adapter = adapter(
        &server,
        StatsigOptions {
            init_timeout_ms: Some(0),
            ..Default::default()
        },
    );
    let response = adapter
        .bootstrap_full(1024, |r| ready(Ok(r)))
        .await
        .unwrap();
    assert!(!response.requested_deltas);
    let requests = server.received_requests().await.unwrap();
    assert_eq!(
        requests[0].url.path(),
        "/v1/download_config_specs/secret-url-key.json"
    );
    assert_eq!(requests[0].url.query(), Some("supports_proto=true"));
    assert_eq!(
        requests[0].headers["statsig-api-key"],
        "secret-grpc-recovery"
    );
    assert!(adapter.use_deltas_next_request.load(Ordering::SeqCst));
}

#[tokio::test]
async fn direct_deltas_have_a_stable_query_and_leave_validation_to_the_caller() {
    let body = r#"{"has_updates":true,"time":200,"checksum":"full"}"#;
    let server = MockServer::start().await;
    serve(&server, ResponseTemplate::new(200).set_body_string(body), 4).await;
    for suffix in ["", "/secret-url-key.json"] {
        let mut adapter = adapter(&server, StatsigOptions::default());
        adapter.specs_url = format!("{}/v1/download_config_specs{suffix}", server.uri());
        adapter.initialize(Arc::new(RecordingListener::default()));
        for _ in 0..2 {
            let Data(mut response) = adapter
                .fetch_recovery_once(&info(), DeltaOnly, 1024)
                .await
                .unwrap()
            else {
                panic!("expected data")
            };
            assert!(response.requested_deltas);
            assert_eq!(response.data.read_to_string().unwrap(), body);
            let requests = server.received_requests().await.unwrap();
            let request = requests.last().unwrap();
            assert_eq!(
                request.url.path(),
                format!("/v2/download_config_specs_deltas{suffix}")
            );
            assert_eq!(request.headers["statsig-api-key"], "secret-grpc-recovery");
            assert_eq!(
                request.url.query(),
                Some("sinceTime=100&checksum=base%2Fchecksum%2B100&supports_proto=true")
            );
        }
    }
}

#[tokio::test]
async fn recovery_reports_only_real_errors_once_without_retry_or_failover() {
    for (kind, status, size) in [
        (DeltaOnly, 204, 0),
        (Compatibility, 204, 0),
        (DeltaOnly, 410, 0),
        (DeltaOnly, 503, 0),
        (Compatibility, 503, 0),
        (Compatibility, 410, 0),
        (DeltaOnly, 410, 1025),
    ] {
        let server = MockServer::start().await;
        let fallback = MockServer::start().await;
        serve(
            &server,
            ResponseTemplate::new(status).set_body_bytes(vec![0; size]),
            1,
        )
        .await;
        let mut adapter = adapter(
            &server,
            StatsigOptions {
                state_read_primary_attempts: Some(4),
                ..Default::default()
            },
        );
        adapter.fallback_url = Some(format!("{}/v2/download_config_specs", fallback.uri()));
        let mut events = adapter.ops_stats.subscribe_for_test();
        let result = adapter.fetch_recovery_once(&info(), kind, 1024).await;
        match (kind, status, size) {
            (_, 204, _) => assert!(matches!(result, Ok(TemporaryUnavailable))),
            (DeltaOnly, 410, 0) => assert!(matches!(result, Ok(ResyncRequired))),
            _ => {
                assert!(
                    matches!(result,Err(StatsigErr::NetworkError(error)) if error.status_code()==Some(status))
                );
                let path = if kind == DeltaOnly {
                    "/v2/download_config_specs_deltas"
                } else {
                    "/v1/download_config_specs"
                };
                assert_eq!(errors(&mut events), [(status.to_string(), path.into())]);
            }
        }
        assert!(errors(&mut events).is_empty());
        assert!(fallback.received_requests().await.unwrap().is_empty());
    }
}

#[derive(Default)]
struct RecordingListener {
    needs_full: bool,
}

impl SpecsUpdateListener for RecordingListener {
    fn did_receive_specs_update(&self, _: SpecsUpdate) -> Result<(), StatsigErr> {
        panic!("recovery must return the body without installing it")
    }

    fn get_current_specs_info(&self) -> SpecsInfo {
        info()
    }

    fn needs_blob_hydration_repair(&self) -> bool {
        self.needs_full
    }
}

#[tokio::test]
async fn revalidation_keeps_the_cursor_unless_hydration_requires_a_full_snapshot() {
    let server = MockServer::start().await;
    serve(
        &server,
        ResponseTemplate::new(200).set_body_string("full"),
        2,
    )
    .await;
    let adapter = adapter(&server, StatsigOptions::default());
    let revalidate = async || {
        assert!(matches!(
            adapter
                .fetch_recovery_once(&info(), Compatibility, 1024)
                .await,
            Ok(Data(_))
        ));
    };
    revalidate().await;
    adapter.initialize(Arc::new(RecordingListener { needs_full: true }));
    assert!(matches!(
        adapter.fetch_recovery_once(&info(), DeltaOnly, 1024).await,
        Ok(ResyncRequired)
    ));
    revalidate().await;

    let requests = server.received_requests().await.unwrap();
    assert_eq!(requests.len(), 2);
    assert_eq!(
        requests[0].url.path(),
        "/v1/download_config_specs/secret-url-key.json"
    );
    let params: std::collections::HashMap<_, _> = requests[0].url.query_pairs().collect();
    assert_eq!(params["sinceTime"], "100");
    assert_eq!(params["checksum"], "base/checksum+100");
    assert!(!params.contains_key("accept_deltas"));
    assert_eq!(requests[1].url.query(), Some("supports_proto=true"));
}

#[tokio::test]
async fn invalid_recovery_inputs_and_disabled_network_do_not_send_requests() {
    let server = MockServer::start().await;
    let disabled = adapter(
        &server,
        StatsigOptions {
            disable_network: Some(true),
            ..Default::default()
        },
    );
    assert!(matches!(
        disabled.bootstrap_full(1024, |_| ready(Ok(()))).await,
        Err(StatsigErr::NetworkError(NetworkError::DisableNetworkOn(_)))
    ));
    let adapter = adapter(&server, StatsigOptions::default());
    for basis in [
        SpecsInfo::empty(),
        SpecsInfo {
            checksum: None,
            ..info()
        },
    ] {
        assert!(
            adapter
                .fetch_recovery_once(&basis, DeltaOnly, 1024)
                .await
                .is_err()
        );
    }
    assert!(adapter.bootstrap_full(0, |_| ready(Ok(()))).await.is_err());
    assert!(server.received_requests().await.unwrap().is_empty());
    serve(
        &server,
        ResponseTemplate::new(200).set_body_bytes(vec![0; 128]),
        1,
    )
    .await;
    assert!(matches!(
        adapter.bootstrap_full(16, |_| ready(Ok(()))).await,
        Err(StatsigErr::NetworkError(NetworkError::RequestNotRetryable(
            _,
            Some(200),
            _
        )))
    ));
}

struct EmptyBodyProvider {
    error: Option<String>,
}

#[async_trait]
impl NetworkProvider for EmptyBodyProvider {
    async fn send(&self, _: &HttpMethod, _: &RequestArgs) -> Response {
        panic!("recovery must use the provider's bounded response method")
    }

    async fn send_with_response_limit(
        &self,
        _: &HttpMethod,
        args: &RequestArgs,
        max_response_bytes: u64,
    ) -> crate::networking::ResponseLimitOutcome {
        assert_eq!(args.retries, 0);
        assert_eq!(args.timeout_ms, 0);
        assert_eq!(max_response_bytes, 1024);
        tokio::time::sleep(Duration::from_secs(6)).await;
        crate::networking::ResponseLimitOutcome::Response(Response {
            status_code: Some(204),
            data: None,
            error: self.error.clone(),
        })
    }
}

#[tokio::test(start_paused = true)]
async fn background_recovery_accepts_a_slow_empty_204_with_the_shared_http_timeout() {
    let mut adapter = StatsigHttpSpecsAdapter::new(
        "secret-grpc-recovery-provider",
        None,
        Some("https://example.test/v2/download_config_specs".into()),
    );
    adapter.init_timeout_ms = 30_000;
    let mut events = adapter.ops_stats.subscribe_for_test();
    for mode in [DeltaOnly, Compatibility] {
        for error in [None, Some("body read failed".to_string())] {
            let failed = error.is_some();
            let provider: Arc<dyn NetworkProvider> = Arc::new(EmptyBodyProvider { error });
            let mut network = NetworkClient::new("secret-grpc-recovery-provider", None, None);
            network.set_network_provider_for_test(Arc::downgrade(&provider));
            adapter.network = Arc::new(network);
            let result = adapter.fetch_recovery_once(&info(), mode, 1024).await;
            if failed {
                assert!(matches!(result, Err(StatsigErr::NetworkError(_))));
                assert_eq!(errors(&mut events)[0].0, "204");
            } else {
                assert!(matches!(
                    result,
                    Ok(GrpcRecoveryResponse::TemporaryUnavailable)
                ));
                assert!(errors(&mut events).is_empty());
            }
        }
    }
}

#[test]
fn delta_url_derivation_rejects_unrelated_and_ambiguous_urls() {
    for url in [
        "https://example.test/unrelated",
        "https://example.test/v2/download_config_specs?sinceTime=1",
        "https://example.test/v2/download_config_specs#fragment",
        "https://user:password@example.test/v2/download_config_specs",
        "file:///v2/download_config_specs",
    ] {
        assert!(recovery_url(url, true).is_err());
    }
}
