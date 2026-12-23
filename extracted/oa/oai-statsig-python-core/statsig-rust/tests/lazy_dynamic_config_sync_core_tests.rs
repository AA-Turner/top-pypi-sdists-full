#![cfg(feature = "testing")]

mod utils;

use serde_json::json;
use statsig_rust::{Statsig, StatsigUser};
use std::{
    sync::Arc,
    time::{Duration, Instant},
};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, HeldBlob, SDK_KEY, dcs, mount_dcs, options_for},
    mock_observability_client::MockObservabilityClient,
};
use wiremock::MockServer;

// These tests assert the process-wide downloader's request count and therefore
// avoid competing with one another for its eight network permits.
static SERIAL: tokio::sync::Mutex<()> = tokio::sync::Mutex::const_new(());

// Expected SDK contract, not an option supplied to the SDK under test.
const EXPECTED_SYNC_WAIT: Duration = Duration::from_millis(30);
const SCHEDULER_ALLOWANCE: Duration = Duration::from_millis(200);
const SLOW_BLOB_RESPONSE: Duration = Duration::from_secs(2);

async fn ready(sdk: &Statsig, name: &str) {
    tokio::time::timeout(Duration::from_secs(5), async {
        while sdk
            .get_context()
            .spec_store
            .is_dynamic_config_deferred_for_testing(name)
        {
            tokio::time::sleep(Duration::from_millis(2)).await;
        }
    })
    .await
    .unwrap();
}

fn outcomes(observer: &MockObservabilityClient, expected: &str) -> usize {
    observer
        .increment_calls
        .lock()
        .unwrap()
        .iter()
        .filter(|(name, _, tags)| {
            name == "statsig.sdk.lazy_dynamic_config.count"
                && tags
                    .as_ref()
                    .and_then(|tags| tags.get("outcome"))
                    .is_some_and(|outcome| outcome == expected)
        })
        .count()
}

fn jobs(observer: &MockObservabilityClient) -> usize {
    outcomes(observer, "job_started")
}

async fn wait_for_outcome(observer: &MockObservabilityClient, outcome: &str, count: usize) {
    // OpsStats queues metrics for an asynchronous observer task. The getter
    // returning does not imply its outcome has reached the observer yet.
    tokio::time::timeout(Duration::from_secs(2), async {
        while outcomes(observer, outcome) < count {
            tokio::time::sleep(Duration::from_millis(2)).await;
        }
    })
    .await
    .unwrap_or_else(|_| panic!("expected {count} lazy config {outcome} outcomes"));
    assert_eq!(outcomes(observer, outcome), count);
}

async fn wait_for_jobs(observer: &MockObservabilityClient, count: usize) {
    wait_for_outcome(observer, "job_started", count).await;
}

