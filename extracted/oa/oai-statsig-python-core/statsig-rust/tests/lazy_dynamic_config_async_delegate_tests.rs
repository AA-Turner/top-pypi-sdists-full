#![cfg(feature = "testing")]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{Statsig, StatsigUser};
use std::{sync::Arc, time::Duration};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for},
    mock_event_logging_adapter::MockEventLoggingAdapter,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

fn delegated_specs(selected: &Blob, unused: &Blob) -> Value {
    let parent = json!({
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": true,
        "salt": "parent", "idType": "userID", "version": 1, "checksum": "1",
        "defaultValue": {"answer": "parent-default"},
        "rules": [
            {"name": "unused", "id": "unused-rule", "salt": "unused", "idType": "userID", "passPercentage": 100,
             "returnValue": {"answer": "unused-rule-default"}, "conditions": ["unused-audience"],
             "configDelegate": "unused"},
            {"name": "selected", "id": "selected-rule", "salt": "selected", "idType": "userID", "passPercentage": 100,
             "returnValue": {"answer": "selected-rule-default"}, "conditions": [],
             "configDelegate": "selected"}
        ]
    });
    let mut specs = dcs(
        [
            (CONFIG_NAME, parent),
            ("selected", selected.config(Some("lazy"), 2)),
            ("unused", unused.config(Some("lazy"), 3)),
        ],
        1,
    );
    specs["condition_map"] = json!({
        "unused-audience": {
            "type": "user_field", "field": "userID", "idType": "userID", "operator": "any",
            "targetValue": ["unused-user"]
        }
    });
    specs
}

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

