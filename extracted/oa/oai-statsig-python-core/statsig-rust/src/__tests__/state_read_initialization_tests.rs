use crate::id_lists_adapter::{IdListsAdapter, IdListsUpdateListener};
use crate::{SpecsAdapter, SpecsUpdateListener};
use crate::{Statsig, StatsigErr, StatsigOptions, StatsigRuntime};
use async_trait::async_trait;
use std::sync::{
    Arc,
    atomic::{AtomicBool, Ordering},
};
use std::time::Duration;
#[cfg(not(feature = "custom_network_provider"))]
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

struct DelayedSpecs;
#[async_trait]
impl SpecsAdapter for DelayedSpecs {
    fn initialize(&self, _: Arc<dyn SpecsUpdateListener>) {}
    async fn start(self: Arc<Self>, _: &Arc<StatsigRuntime>) -> Result<(), StatsigErr> {
        tokio::time::sleep(Duration::from_millis(1800)).await;
        Ok(())
    }
    async fn schedule_background_sync(
        self: Arc<Self>,
        _: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        Ok(())
    }
    async fn shutdown(&self, _: Duration, _: &Arc<StatsigRuntime>) -> Result<(), StatsigErr> {
        Ok(())
    }
    fn get_type_name(&self) -> String {
        "DelayedSpecs".into()
    }
}

struct DelayedLists(AtomicBool);
#[async_trait]
impl IdListsAdapter for DelayedLists {
    async fn start(
        self: Arc<Self>,
        _: &Arc<StatsigRuntime>,
        _: Arc<dyn IdListsUpdateListener + Send + Sync>,
    ) -> Result<(), StatsigErr> {
        self.0.store(true, Ordering::SeqCst);
        tokio::time::sleep(Duration::from_millis(1800)).await;
        Ok(())
    }
    async fn shutdown(&self, _: Duration) -> Result<(), StatsigErr> {
        Ok(())
    }
    async fn schedule_background_sync(
        self: Arc<Self>,
        _: &Arc<StatsigRuntime>,
    ) -> Result<(), StatsigErr> {
        Ok(())
    }
    fn get_type_name(&self) -> String {
        "DelayedLists".into()
    }
}

#[cfg(not(feature = "custom_network_provider"))]
fn recovery_options(server: &MockServer, directory: Option<&tempfile::TempDir>) -> StatsigOptions {
    StatsigOptions {
        specs_url: Some(format!("{}/v2/download_config_specs", server.uri())),
        id_lists_url: Some(format!("{}/manifest", server.uri())),
        shared_id_lists_dir: directory.map(|dir| dir.path().to_str().unwrap().to_owned()),
        enable_id_lists: Some(true),
        disable_all_logging: Some(true),
        disable_country_lookup: Some(true),
        ..Default::default()
    }
}

#[cfg(not(feature = "custom_network_provider"))]
async fn mock_healthy_reads(server: &MockServer) {
    let manifest = serde_json::json!({
        "a": {
            "name": "a", "url": format!("{}/file", server.uri()),
            "size": 3, "fileID": "v1", "creationTime": 1
        }
    });
    Mock::given(method("GET"))
        .and(path("/v2/download_config_specs"))
        .respond_with(
            ResponseTemplate::new(200)
                .set_body_bytes(include_bytes!("../../tests/data/eval_proj_dcs.json")),
        )
        .mount(server)
        .await;
    Mock::given(method("POST"))
        .and(path("/manifest"))
        .respond_with(ResponseTemplate::new(200).set_body_json(manifest))
        .mount(server)
        .await;
    Mock::given(method("GET"))
        .and(path("/file"))
        .respond_with(ResponseTemplate::new(200).set_body_string("+a\n"))
        .mount(server)
        .await;
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test]
async fn built_in_adapters_recover_after_timeout_before_id_list_start() {
    for (timeout, shared) in [(0, false), (20, false), (0, true), (20, true)] {
        let directory = shared.then(|| tempfile::tempdir().unwrap());
        let server = MockServer::start().await;
        Mock::given(method("GET"))
            .and(path("/v2/download_config_specs"))
            .respond_with(ResponseTemplate::new(200).set_delay(Duration::from_secs(5)))
            .mount(&server)
            .await;
        let options = StatsigOptions {
            init_timeout_ms: Some(timeout),
            specs_sync_interval_ms: Some(1000),
            id_lists_sync_interval_ms: Some(1000),
            ..recovery_options(&server, directory.as_ref())
        };
        let statsig = Statsig::new("secret-recovery", Some(Arc::new(options)));
        assert!(
            !statsig
                .initialize_with_details()
                .await
                .unwrap()
                .init_success
        );
        server.reset().await;
        mock_healthy_reads(&server).await;
        tokio::time::timeout(Duration::from_secs(4), async {
            while !statsig
                .spec_store
                .get_current_id_list_metadata()
                .contains_key("a")
                || !statsig.is_config_spec_ready()
            {
                tokio::time::sleep(Duration::from_millis(20)).await;
            }
        })
        .await
        .expect("both built-in adapters must publish after timeout");
        statsig.shutdown().await.unwrap();
    }
}