fn assert_cold_read_is_bounded(sdk: &Statsig, name: &str) {
    let started = Instant::now();
    let value = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), name);
    assert!(value.details.is_blob_unavailable());
    assert!(value.value.is_empty());
    // The response fixtures take longer than the fixed wait. Keep a broad upper
    // allowance for scheduler jitter while proving the call does not await I/O.
    assert!(started.elapsed() < EXPECTED_SYNC_WAIT + SCHEDULER_ALLOWANCE);
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn fixed_wait_returns_invalid_while_the_same_job_finishes() {
    let _serial = SERIAL.lock().await;
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "ready"}));
    blob.mount(&server, SLOW_BLOB_RESPONSE).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let started = Instant::now();
    assert_cold_read_is_bounded(&sdk, CONFIG_NAME);
    assert!(started.elapsed() >= EXPECTED_SYNC_WAIT);
    ready(&sdk, CONFIG_NAME).await;
    let started = Instant::now();
    let warm = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
    assert_eq!(warm.value.get("answer"), Some(&json!("ready")));
    assert!(started.elapsed() < SCHEDULER_ALLOWANCE);
    assert_eq!(blob.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn refresh_during_background_loading_never_publishes_the_old_value() {
    let _serial = SERIAL.lock().await;
    let server = MockServer::builder().start().await;
    let first = Blob::new(json!({"answer": "old"}));
    let mut held = HeldBlob::new(&first).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, first.config(Some("lazy"), 1))], 1),
    )
    .await;
    let mut options = options_for(&server);
    Arc::make_mut(&mut options).remote_config_value_source_url = Some(held.uri.clone());
    let sdk = Statsig::new(SDK_KEY, Some(options));
    sdk.initialize().await.unwrap();
    assert_cold_read_is_bounded(&sdk, CONFIG_NAME);
    held.wait_for_request().await;
    let store = sdk.get_context().spec_store;
    let mut old_load = Box::pin(store.resolve_dynamic_config_for_testing(CONFIG_NAME));
    assert!(futures::poll!(old_load.as_mut()).is_pending());

    // Publish a ready replacement before allowing the old request to finish.
    // The obsolete completion must never overwrite the new snapshot's value.
    let mut second = first.config(Some("eager"), 2);
    second
        .as_object_mut()
        .unwrap()
        .remove("remoteConfigMetadata");
    second["defaultValue"] = json!({"answer": "new"});
    store
        .set_values(statsig_rust::SpecsUpdate {
            data: statsig_rust::networking::ResponseData::from_bytes(
                serde_json::to_vec(&dcs([(CONFIG_NAME, second)], 2)).unwrap(),
            ),
            source: statsig_rust::SpecsSource::Bootstrap,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();
    let user = StatsigUser::with_user_id("test");
    assert_eq!(
        sdk.get_dynamic_config(&user, CONFIG_NAME).value["answer"],
        json!("new")
    );
    held.finish().await;
    let _ = tokio::time::timeout(Duration::from_secs(5), old_load)
        .await
        .expect("the obsolete load completes");
    assert_eq!(
        sdk.get_dynamic_config(&user, CONFIG_NAME).value["answer"],
        json!("new")
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn cold_parent_and_selected_delegate_each_return_invalid_until_ready() {
    let _serial = SERIAL.lock().await;
    let server = MockServer::builder().start().await;
    let parent = Blob::new(json!({"answer": "parent-default"}));
    let selected = Blob::new(json!({"answer": "selected"}));
    parent.mount(&server, SLOW_BLOB_RESPONSE).await;
    selected.mount(&server, SLOW_BLOB_RESPONSE).await;
    let mut parent_spec = parent.config(Some("lazy"), 1);
    parent_spec["rules"] = json!([{
        "name": "delegate", "id": "delegate", "salt": "delegate", "passPercentage": 100,
        "returnValue": {}, "conditions": [], "configDelegate": "target", "idType": "userID"
    }]);
    mount_dcs(
        &server,
        dcs(
            [
                (CONFIG_NAME, parent_spec),
                ("target", selected.config(Some("lazy"), 1)),
            ],
            1,
        ),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    assert_cold_read_is_bounded(&sdk, CONFIG_NAME);
    ready(&sdk, CONFIG_NAME).await;
    assert_eq!(selected.requests(&server).await, 0);
    // A ready parent must not fall back to its own value while the selected
    // target is still loading. The second bounded read starts that target.
    assert_cold_read_is_bounded(&sdk, CONFIG_NAME);
    ready(&sdk, "target").await;
    let value = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
    assert_eq!(value.value.get("answer"), Some(&json!("selected")));
    assert_eq!(parent.requests(&server).await, 1);
    assert_eq!(selected.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn repeated_bounded_sync_reads_start_one_job() {
    let _serial = SERIAL.lock().await;
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "loaded"}));
    let mut held = HeldBlob::new(&blob).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let observer = Arc::new(MockObservabilityClient::new());
    let observer_trait: Arc<dyn statsig_rust::ObservabilityClient> = observer.clone();
    let mut options = options_for(&server);
    let options_mut = Arc::make_mut(&mut options);
    options_mut.remote_config_value_source_url = Some(held.uri.clone());
    options_mut.sdk_instance_id = Some("lazy-sync-one-job".into());
    options_mut.observability_client = Some(Arc::downgrade(&observer_trait));
    let sdk = Statsig::new(SDK_KEY, Some(options));
    sdk.initialize().await.unwrap();
    assert!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .value
            .is_empty()
    );
    held.wait_for_request().await;
    wait_for_jobs(&observer, 1).await;
    assert_cold_read_is_bounded(&sdk, CONFIG_NAME);
    wait_for_outcome(&observer, "shared_wait", 1).await;
    held.finish().await;
    ready(&sdk, CONFIG_NAME).await;
    assert_eq!(jobs(&observer), 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn saturated_sync_admission_declines_a_ninth_job_and_keeps_existing_jobs() {
    let _serial = SERIAL.lock().await;
    let server = MockServer::builder().start().await;
    let names = [
        "one", "two", "three", "four", "five", "six", "seven", "eight", "ninth",
    ];
    let mut blobs = Vec::new();
    let mut configs = Vec::new();
    for name in names {
        let blob = Blob::new(json!({"answer": name}));
        configs.push((name, blob.config(Some("lazy"), 1)));
        blobs.push(blob);
    }
    let mut held = HeldBlob::new_many(&blobs[..8]).await;
    mount_dcs(&server, dcs(configs, 1)).await;
    let observer = Arc::new(MockObservabilityClient::new());
    let observer_trait: Arc<dyn statsig_rust::ObservabilityClient> = observer.clone();
    let mut options = options_for(&server);
    let options_mut = Arc::make_mut(&mut options);
    options_mut.remote_config_value_source_url = Some(held.uri.clone());
    options_mut.sdk_instance_id = Some("lazy-sync-capacity".into());
    options_mut.observability_client = Some(Arc::downgrade(&observer_trait));
    let sdk = Statsig::new(SDK_KEY, Some(options));
    sdk.initialize().await.unwrap();
    // Hold all eight responses until both admission outcomes are observed.
    // No wall-clock response delay can free capacity while this is asserted.
    std::thread::scope(|scope| {
        for &name in &names[..8] {
            let sdk = &sdk;
            scope.spawn(move || {
                assert!(
                    sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), name)
                        .value
                        .is_empty()
                );
            });
        }
    });
    held.wait_for_request().await;
    wait_for_jobs(&observer, 8).await;
    assert_cold_read_is_bounded(&sdk, "ninth");
    wait_for_outcome(&observer, "capacity", 1).await;
    // An existing job remains joinable even though a new job is rejected.
    assert!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), "one")
            .value
            .is_empty()
    );
    wait_for_outcome(&observer, "shared_wait", 1).await;
    assert_eq!(jobs(&observer), 8);
    assert!(
        sdk.get_context()
            .spec_store
            .is_dynamic_config_deferred_for_testing("ninth")
    );
    held.finish().await;
    for name in &names[..8] {
        ready(&sdk, name).await;
        assert_eq!(
            sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), name)
                .value["answer"],
            json!(name)
        );
    }
    sdk.shutdown().await.unwrap();
}

