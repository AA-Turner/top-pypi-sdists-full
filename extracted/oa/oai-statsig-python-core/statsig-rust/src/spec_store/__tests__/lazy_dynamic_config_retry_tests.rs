use super::retry_delay_with_rng;
use rand::{SeedableRng, rngs::StdRng};
use std::collections::BTreeSet;
use std::time::Duration;

fn cohort() -> Vec<Vec<Duration>> {
    (0..32)
        .map(|seed| {
            let mut rng = StdRng::seed_from_u64(seed);
            (1..=10)
                .map(|attempt| retry_delay_with_rng(attempt, &mut rng))
                .collect()
        })
        .collect()
}

#[test]
fn cooldowns_spread_instances_without_zero_delays_or_a_synchronized_cap() {
    let clients = cohort();
    assert_eq!(clients, cohort(), "seeded cohorts must replay exactly");
    let windows = [
        (100, 200),
        (200, 400),
        (400, 800),
        (800, 1600),
        (1600, 3200),
    ];
    for attempt in 0..10 {
        let (minimum, maximum) = windows.get(attempt).copied().unwrap_or((2500, 5000));
        let delays = clients
            .iter()
            .map(|client| client[attempt].as_millis())
            .collect::<BTreeSet<_>>();
        assert!(
            delays
                .iter()
                .all(|delay| (minimum..=maximum).contains(delay))
        );
        assert!(
            delays.len() > 1,
            "retry {} remained synchronized",
            attempt + 1
        );
    }
}

#[test]
fn cooldown_handles_initial_and_saturated_attempt_counts() {
    let mut rng = StdRng::seed_from_u64(7);
    for attempt in [0, 1, 6, 7, u32::MAX] {
        for _ in 0..32 {
            let delay = retry_delay_with_rng(attempt, &mut rng);
            let (minimum, maximum) = if attempt <= 1 {
                (100, 200)
            } else {
                (2500, 5000)
            };
            assert!(
                (Duration::from_millis(minimum)..=Duration::from_millis(maximum)).contains(&delay)
            );
        }
    }
}