#[tokio::test(start_paused = true)]
async fn explicit_initialization_deadline_is_shared_across_sequential_adapters() {
    let lists = Arc::new(DelayedLists(AtomicBool::new(false)));
    let statsig = Statsig::new(
        "secret-deadline",
        Some(Arc::new(StatsigOptions {
            specs_adapter: Some(Arc::new(DelayedSpecs)),
            id_lists_adapter: Some(lists.clone()),
            enable_id_lists: Some(true),
            init_timeout_ms: Some(3000),
            disable_all_logging: Some(true),
            disable_country_lookup: Some(true),
            ..Default::default()
        })),
    );
    let start = tokio::time::Instant::now();
    let details = statsig.initialize_with_details().await.unwrap();
    assert!(!details.init_success);
    assert!(lists.0.load(Ordering::SeqCst));
    assert_eq!(start.elapsed(), Duration::from_secs(3));
    statsig.shutdown().await.unwrap();
}

#[tokio::test(start_paused = true)]
async fn explicit_zero_does_not_become_the_default_deadline() {
    let statsig = Statsig::new(
        "secret-zero",
        Some(Arc::new(StatsigOptions {
            specs_adapter: Some(Arc::new(DelayedSpecs)),
            init_timeout_ms: Some(0),
            disable_all_logging: Some(true),
            disable_country_lookup: Some(true),
            ..Default::default()
        })),
    );
    let start = tokio::time::Instant::now();
    assert!(
        !statsig
            .initialize_with_details()
            .await
            .unwrap()
            .init_success
    );
    assert!(start.elapsed() < Duration::from_millis(10));
    statsig.shutdown().await.unwrap();
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test]
async fn cold_lists_recover_after_a_startup_throttle() {
    for (shared, throttled) in [(false, "/manifest"), (true, "/file")] {
        let directory = shared.then(|| tempfile::tempdir().unwrap());
        let server = MockServer::start().await;
        mock_healthy_reads(&server).await;
        Mock::given(path(throttled))
            .respond_with(ResponseTemplate::new(429).insert_header("Retry-After", "2"))
            .up_to_n_times(1)
            .with_priority(1)
            .expect(1)
            .mount(&server)
            .await;
        let options = StatsigOptions {
            init_timeout_ms: Some(1500),
            id_lists_sync_interval_ms: Some(60_000),
            experimental_flags: Some(["state_read_429_retry".into()].into()),
            ..recovery_options(&server, directory.as_ref())
        };
        let statsig = Statsig::new("secret-recovery", Some(Arc::new(options)));
        let init = statsig.initialize_with_details().await.unwrap();
        assert!(init.is_config_spec_ready);
        assert_eq!(init.is_id_list_ready, Some(false));
        tokio::time::timeout(Duration::from_secs(6), async {
            while !statsig.spec_store.load_data().id_lists.contains_key("a") {
                tokio::time::sleep(Duration::from_millis(20)).await;
            }
        })
        .await
        .expect("expected recovery before normal polling");
        assert!(
            statsig.spec_store.load_data().id_lists["a"]
                .ids
                .contains("a")
        );
        statsig.shutdown().await.unwrap();
    }
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test]
async fn specs_and_values_recover_with_independent_attempt_budgets() {
    use crate::specs_adapter::{SpecsSyncTrigger, StatsigHttpSpecsAdapter};
    use wiremock::matchers::query_param;

    let server = MockServer::start().await;
    let specs = "/v2/download_config_specs";
    let sha = "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"; // {}
    let blob = format!("/v1/dynamic_config_value/{sha}");
    let body = serde_json::json!({"has_updates":true,"time":1,"dynamic_configs":{"remote":{
        "defaultValue":blob, "rules":[],
        "remoteConfigMetadata":{"sha256":sha,"byteLength":2,"contentType":"application/json","compression":"none"}
    }}});
    for (route, throttles) in [(specs, 1), (blob.as_str(), 2)] {
        Mock::given(path(route))
            .respond_with(ResponseTemplate::new(429).insert_header("Retry-After-Ms", "250"))
            .up_to_n_times(throttles)
            .expect(throttles)
            .with_priority(1)
            .mount(&server)
            .await;
    }
    Mock::given(path(specs))
        .and(query_param("accept_deltas", "true"))
        .respond_with(ResponseTemplate::new(200).set_body_json(body))
        .expect(1)
        .mount(&server)
        .await;
    Mock::given(path(blob))
        .respond_with(ResponseTemplate::new(200).set_body_json(serde_json::json!({})))
        .expect(1)
        .mount(&server)
        .await;

    let options = StatsigOptions {
        experimental_flags: Some(["state_read_429_retry".into()].into()),
        specs_url: Some(format!("{}{specs}", server.uri())),
        enable_dcs_deltas: Some(true),
        ..Default::default()
    };
    let adapter = StatsigHttpSpecsAdapter::new("secret-throttled-values", Some(&options), None);
    let mut response = adapter
        .fetch_hydrated_specs_from_network(
            crate::specs_adapter::SpecsInfo::empty(),
            SpecsSyncTrigger::Initial,
        )
        .await
        .unwrap();
    let hydrated: serde_json::Value = response.data.deserialize_into().unwrap();
    assert_eq!(
        hydrated["dynamic_configs"]["remote"]["defaultValue"],
        serde_json::json!({})
    );
    let requests = server.received_requests().await.unwrap();
    assert_eq!(requests.len(), 5);
    assert_eq!(requests[0].url, requests[1].url);
}
