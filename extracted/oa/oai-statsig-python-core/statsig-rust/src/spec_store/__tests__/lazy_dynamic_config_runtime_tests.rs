use super::SpecStore;
use crate::{
    SpecsSource, SpecsUpdate, Statsig, StatsigOptions, StatsigUser,
    interned_string::InternedString, networking::ResponseData, sdk_event_emitter::SdkEvent,
    statsig_global::StatsigGlobal,
};
use rusty_fork::rusty_fork_test;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    sync::Arc,
    time::{Duration, Instant},
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path as request_path},
};

const NAME: &str = "lazy-runtime-config";

struct Blob {
    config: Value,
    path: String,
}

impl Blob {
    async fn mount(server: &MockServer, answer: &str, version: u64, delay: Duration) -> Self {
        let body = serde_json::to_vec(&json!({"answer": answer})).unwrap();
        let sha = Sha256::digest(&body)
            .iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        let path = format!("/v1/dynamic_config_value/{sha}");
        Mock::given(method("GET"))
            .and(request_path(path.clone()))
            .respond_with(
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(body.clone())
                    .set_delay(delay),
            )
            .mount(server)
            .await;
        Self {
            config: json!({
                "type": "dynamic_config", "entity": "dynamic_config", "salt": "salt", "enabled": true,
                "defaultValue": {"value": path}, "rules": [], "idType": "userID",
                "version": version, "checksum": version.to_string(), "loadMode": "lazy",
                "remoteConfigMetadata": {"sha256": sha, "byteLength": body.len(),
                    "contentType": "application/json", "compression": "none"}
            }),
            path,
        }
    }

    async fn requests(&self, server: &MockServer) -> usize {
        server
            .received_requests()
            .await
            .unwrap()
            .iter()
            .filter(|request| request.url.path() == self.path)
            .count()
    }
}

fn sdk(server: &MockServer) -> Arc<Statsig> {
    Arc::new(Statsig::new(
        "secret-lazy-runtime",
        Some(Arc::new(StatsigOptions {
            enable_lazy_load_dc_to_lazy_load: Some(true),
            sdk_runtime_thread_count: Some(1),
            remote_config_value_source_url: Some(server.uri()),
            disable_all_logging: Some(true),
            disable_disk_access: Some(true),
            ..Default::default()
        })),
    ))
}

fn publish(store: &SpecStore, config: Value, time: u64) {
    let specs = json!({
        "dynamic_configs": {(NAME): config}, "feature_gates": {}, "layer_configs": {},
        "condition_map": {}, "experiment_to_layer": {}, "company_id": "runtime-test",
        "has_updates": true, "time": time, "checksum": time.to_string()
    });
    store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&specs).unwrap()),
            source: SpecsSource::Bootstrap,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();
}

fn caller_runtime() -> tokio::runtime::Runtime {
    tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2)
        .enable_all()
        .build()
        .unwrap()
}