#[test]
fn cancelled_job_shares_one_jittered_deadline_with_all_waiters() {
    use super::{LazyDynamicConfigLoad, LoadCompletionGuard};
    use std::{sync::Arc, time::Instant};

    let load = Arc::new(LazyDynamicConfigLoad::new(None, None, None));
    load.admitted
        .store(true, std::sync::atomic::Ordering::Release);
    let before = Instant::now();
    drop(LoadCompletionGuard(Arc::clone(&load)));
    let after = Instant::now();
    let retry_at = {
        let completion = load.completion.lock();
        assert!(matches!(&completion.result, Some(Err(_))));
        completion.retry_at.unwrap()
    };
    assert!(retry_at >= before + Duration::from_millis(100));
    assert!(retry_at <= after + Duration::from_millis(200));
    // Completion is shared and immutable: a later completion must not replace
    // the failure or redraw the deadline observed by another waiter.
    load.complete(Ok(()), None);
    drop(LoadCompletionGuard(Arc::clone(&load)));
    let completion = load.completion.lock();
    assert!(matches!(&completion.result, Some(Err(_))));
    assert_eq!(completion.retry_at, Some(retry_at));
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test]
async fn successive_jobs_keep_revision_retry_history_and_recover() {
    use super::{LazyDynamicConfigLoad, StartLoadError};
    use crate::{SpecStore, Statsig, StatsigOptions, StatsigUser, interned_string::InternedString};
    use serde_json::json;
    use sha2::{Digest, Sha256};
    use std::{
        sync::{
            Arc,
            atomic::{AtomicBool, Ordering},
        },
        time::Instant,
    };
    use wiremock::{
        Mock, MockServer, Request, ResponseTemplate,
        matchers::{method, path},
    };

    const CONFIG_NAME: &str = "retrying_lazy_config";

    fn start(store: &Arc<SpecStore>) -> Arc<LazyDynamicConfigLoad> {
        store
            .try_start_dynamic_config_load(CONFIG_NAME, None)
            .map_err(StartLoadError::into_error)
            .unwrap()
    }

    let server = MockServer::builder().start().await;
    let body = serde_json::to_vec(&json!({"answer": "recovered"})).unwrap();
    let sha = Sha256::digest(&body)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    let blob_path = format!("/v1/dynamic_config_value/{sha}");
    let recover = Arc::new(AtomicBool::new(false));
    let response_gate = Arc::new((std::sync::Mutex::new(false), std::sync::Condvar::new()));
    Mock::given(method("GET"))
        .and(path(blob_path.clone()))
        .respond_with({
            let recover = Arc::clone(&recover);
            let response_gate = Arc::clone(&response_gate);
            let body = body.clone();
            move |_: &Request| {
                let (released, changed) = response_gate.as_ref();
                let (_released, timeout) = changed
                    .wait_timeout_while(released.lock().unwrap(), Duration::from_secs(5), |open| {
                        !*open
                    })
                    .unwrap();
                assert!(
                    !timeout.timed_out(),
                    "test did not release the blob response"
                );
                let response_body = if recover.load(Ordering::Acquire) {
                    body.clone()
                } else {
                    b"invalid".to_vec()
                };
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(response_body)
            }
        })
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/v2/download_config_specs"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({
            "dynamic_configs": {
                CONFIG_NAME: {
                    "type": "dynamic_config", "entity": "dynamic_config", "salt": "salt",
                    "enabled": true, "defaultValue": {"value": blob_path},
                    "remoteConfigMetadata": {
                        "sha256": sha, "byteLength": body.len(),
                        "contentType": "application/json", "compression": "none"
                    },
                    "rules": [], "idType": "userID", "version": 1,
                    "checksum": "1", "loadMode": "lazy"
                }
            },
            "feature_gates": {}, "layer_configs": {}, "condition_map": {},
            "experiment_to_layer": {}, "has_updates": true, "time": 1,
            "checksum": "retry-snapshot", "company_id": "retry-test", "response_format": "dcs-v2"
        })))
        .mount(&server)
        .await;
    Mock::given(method("POST"))
        .and(path("/v1/get_id_lists"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({})))
        .mount(&server)
        .await;
    let sdk = Statsig::new(
        "secret-lazy-retry-history-tests",
        Some(Arc::new(StatsigOptions {
            specs_url: Some(format!("{}/v2/download_config_specs", server.uri())),
            id_lists_url: Some(format!("{}/v1/get_id_lists", server.uri())),
            remote_config_value_source_url: Some(server.uri()),
            enable_lazy_load_dc_to_lazy_load: Some(true),
            disable_all_logging: Some(true),
            disable_disk_access: Some(true),
            ..Default::default()
        })),
    );
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    let config = store
        .load_data()
        .snapshot
        .dynamic_configs
        .get(&InternedString::from_str_ref(CONFIG_NAME))
        .unwrap()
        .deferred()
        .unwrap()
        .clone();
    let mut previous: Option<Arc<LazyDynamicConfigLoad>> = None;

    for (attempt, minimum_ms, maximum_ms) in [(1, 100, 200), (2, 200, 400), (3, 400, 800)] {
        *response_gate.0.lock().unwrap() = false;
        let before = Instant::now();
        let load = start(&store);
        if let Some(previous) = &previous {
            assert!(
                !Arc::ptr_eq(previous, &load),
                "expired failure needs a new job"
            );
        }
        assert!(Arc::ptr_eq(
            &config,
            &load.slot.as_ref().unwrap().upgrade().unwrap()
        ));
        // Hold the HTTP response until every caller has joined the pending job.
        let waiters = (0..16).map(|_| start(&store)).collect::<Vec<_>>();
        assert!(waiters.iter().all(|waiter| Arc::ptr_eq(waiter, &load)));
        assert!(load.completion.lock().result.is_none());
        *response_gate.0.lock().unwrap() = true;
        response_gate.1.notify_all();
        let results = tokio::time::timeout(
            Duration::from_secs(5),
            futures::future::join_all(waiters.iter().map(|waiter| waiter.wait())),
        )
        .await
        .unwrap();
        assert!(results.iter().all(Result::is_err));
        let after = Instant::now();
        let retry_at = load.completion.lock().retry_at.unwrap();
        assert!(retry_at >= before + Duration::from_millis(minimum_ms));
        assert!(retry_at <= after + Duration::from_millis(maximum_ms));
        assert_eq!(config.load_state.lock().attempts, attempt);

        // Control only the deadline to exercise both sides of cooldown without
        // sleeps or dependence on how quickly the test runner schedules us.
        load.completion.lock().retry_at = Some(Instant::now() + Duration::from_secs(60));
        for _ in 0..16 {
            let joined = start(&store);
            assert!(Arc::ptr_eq(&load, &joined));
            assert!(joined.wait().await.is_err());
        }
        assert_eq!(config.load_state.lock().attempts, attempt);
        assert_eq!(
            server
                .received_requests()
                .await
                .unwrap()
                .iter()
                .filter(|request| request.url.path() == blob_path)
                .count(),
            attempt as usize
        );
        load.completion.lock().retry_at = Some(Instant::now() - Duration::from_secs(1));
        previous = Some(load);
    }

    recover.store(true, Ordering::Release);
    let recovered = start(&store);
    assert!(!Arc::ptr_eq(previous.as_ref().unwrap(), &recovered));
    tokio::time::timeout(Duration::from_secs(5), recovered.wait())
        .await
        .unwrap()
        .unwrap();
    assert_eq!(config.load_state.lock().attempts, 0);
    assert!(recovered.completion.lock().retry_at.is_none());
    assert!(Arc::ptr_eq(&start(&store), &recovered));
    assert_eq!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .value
            .get("answer"),
        Some(&json!("recovered"))
    );
    assert_eq!(
        server
            .received_requests()
            .await
            .unwrap()
            .iter()
            .filter(|request| request.url.path() == blob_path)
            .count(),
        4
    );
    sdk.shutdown().await.unwrap();
}