fn config_exposures(events: &MockEventLoggingAdapter) -> Vec<Value> {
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

#[tokio::test]
async fn removing_an_intermediate_delegate_during_leaf_load_returns_unavailable() {
    intermediate_removal_during_leaf_load(false).await;
}

#[tokio::test]
async fn removing_an_intermediate_mapping_during_leaf_load_returns_unavailable() {
    intermediate_removal_during_leaf_load(true).await;
}

async fn intermediate_removal_during_leaf_load(mapped: bool) {
    use statsig_rust::{SpecsSource, SpecsUpdate, networking::ResponseData};

    let server = MockServer::start().await;
    let leaf = Blob::new(json!({"answer": "leaf"}));
    let unused = Blob::new(json!({"answer": "unused"}));
    let mut specs = delegated_specs(&leaf, &unused);
    specs["dynamic_configs"]["leaf"] = specs["dynamic_configs"]["selected"].clone();
    specs["dynamic_configs"]["selected"] = json!({
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": true,
        "salt": "middle", "idType": "userID", "version": 1,
        "defaultValue": {}, "rules": [{"name": "leaf", "id": "leaf-rule",
            "salt": "leaf", "idType": "userID", "passPercentage": 100,
            "conditions": [], "configDelegate": "leaf", "returnValue": {}}]
    });
    if mapped {
        specs["dynamic_configs"][CONFIG_NAME]["rules"] = json!([]);
        specs["overrides"] = json!({CONFIG_NAME: [{"new_config_name": "selected",
            "rules": [{"rule_name": "always"}]}]});
        specs["override_rules"] = json!({"always": {"name": "always", "id": "always",
            "salt": "always", "passPercentage": 100, "returnValue": {},
            "conditions": [], "idType": "userID"}});
    }
    mount_dcs(&server, specs.clone()).await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();
    specs["dynamic_configs"]
        .as_object_mut()
        .unwrap()
        .remove("selected");
    specs["time"] = json!(2);
    specs["checksum"] = json!("snapshot-2");
    let store = sdk.get_context().spec_store;
    Mock::given(method("GET"))
        .and(path(leaf.path.clone()))
        .respond_with(move |_: &wiremock::Request| {
            // Publish the removal after hydration starts but before it completes.
            store
                .set_values(SpecsUpdate {
                    data: ResponseData::from_bytes(serde_json::to_vec(&specs).unwrap()),
                    source: SpecsSource::Bootstrap,
                    source_api: None,
                    received_at: 0,
                    has_updates: None,
                })
                .unwrap();
            ResponseTemplate::new(200)
                .set_body_bytes(leaf.body.clone())
                .insert_header("content-type", "application/json")
        })
        .expect(1)
        .mount(&server)
        .await;
    let result = sdk
        .get_dynamic_config_async(&StatsigUser::with_user_id("middle-removed"), CONFIG_NAME)
        .await;
    sdk.flush_events().await;
    let exposures = config_exposures(&events);
    assert!(result.details.is_blob_unavailable(), "{:?}", result.details);
    assert!(result.value.is_empty());
    assert_eq!(exposures.len(), 1);
    assert!(
        exposures
            .iter()
            .all(|event| event["metadata"]["ruleID"] != "selected-rule")
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn async_inline_parent_loads_only_its_selected_lazy_delegate() {
    let server = MockServer::builder().start().await;
    let selected = Blob::new(json!({"answer": "selected-delegate"}));
    let unused = Blob::new(json!({"answer": "unused-delegate"}));
    selected.mount(&server, Duration::ZERO).await;
    unused.mount(&server, Duration::ZERO).await;
    mount_dcs(&server, delegated_specs(&selected, &unused)).await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();
    assert_eq!(selected.requests(&server).await, 0);
    assert_eq!(unused.requests(&server).await, 0);

    let user = StatsigUser::with_user_id("delegated-user");
    let result = sdk.get_dynamic_config_async(&user, CONFIG_NAME).await;
    assert_eq!(result.value["answer"], "selected-delegate");
    assert_eq!(result.value.len(), 1);
    assert!(!result.details.is_blob_unavailable());
    assert_eq!(selected.requests(&server).await, 1);
    assert_eq!(unused.requests(&server).await, 0);

    #[cfg(feature = "ffi-support")]
    sdk.use_raw_dynamic_config_with_options_async(
        &StatsigUser::with_user_id("raw-delegated-user"),
        CONFIG_NAME,
        statsig_rust::DynamicConfigEvaluationOptions {
            disable_exposure_logging: true,
        },
        |raw| {
            assert_eq!(
                raw.value.unwrap().get_json().unwrap()["answer"],
                "selected-delegate"
            );
            assert!(!raw.details.is_blob_unavailable());
        },
    )
    .await;
    assert_eq!(selected.requests(&server).await, 1);
    sdk.flush_events().await;
    let exposures = config_exposures(&events);
    assert_eq!(exposures.len(), 1);
    assert_eq!(exposures[0]["metadata"]["config"], CONFIG_NAME);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn failed_lazy_delegate_returns_unavailable_without_parent_fallback() {
    let server = MockServer::builder().start().await;
    let selected = Blob::new(json!({"answer": "verified-delegate"}));
    let unused = Blob::new(json!({"answer": "unused-delegate"}));
    Mock::given(method("GET"))
        .and(path(selected.path.clone()))
        .respond_with(
            ResponseTemplate::new(200)
                .insert_header("content-type", "application/json")
                .set_body_bytes(b"{}".to_vec()),
        )
        .mount(&server)
        .await;
    unused.mount(&server, Duration::ZERO).await;
    mount_dcs(&server, delegated_specs(&selected, &unused)).await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();
    assert_eq!(selected.requests(&server).await, 0);

    let user = StatsigUser::with_user_id("failed-delegated-user");
    let result = sdk.get_dynamic_config_async(&user, CONFIG_NAME).await;
    assert!(result.details.is_blob_unavailable());
    assert!(result.value.is_empty());
    assert_eq!(
        result.get_typed_opt("answer", Some(json!("caller-default"))),
        Some(json!("caller-default"))
    );
    assert_eq!(selected.requests(&server).await, 1);
    assert_eq!(unused.requests(&server).await, 0);

    #[cfg(feature = "ffi-support")]
    sdk.use_raw_dynamic_config_with_options_async(&user, CONFIG_NAME, Default::default(), |raw| {
        assert!(raw.details.is_blob_unavailable());
        assert!(raw.value.is_none());
    })
    .await;
    sdk.flush_events().await;
    assert_eq!(
        config_exposures(&events).len(),
        if cfg!(feature = "ffi-support") { 2 } else { 1 }
    );
    assert_eq!(unused.requests(&server).await, 0);
    sdk.shutdown().await.unwrap();
}

#[cfg(feature = "ffi-support")]
#[tokio::test]
async fn raw_async_delegate_keeps_its_value_and_exposure_when_conversion_publishes_a_refresh() {
    use statsig_rust::{SpecsSource, SpecsUpdate, networking::ResponseData};

    let server = MockServer::builder().start().await;
    let selected = Blob::new(json!({"answer": "evaluated-version"}));
    let unused = Blob::new(json!({"answer": "unused-delegate"}));
    selected.mount(&server, Duration::ZERO).await;
    unused.mount(&server, Duration::ZERO).await;
    mount_dcs(&server, delegated_specs(&selected, &unused)).await;
    let (sdk, events) = sdk_with_logging(&server);
    sdk.initialize().await.unwrap();

    let mut refreshed = delegated_specs(&selected, &unused);
    refreshed["time"] = json!(2);
    refreshed["checksum"] = json!("snapshot-2");
    refreshed["dynamic_configs"][CONFIG_NAME]["version"] = json!(3);
    refreshed["dynamic_configs"][CONFIG_NAME]["checksum"] = json!("3");
    let selected_config = refreshed["dynamic_configs"]["selected"]
        .as_object_mut()
        .unwrap();
    selected_config.remove("remoteConfigMetadata");
    selected_config.insert(
        "defaultValue".into(),
        json!({"answer": "refreshed-version"}),
    );
    selected_config.insert("loadMode".into(), json!("eager"));
    selected_config.insert("version".into(), json!(3));
    selected_config.insert("checksum".into(), json!("3"));

    let user = StatsigUser::with_user_id("refresh-during-conversion");
    let (value, version) = sdk
        .use_raw_dynamic_config_with_options_async(&user, CONFIG_NAME, Default::default(), |raw| {
            sdk.get_context()
                .spec_store
                .set_values(SpecsUpdate {
                    data: ResponseData::from_bytes(serde_json::to_vec(&refreshed).unwrap()),
                    source: SpecsSource::Bootstrap,
                    source_api: None,
                    received_at: 0,
                    has_updates: None,
                })
                .unwrap();
            // Conversion still reads the successful old evaluation after the store changes.
            (raw.value.unwrap().get_json().unwrap(), raw.details.version)
        })
        .await;
    assert_eq!(value["answer"], "evaluated-version");
    assert_eq!(version, Some(1));
    sdk.flush_events().await;
    let exposures = config_exposures(&events);
    assert_eq!(exposures.len(), 1);
    assert_eq!(exposures[0]["metadata"]["configVersion"], "1");

    let current = sdk
        .get_dynamic_config_with_options_async(
            &user,
            CONFIG_NAME,
            statsig_rust::DynamicConfigEvaluationOptions {
                disable_exposure_logging: true,
            },
        )
        .await;
    assert_eq!(current.value["answer"], "refreshed-version");
    assert_eq!(current.details.version, Some(3));
    assert_eq!(selected.requests(&server).await, 1);
    assert_eq!(unused.requests(&server).await, 0);
    sdk.shutdown().await.unwrap();
}