async fn wait_ready(store: &SpecStore) {
    tokio::time::timeout(Duration::from_secs(5), async {
        while store
            .load_data()
            .snapshot
            .dynamic_configs
            .get(&InternedString::from_str_ref(NAME))
            .is_some_and(|config| config.has_pending_lazy_values())
        {
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
    })
    .await
    .expect("refresh must finish without a getter");
}

rusty_fork_test! {
    #[test]
    fn sync_getter_from_specs_callback_leaves_its_worker_available_for_loading() {
        // Isolate the process-wide executor so this really has one SDK worker.
        caller_runtime().block_on(async {
            let server = MockServer::start().await;
            let blob = Blob::mount(&server, "loaded", 1, Duration::from_millis(20)).await;
            let sdk = sdk(&server);
            let store = sdk.get_context().spec_store;
            let (sent, mut received) = tokio::sync::mpsc::unbounded_channel();
            let weak_sdk = Arc::downgrade(&sdk);
            sdk.subscribe(SdkEvent::SPECS_UPDATED, move |_| {
                let sdk = weak_sdk.upgrade().unwrap();
                let started = Instant::now();
                // A longer internal budget distinguishes skipping the wait from
                // merely hitting the production getter's short timeout.
                let result = sdk.get_context().spec_store.wait_for_dynamic_config_load_sync(
                    NAME, started + Duration::from_secs(1),
                ).unwrap();
                let value = sdk.get_dynamic_config(&StatsigUser::with_user_id("callback"), NAME);
                sent.send((result, value.value, started.elapsed())).unwrap();
            });
            let runtime = sdk.statsig_runtime.get_handle().unwrap();
            let update = Arc::clone(&store);
            let config = blob.config.clone();
            runtime.spawn(async move { publish(&update, config, 1); });
            let (result, value, elapsed) = tokio::time::timeout(Duration::from_secs(2), received.recv())
                .await.unwrap().unwrap();
            assert!(result.is_none());
            assert!(value.is_empty());
            assert!(elapsed < Duration::from_millis(200), "own-runtime wait took {elapsed:?}");
            store.resolve_dynamic_config(NAME).await.unwrap();
            assert_eq!(blob.requests(&server).await, 1);

            // A completed shared load remains usable from the same callback.
            let update = Arc::clone(&store);
            runtime.spawn(async move { publish(&update, blob.config, 2); });
            let (result, value, _) = tokio::time::timeout(Duration::from_secs(2), received.recv())
                .await.unwrap().unwrap();
            assert!(matches!(result, Some(())));
            assert_eq!(value.get("answer"), Some(&json!("loaded")));
            sdk.shutdown().await.unwrap();
        });
    }

    #[test]
    fn runtime_reset_restores_refresh_after_cold_load_and_after_a_warm_update() {
        caller_runtime().block_on(async {
            let server = MockServer::start().await;
            let first = Blob::mount(&server, "first", 1, Duration::from_millis(60)).await;
            let second = Blob::mount(&server, "second", 2, Duration::from_millis(60)).await;
            let third = Blob::mount(&server, "third", 3, Duration::from_millis(60)).await;
            let fourth = Blob::mount(&server, "fourth", 4, Duration::from_millis(500)).await;
            let sdk = sdk(&server);
            let store = sdk.get_context().spec_store;
            publish(&store, first.config.clone(), 1);
            // This is the exact core reset called by Python's before-fork hook.
            // Teardown must happen outside Tokio, as it does through the binding.
            std::thread::spawn(StatsigGlobal::reset).join().unwrap();
            let user = StatsigUser::with_user_id("after-reset");
            assert!(sdk.get_dynamic_config(&user, NAME).value.is_empty());
            store.resolve_dynamic_config(NAME).await.unwrap();
            assert_eq!(sdk.get_dynamic_config(&user, NAME).value.get("answer"), Some(&json!("first")));
            assert_eq!(first.requests(&server).await, 1);

            publish(&store, second.config.clone(), 2);
            assert_eq!(sdk.get_dynamic_config(&user, NAME).value.get("answer"), Some(&json!("first")));
            wait_ready(&store).await;
            assert_eq!(sdk.get_dynamic_config(&user, NAME).value.get("answer"), Some(&json!("second")));
            assert_eq!(second.requests(&server).await, 1);

            // With only a warm fallback, no getter starts a new load: publishing
            // the new revision must itself restore the canceled refresh worker.
            std::thread::spawn(StatsigGlobal::reset).join().unwrap();
            publish(&store, third.config.clone(), 3);
            wait_ready(&store).await;
            assert_eq!(sdk.get_dynamic_config(&user, NAME).value.get("answer"), Some(&json!("third")));
            assert_eq!(third.requests(&server).await, 1);

            // Pending refresh work also survives a reset with no subsequent
            // publication or cold getter to start it again. An unrelated SDK
            // runtime handle lookup must restore all registered refresh workers.
            publish(&store, fourth.config.clone(), 4);
            tokio::time::timeout(Duration::from_secs(2), async {
                while fourth.requests(&server).await == 0 {
                    tokio::time::sleep(Duration::from_millis(5)).await;
                }
            }).await.unwrap();
            std::thread::spawn(StatsigGlobal::reset).join().unwrap();
            let _ = sdk.statsig_runtime.get_handle().unwrap();
            assert_eq!(sdk.get_dynamic_config(&user, NAME).value.get("answer"), Some(&json!("third")));
            wait_ready(&store).await;
            assert_eq!(sdk.get_dynamic_config(&user, NAME).value.get("answer"), Some(&json!("fourth")));
            assert_eq!(fourth.requests(&server).await, 2);
            sdk.shutdown().await.unwrap();
        });
    }
}