#[cfg(not(feature = "custom_network_provider"))]
#[test]
fn shared_load_telemetry_allows_logger_reentry() {
    rusty_fork::fork(
        rusty_fork::rusty_fork_test_name!(shared_load_telemetry_allows_logger_reentry),
        rusty_fork::rusty_fork_id!(),
        |_| {},
        |child, _| {
            assert!(
                child
                    .wait_timeout(Duration::from_secs(10))
                    .unwrap()
                    .expect("logger reentry must not hang")
                    .success()
            );
        },
        check_logger_reentry,
    )
    .unwrap();
}

#[cfg(not(feature = "custom_network_provider"))]
fn check_logger_reentry() {
    use super::{DeferredConfig, LazyConfigResolver, LazyDynamicConfigLoad};
    use crate::{
        SpecStore, StatsigOptions, StatsigRuntime,
        interned_string::InternedString,
        observability::ops_stats::OpsStatsForInstance,
        output_logger::{
            LogLevel, OutputLogProvider, initialize_output_logger, shutdown_output_logger,
        },
        specs_response::specs_hash_map::SpecPointer,
    };
    use serde_json::json;
    use std::sync::{
        Arc, Weak,
        atomic::{AtomicBool, Ordering},
    };

    struct Reenter {
        store: Weak<SpecStore>,
        config: Weak<DeferredConfig>,
        attempted: AtomicBool,
        blocked: AtomicBool,
        reentered: AtomicBool,
    }
    impl OutputLogProvider for Reenter {
        fn initialize(&self) {}
        fn shutdown(&self) {}
        fn debug(&self, _: &str, _: String) {}
        fn info(&self, _: &str, _: String) {}
        fn error(&self, _: &str, _: String) {}
        fn warn(&self, tag: &str, _: String) {
            if tag != "OpsStats Message Queue" || self.attempted.swap(true, Ordering::SeqCst) {
                return;
            }
            let config = self.config.upgrade().unwrap();
            // Fail without hanging if the callback still holds the revision lock.
            let Some(guard) = config.load_state.try_lock() else {
                self.blocked.store(true, Ordering::SeqCst);
                return;
            };
            drop(guard);
            let store = self.store.upgrade().unwrap();
            self.reentered.store(
                store.try_start_dynamic_config_load("lazy", None).is_ok(),
                Ordering::SeqCst,
            );
        }
    }

    let options = StatsigOptions {
        enable_lazy_load_dc_to_lazy_load: Some(true),
        disable_disk_access: Some(true),
        disable_all_logging: Some(true),
        ..Default::default()
    };
    let runtime = StatsigRuntime::get_runtime();
    let mut store = SpecStore::new(
        "secret-logger-test",
        "logger-test".into(),
        runtime,
        Arc::default(),
        Some(&options),
    );
    // An enabled sender with no receivers reproduces dropped-runtime telemetry.
    store.lazy_config_resolver = Some(LazyConfigResolver::new(
        "secret-logger-test",
        &options,
        Arc::new(OpsStatsForInstance::new()),
    ));
    let store = Arc::new(store);
    let pointer = SpecPointer::from_deferred(DeferredConfig::from_json(&json!({
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": true,
        "salt": "salt", "idType": "userID", "version": 1, "checksum": "1",
        "loadMode": "lazy", "defaultValue": {"value": "/v1/dynamic_config_value/placeholder"},
        "remoteConfigMetadata": {"sha256": "a".repeat(64), "byteLength": 2,
            "contentType": "application/json", "compression": "none"}, "rules": []
    }).to_string()).unwrap());
    let config = pointer.deferred().unwrap().clone();
    let existing = Arc::new(LazyDynamicConfigLoad::new(Some(&config), None, None));
    config.load_state.lock().shared_load = Some(Arc::clone(&existing));
    let mut data = store.load_data().as_ref().clone();
    let mut snapshot = data.snapshot.with_cursor(1, None).unwrap();
    snapshot
        .dynamic_configs
        .insert(InternedString::from_str_ref("lazy"), pointer);
    data.snapshot = Arc::new(snapshot);
    store.publish_data(data);
    let logger = Arc::new(Reenter {
        store: Arc::downgrade(&store),
        config: Arc::downgrade(&config),
        attempted: AtomicBool::new(false),
        blocked: AtomicBool::new(false),
        reentered: AtomicBool::new(false),
    });
    initialize_output_logger(&Some(LogLevel::Warn), Some(logger.clone()));
    let joined = store
        .try_start_dynamic_config_load("lazy", None)
        .map_err(super::StartLoadError::into_error)
        .unwrap();
    assert!(Arc::ptr_eq(&joined, &existing));
    assert!(!logger.blocked.load(Ordering::SeqCst));
    assert!(logger.reentered.load(Ordering::SeqCst));
    shutdown_output_logger();
    store.lazy_config_resolver.as_ref().unwrap().shutdown();
}