#[cfg(feature = "ffi-support")]
#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn bulk_cold_configs_share_one_sync_deadline_and_keep_downloads_running() {
    use statsig_rust::BulkEvaluationOptions;
    let _serial = SERIAL.lock().await;
    let server = MockServer::start().await;
    let names = [
        "cold0", "cold1", "cold2", "cold3", "cold4", "cold5", "cold6", "cold7",
    ];
    let blobs: Vec<_> = names
        .iter()
        .map(|name| Blob::new(json!({"answer": name})))
        .collect();
    for blob in &blobs {
        blob.mount(&server, SLOW_BLOB_RESPONSE).await;
    }
    mount_dcs(
        &server,
        dcs(
            names
                .into_iter()
                .zip(blobs.iter().map(|blob| blob.config(Some("lazy"), 1))),
            1,
        ),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let options = BulkEvaluationOptions {
        feature_gate_filter: Some(vec![]),
        dynamic_config_filter: Some(names.iter().map(|name| name.to_string()).collect()),
        experiment_filter: Some(vec![]),
        layer_filter: Some(vec![]),
        ..Default::default()
    };
    let user = StatsigUser::with_user_id("bulk");
    let started = Instant::now();
    let result = sdk.bulk_evaluate_with_delayed_exposures(&user, options.clone());
    let elapsed = started.elapsed();
    assert!(elapsed >= EXPECTED_SYNC_WAIT);
    assert!(
        elapsed < Duration::from_millis(150),
        "{elapsed:?}: waits must not add up across eight configs"
    );
    assert_eq!(result.dynamic_configs.len(), 8);
    for config in result.dynamic_configs.values() {
        assert!(config.value.is_empty());
        assert!(config.common.details.is_blob_unavailable());
        // This fixture disables all logging, including delayed exposures.
        assert!(config.common.exposure_token.is_none());
    }
    for name in names {
        ready(&sdk, name).await;
    }
    let ready = sdk.bulk_evaluate_with_delayed_exposures(&user, options);
    for (name, blob) in names.into_iter().zip(blobs) {
        assert_eq!(ready.dynamic_configs[name].value["answer"], json!(name));
        assert_eq!(blob.requests(&server).await, 1);
    }
    sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn binding_wait_hook_skips_eager_and_warm_config_reads() {
    use std::sync::atomic::{AtomicUsize, Ordering};
    static WAITS: AtomicUsize = AtomicUsize::new(0);
    fn wait(operation: &mut (dyn FnMut() + Send)) {
        WAITS.fetch_add(1, Ordering::SeqCst);
        operation();
    }
    let _serial = SERIAL.lock().await;
    let server = MockServer::start().await;
    let blob = Blob::new(json!({"answer": "ready"}));
    blob.mount(&server, SLOW_BLOB_RESPONSE).await;
    let mut eager = blob.config(Some("eager"), 1);
    eager
        .as_object_mut()
        .unwrap()
        .remove("remoteConfigMetadata");
    eager["defaultValue"] = json!({"answer": "inline"});
    mount_dcs(
        &server,
        dcs(
            [
                (CONFIG_NAME, blob.config(Some("lazy"), 1)),
                ("eager", eager),
            ],
            1,
        ),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.set_io_wait(wait);
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("hook");
    for _ in 0..100 {
        assert_eq!(
            sdk.get_dynamic_config(&user, "eager").value["answer"],
            json!("inline")
        );
    }
    assert_eq!(WAITS.load(Ordering::SeqCst), 0);
    assert_cold_read_is_bounded(&sdk, CONFIG_NAME);
    assert_eq!(WAITS.load(Ordering::SeqCst), 1);
    ready(&sdk, CONFIG_NAME).await;
    for _ in 0..100 {
        assert_eq!(
            sdk.get_dynamic_config(&user, CONFIG_NAME).value["answer"],
            json!("ready")
        );
    }
    assert_eq!(WAITS.load(Ordering::SeqCst), 1);
    sdk.shutdown().await.unwrap();
}
