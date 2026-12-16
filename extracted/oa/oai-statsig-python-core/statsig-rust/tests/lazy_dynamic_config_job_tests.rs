#![cfg(feature = "testing")]

mod utils;

use serde_json::json;
use statsig_rust::{Statsig, StatsigUser};
use std::{sync::Arc, time::Duration};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for},
    mock_observability_client::MockObservabilityClient,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

async fn download_started(blob: &Blob, server: &MockServer) {
    tokio::time::timeout(Duration::from_secs(2), async {
        while blob.requests(server).await == 0 {
            tokio::time::sleep(Duration::from_millis(2)).await;
        }
    })
    .await
    .unwrap();
}

#[tokio::test]
async fn cancelling_waiters_does_not_cancel_the_shared_config_job() {
    for keep_waiter in [false, true] {
        let server = MockServer::builder().start().await;
        let blob = Blob::new(json!({"answer": "shared"}));
        blob.mount(&server, Duration::from_millis(80)).await;
        mount_dcs(
            &server,
            dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
        )
        .await;
        let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
        sdk.initialize().await.unwrap();
        let store = sdk.get_context().spec_store;
        let cancelled = tokio::spawn({
            let store = Arc::clone(&store);
            async move { store.resolve_dynamic_config_for_testing(CONFIG_NAME).await }
        });
        download_started(&blob, &server).await;
        cancelled.abort();
        assert!(cancelled.await.unwrap_err().is_cancelled());
        if keep_waiter {
            store
                .resolve_dynamic_config_for_testing(CONFIG_NAME)
                .await
                .unwrap();
        } else {
            tokio::time::timeout(Duration::from_secs(2), async {
                while store.is_dynamic_config_deferred_for_testing(CONFIG_NAME) {
                    tokio::time::sleep(Duration::from_millis(2)).await;
                }
            })
            .await
            .unwrap();
        }
        assert_eq!(blob.requests(&server).await, 1);
        assert_eq!(
            sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
                .value
                .get("answer"),
            Some(&json!("shared"))
        );
        sdk.shutdown().await.unwrap();
    }
}

fn started_jobs(observer: &MockObservabilityClient) -> usize {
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
                    .is_some_and(|outcome| outcome == "job_started")
        })
        .count()
}

#[tokio::test]
async fn failure_backoff_reuses_the_completed_job() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "expected"}));
    Mock::given(method("GET"))
        .and(path(blob.path.clone()))
        .respond_with(ResponseTemplate::new(200).set_body_string("invalid"))
        .mount(&server)
        .await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let observer = Arc::new(MockObservabilityClient::new());
    let observer_trait: Arc<dyn statsig_rust::ObservabilityClient> = observer.clone();
    let mut options = options_for(&server);
    let options_mut = Arc::make_mut(&mut options);
    options_mut.sdk_instance_id = Some("lazy-job-backoff".into());
    options_mut.observability_client = Some(Arc::downgrade(&observer_trait));
    let sdk = Statsig::new(SDK_KEY, Some(options));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    assert!(
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .is_err()
    );
    for _ in 0..100 {
        assert!(
            store
                .resolve_dynamic_config_for_testing(CONFIG_NAME)
                .await
                .is_err()
        );
    }
    assert_eq!(blob.requests(&server).await, 1);
    tokio::time::timeout(Duration::from_secs(2), async {
        while started_jobs(&observer) == 0 {
            tokio::time::sleep(Duration::from_millis(2)).await;
        }
    })
    .await
    .unwrap();
    assert_eq!(started_jobs(&observer), 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn shutdown_settles_inflight_and_admission_waiters() {
    let names = [
        "one", "two", "three", "four", "five", "six", "seven", "eight", "queued",
    ];
    let server = MockServer::builder().start().await;
    let mut configs = Vec::new();
    let mut blobs = Vec::new();
    for name in names {
        let blob = Blob::new(json!({"answer": name}));
        blob.mount(&server, Duration::from_secs(1)).await;
        configs.push((name, blob.config(Some("lazy"), 1)));
        blobs.push(blob);
    }
    mount_dcs(&server, dcs(configs, 1)).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    let mut waiting = Vec::new();
    for name in names {
        waiting.push(tokio::spawn({
            let store = Arc::clone(&store);
            async move { store.resolve_dynamic_config_for_testing(name).await }
        }));
    }
    tokio::time::timeout(Duration::from_secs(2), async {
        loop {
            let mut count = 0;
            for blob in &blobs {
                count += blob.requests(&server).await;
            }
            if count >= 8 {
                assert_eq!(count, 8);
                break;
            }
            tokio::time::sleep(Duration::from_millis(2)).await;
        }
    })
    .await
    .unwrap();
    sdk.shutdown().await.unwrap();
    tokio::time::timeout(Duration::from_secs(1), async {
        for waiter in waiting {
            assert!(waiter.await.unwrap().is_err());
        }
    })
    .await
    .unwrap();
}
