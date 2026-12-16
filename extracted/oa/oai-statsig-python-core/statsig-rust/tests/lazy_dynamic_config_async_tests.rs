#![cfg(feature = "testing")]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{
    DynamicConfigEvaluationOptions, SpecsSource, SpecsUpdate, Statsig, StatsigUser,
    networking::ResponseData,
};
use std::{sync::Arc, time::Duration};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for},
    mock_event_logging_adapter::MockEventLoggingAdapter,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

fn sdk_with_logging(server: &MockServer) -> (Statsig, Arc<MockEventLoggingAdapter>) {
    let events = Arc::new(MockEventLoggingAdapter::new_with_background_flush(false));
    let mut options = options_for(server);
    let options_mut = Arc::make_mut(&mut options);
    options_mut.disable_all_logging = Some(false);
    options_mut.disable_remote_telemetry = Some(true);
    options_mut.disable_country_lookup = Some(true);
    options_mut.event_logging_adapter = Some(events.clone());
    (Statsig::new(SDK_KEY, Some(options)), events)
}

fn exposures(events: &MockEventLoggingAdapter) -> Vec<Value> {
    events
        .logged_payloads
        .lock()
        .unwrap()
        .iter()
        .flat_map(|payload| payload.events.as_array().unwrap().iter())
        .filter(|event| event["eventName"] == "statsig::config_exposure")
        .cloned()
        .collect()
}

fn publish(sdk: &Statsig, body: Value) {
    sdk.get_context()
        .spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&body).unwrap()),
            source: SpecsSource::Bootstrap,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();
}

async fn wait_for_download(blob: &Blob, server: &MockServer) {
    tokio::time::timeout(Duration::from_secs(2), async {
        while blob.requests(server).await == 0 {
            tokio::time::sleep(Duration::from_millis(2)).await;
        }
    })
    .await
    .unwrap();
}

