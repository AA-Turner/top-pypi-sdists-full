use super::{INITIALIZATION_DEADLINE, tests::SEEDED_JITTER};
use crate::StatsigErr;
use crate::networking::{
    HttpMethod, NetworkClient, NetworkProvider, RequestArgs, Response, ResponseData,
    ResponseLimitOutcome,
};
use crate::observability::ops_stats::OpsStatsForInstance;
use crate::specs_adapter::remote_config_value_hydrator::RemoteConfigValueHydrator;
use rand::{SeedableRng, rngs::StdRng};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::fmt::Write;
use std::{
    cell::RefCell,
    collections::{BTreeSet, HashMap},
    sync::{Arc, Mutex},
    time::Duration,
};
use tokio::time::Instant;

const BODY: &[u8] = br#"{"answer":42}"#;

struct RetryingProvider {
    calls: Mutex<Vec<Instant>>,
    failures: usize,
    failure_status: u16,
}

#[async_trait::async_trait]
impl NetworkProvider for RetryingProvider {
    async fn send(&self, _method: &HttpMethod, _args: &RequestArgs) -> Response {
        let count = {
            let mut calls = self.calls.lock().unwrap();
            calls.push(Instant::now());
            calls.len()
        };
        if count <= self.failures {
            return Response {
                status_code: Some(self.failure_status),
                data: None,
                error: Some("transient blob failure".into()),
            };
        }
        Response {
            status_code: Some(200),
            data: Some(ResponseData::from_bytes_with_headers(
                BODY.to_vec(),
                Some(HashMap::from([(
                    "content-type".into(),
                    "application/json".into(),
                )])),
            )),
            error: None,
        }
    }

    async fn send_with_response_limit(
        &self,
        method: &HttpMethod,
        args: &RequestArgs,
        _max_response_bytes: u64,
    ) -> ResponseLimitOutcome {
        ResponseLimitOutcome::Response(self.send(method, args).await)
    }
}

async fn download(
    jitter: bool,
    seed: u64,
    failures: usize,
    failure_status: u16,
) -> (Result<Value, StatsigErr>, Vec<Duration>) {
    let provider = Arc::new(RetryingProvider {
        calls: Mutex::new(Vec::new()),
        failures,
        failure_status,
    });
    let provider_trait: Arc<dyn NetworkProvider> = provider.clone();
    let mut network = NetworkClient::new("jitter-test", None, None);
    network.set_network_provider_for_test(Arc::downgrade(&provider_trait));
    let mut hydrator = RemoteConfigValueHydrator::new_with_ops_stats(
        Arc::new(network),
        Arc::new(OpsStatsForInstance::new()),
    );
    if jitter {
        hydrator = hydrator.with_retry_jitter();
    }
    let mut sha = String::with_capacity(64);
    for byte in Sha256::digest(BODY) {
        write!(sha, "{byte:02x}").unwrap();
    }
    let mut data = ResponseData::from_bytes(serde_json::to_vec(&json!({
        "time": 1, "has_updates": true,
        "dynamic_configs": {"config": {
            "name": "config", "type": "dynamic_config", "entity": "dynamic_config",
            "salt": "salt", "enabled": true, "idType": "userID", "rules": [],
            "defaultValue": format!("/v1/dynamic_config_value/{sha}"),
            "remoteConfigMetadata": {"sha256": sha, "byteLength": BODY.len(), "contentType": "application/json", "compression": "none"}
        }},
        "feature_gates": {}, "layer_configs": {}, "condition_map": {}, "experiment_to_layer": {}
    })).unwrap());
    let result = SEEDED_JITTER.scope(RefCell::new(StdRng::seed_from_u64(seed)), async {
        hydrator.hydrate_response(&mut data, "https://jitter.test/v2/download_config_specs/key.json").await?;
        Ok(serde_json::from_slice::<Value>(&data.read_to_bytes().unwrap()).unwrap()["dynamic_configs"]["config"]["defaultValue"].clone())
    }).await;
    let calls = provider.calls.lock().unwrap();
    let first = calls[0];
    let times = calls
        .iter()
        .map(|time| time.duration_since(first))
        .collect();
    (result, times)
}

#[tokio::test(start_paused = true)]
async fn remote_blob_http_retries_spread_lazy_instances_and_preserve_eager_timing() {
    for jitter in [false, true] {
        let mut clients = Vec::new();
        for seed in 0..8 {
            let (result, calls) = download(jitter, seed, 2, 503).await;
            assert_eq!(result.unwrap(), json!({"answer": 42}));
            assert_eq!(calls.len(), 3, "jitter must not add attempts");
            for (pair, minimum) in calls.windows(2).zip([200, 400]) {
                let delay = (pair[1] - pair[0]).as_millis();
                let maximum = minimum + if jitter { 100 } else { 0 };
                assert!(
                    (minimum..=maximum).contains(&delay),
                    "unexpected retry delay: {delay}"
                );
            }
            clients.push(calls);
        }
        for attempt in 1..=2 {
            let times = clients
                .iter()
                .map(|client| client[attempt])
                .collect::<BTreeSet<_>>();
            if jitter {
                assert!(
                    times.len() > 1,
                    "lazy HTTP retry {attempt} remained synchronized"
                );
            } else {
                assert_eq!(times.len(), 1, "ordinary eager retry timing changed");
            }
        }
    }
}

#[tokio::test(start_paused = true)]
async fn remote_blob_http_jitter_preserves_attempt_limits_terminal_errors_and_deadlines() {
    let (result, calls) = download(true, 1, usize::MAX, 503).await;
    assert!(result.is_err());
    assert_eq!(calls.len(), 3);
    let (result, calls) = download(true, 1, usize::MAX, 403).await;
    assert!(result.is_err());
    assert_eq!(calls.len(), 1);
    let deadline = Instant::now() + Duration::from_millis(100);
    let (result, calls) = INITIALIZATION_DEADLINE
        .scope(deadline, download(true, 1, usize::MAX, 503))
        .await;
    assert!(result.is_err());
    assert_eq!(calls.len(), 1, "deadline must interrupt jittered backoff");
}