#[tokio::test]
async fn concurrent_async_reads_share_one_load_and_preserve_exposure_options() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "loaded", "nested": {"enabled": true}}));
    blob.mount(&server, Duration::from_millis(40)).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();
    assert_eq!(blob.requests(&server).await, 0);
    let first_user = StatsigUser::with_user_id("first");
    let second_user = StatsigUser::with_user_id("second");
    let (first, second) = tokio::join!(
        sdk.get_dynamic_config_async(&first_user, CONFIG_NAME),
        sdk.get_dynamic_config_with_options_async(
            &second_user,
            CONFIG_NAME,
            DynamicConfigEvaluationOptions {
                disable_exposure_logging: true
            }
        ),
    );
    assert_eq!(first.value, second.value);
    assert_eq!(first.value["answer"], "loaded");
    assert!(!first.details.is_blob_unavailable());
    assert_eq!(blob.requests(&server).await, 1);
    let cached = sdk.get_dynamic_config_async(&first_user, CONFIG_NAME).await;
    assert_eq!(first.value, cached.value);
    assert_eq!(blob.requests(&server).await, 1);
    sdk.flush_events().await;
    assert_eq!(exposures(&events).len(), 1);
    #[cfg(feature = "ffi-support")]
    sdk.use_raw_dynamic_config_with_options_async(
        &second_user,
        CONFIG_NAME,
        DynamicConfigEvaluationOptions {
            disable_exposure_logging: true,
        },
        |raw| {
            assert_eq!(raw.value.unwrap().get_json().unwrap()["answer"], "loaded");
            assert!(!raw.details.is_blob_unavailable());
        },
    )
    .await;
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn async_mapping_resolves_only_the_selected_target() {
    let server = MockServer::builder().start().await;
    let original = Blob::new(json!({"answer": "original"}));
    let selected = Blob::new(json!({"answer": "selected"}));
    let unused = Blob::new(json!({"answer": "unused"}));
    for blob in [&original, &selected, &unused] {
        blob.mount(&server, Duration::ZERO).await;
    }
    let mut body = dcs(
        [
            (CONFIG_NAME, original.config(Some("lazy"), 1)),
            ("selected", selected.config(Some("lazy"), 1)),
            ("unused", unused.config(Some("lazy"), 1)),
        ],
        1,
    );
    body["overrides"] = json!({CONFIG_NAME: [
        {"new_config_name": "unused", "rules": [{"rule_name": "never"}]},
        {"new_config_name": "selected", "rules": [{"rule_name": "always"}]}
    ]});
    body["override_rules"] = json!({
        "never": {"name":"never","id":"never","salt":"salt","passPercentage":0,"returnValue":{},"conditions":[],"idType":"userID"},
        "always": {"name":"always","id":"always","salt":"salt","passPercentage":100,"returnValue":{},"conditions":[],"idType":"userID"}
    });
    mount_dcs(&server, body).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let result = sdk
        .get_dynamic_config_async(&StatsigUser::with_user_id("user"), CONFIG_NAME)
        .await;
    assert_eq!(result.value["answer"], "selected");
    assert_eq!(selected.requests(&server).await, 1);
    assert_eq!(unused.requests(&server).await, 0);
    assert_eq!(original.requests(&server).await, 0);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn failed_async_load_returns_defaults_and_preserves_exposure() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "expected"}));
    Mock::given(method("GET"))
        .and(path(blob.path.clone()))
        .respond_with(ResponseTemplate::new(200).set_body_string("{}"))
        .mount(&server)
        .await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("failed");
    for _ in 0..2 {
        let result = sdk.get_dynamic_config_async(&user, CONFIG_NAME).await;
        assert!(result.value.is_empty());
        assert!(result.details.is_blob_unavailable());
        assert_eq!(
            result.get_typed_opt("answer", Some(json!("fallback"))),
            Some(json!("fallback"))
        );
    }
    assert_eq!(blob.requests(&server).await, 1);
    sdk.flush_events().await;
    assert_eq!(exposures(&events).len(), 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn async_read_retries_the_current_version_after_refresh() {
    let server = MockServer::builder().start().await;
    let old = Blob::new(json!({"answer": "old"}));
    let new = Blob::new(json!({"answer": "new"}));
    old.mount(&server, Duration::from_millis(80)).await;
    new.mount(&server, Duration::ZERO).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, old.config(Some("lazy"), 1))], 1),
    )
    .await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("refresh");
    let (result, ()) = tokio::join!(sdk.get_dynamic_config_async(&user, CONFIG_NAME), async {
        wait_for_download(&old, &server).await;
        publish(&sdk, dcs([(CONFIG_NAME, new.config(Some("lazy"), 2))], 2));
    });
    assert_eq!(result.value["answer"], "new");
    assert_eq!(result.details.version, Some(2));
    assert_eq!(old.requests(&server).await, 1);
    assert_eq!(new.requests(&server).await, 1);
    sdk.flush_events().await;
    let logged = exposures(&events);
    assert_eq!(logged.len(), 1);
    assert_eq!(logged[0]["metadata"]["configVersion"], "2");
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn deletion_during_async_load_returns_unavailable_and_preserves_exposure() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "deleted"}));
    blob.mount(&server, Duration::from_millis(60)).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("deleted");
    let (result, ()) = tokio::join!(sdk.get_dynamic_config_async(&user, CONFIG_NAME), async {
        wait_for_download(&blob, &server).await;
        publish(&sdk, dcs([], 2));
    });
    assert!(result.details.is_blob_unavailable());
    assert!(result.value.is_empty());
    sdk.flush_events().await;
    assert_eq!(exposures(&events).len(), 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn async_getter_preserves_eager_disabled_behavior_and_local_overrides() {
    for enabled in [false, true] {
        let server = MockServer::builder().start().await;
        let blob = Blob::new(json!({"answer": "remote"}));
        blob.mount(&server, Duration::ZERO).await;
        mount_dcs(
            &server,
            dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
        )
        .await;
        let mut options = options_for(&server);
        Arc::make_mut(&mut options).enable_lazy_load_dc_to_lazy_load = Some(enabled);
        let sdk = Statsig::new(SDK_KEY, Some(options));
        sdk.initialize().await.unwrap();
        assert_eq!(blob.requests(&server).await, usize::from(!enabled));
        sdk.override_dynamic_config(
            CONFIG_NAME,
            [("answer".into(), json!("override"))].into(),
            None,
        );
        let result = sdk
            .get_dynamic_config_async(&StatsigUser::with_user_id("override"), CONFIG_NAME)
            .await;
        assert_eq!(result.value["answer"], "override");
        assert_eq!(blob.requests(&server).await, usize::from(!enabled));
        sdk.remove_dynamic_config_override(CONFIG_NAME, None);
        let result = sdk
            .get_dynamic_config_async(&StatsigUser::with_user_id("remote"), CONFIG_NAME)
            .await;
        assert_eq!(result.value["answer"], "remote");
        assert_eq!(blob.requests(&server).await, 1);
        sdk.shutdown().await.unwrap();
    }
}
