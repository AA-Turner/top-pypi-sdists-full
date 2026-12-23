#![cfg(feature = "testing")]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{SpecsSource, SpecsUpdate, Statsig, StatsigUser, networking::ResponseData};
use std::{sync::Arc, time::Duration};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for},
    mock_event_logging_adapter::MockEventLoggingAdapter,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

const PARTIAL_REASON: &str = ":PartialEvaluation:IdListUnavailable";

fn rule(name: &str, conditions: &[&str], value: Value) -> Value {
    json!({
        "name": name, "id": name, "idType": "userID", "passPercentage": 100,
        "conditions": conditions, "returnValue": value,
    })
}

fn missing_list() -> Value {
    json!({
        "type": "unit_id", "operator": "in_segment_list", "idType": "userID",
        "targetValue": "unavailable_members",
    })
}

fn mapped_snapshot(blob: &Blob) -> Value {
    let mut config = blob.config(Some("lazy"), 17);
    config["servedVersion"] = json!(16);
    let mut target = config.clone();
    target
        .as_object_mut()
        .unwrap()
        .remove("remoteConfigMetadata");
    target["defaultValue"] = json!({"limit": 100});
    target["rules"] = json!([rule("target-rule", &["target-gate"], json!({"limit": 200}))]);
    let mut body = dcs([(CONFIG_NAME, config), ("target", target)], 17);
    body["condition_map"] = json!({
        "missing": missing_list(),
        "target-gate": {"type": "pass_gate", "targetValue": "target-gate", "idType": "userID"},
    });
    body["feature_gates"] = json!({"target-gate": {
        "name": "target-gate", "type": "feature_gate", "entity": "feature_gate",
        "enabled": true, "salt": "target", "idType": "userID",
        "defaultValue": true, "rules": [],
    }});
    body["overrides"] = json!({CONFIG_NAME: [{
        "new_config_name": "target", "rules": [{"rule_name": "mapping"}],
    }]});
    body["override_rules"] = json!({"mapping": rule("mapping", &["missing"], json!({}))});
    body
}

fn assert_real_default(config: &statsig_rust::statsig_types::DynamicConfig) {
    assert_eq!(json!(config.value), json!({"limit": 5}));
    assert_eq!(config.rule_id, "default");
    assert_eq!(config.details.version, Some(17));
    assert_eq!(config.details.served_version, Some(16));
    assert!(config.details.reason.ends_with(PARTIAL_REASON));
    let evaluation = config.__evaluation.as_ref().unwrap();
    assert!(evaluation.base.secondary_exposures.is_empty());
}

#[tokio::test]
async fn uncertain_mapping_keeps_the_lazy_default_unavailable_until_it_is_loaded() {
    let server = MockServer::start().await;
    let blob = Blob::new(json!({"limit": 5}));
    // Keep the default unresolved beyond the synchronous getter's 30 ms budget.
    blob.mount(&server, Duration::from_secs(2)).await;
    mount_dcs(&server, mapped_snapshot(&blob)).await;
    let events = Arc::new(MockEventLoggingAdapter::new_with_background_flush(false));
    let mut options = options_for(&server);
    let options_mut = Arc::make_mut(&mut options);
    options_mut.disable_all_logging = Some(false);
    options_mut.disable_remote_telemetry = Some(true);
    options_mut.disable_country_lookup = Some(true);
    options_mut.event_logging_adapter = Some(events.clone());
    let sdk = Statsig::new(SDK_KEY, Some(options));
    sdk.initialize().await.unwrap();
    assert_eq!(blob.requests(&server).await, 0);

    // Mapping recovery must not turn the deferred template's {} into a
    // successfully recognized default, or report the unselected target's gate.
    let pending = sdk.get_dynamic_config(&StatsigUser::with_user_id("before"), CONFIG_NAME);
    assert!(pending.details.is_blob_unavailable());
    assert!(pending.value.is_empty());
    assert!(
        pending
            .__evaluation
            .as_ref()
            .is_none_or(|evaluation| { evaluation.base.secondary_exposures.is_empty() })
    );
    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    let loaded = sdk.get_dynamic_config(&StatsigUser::with_user_id("after"), CONFIG_NAME);
    assert_real_default(&loaded);
    assert_eq!(blob.requests(&server).await, 1);

    sdk.flush_events().await;
    {
        let logged = events.logged_payloads.lock().unwrap();
        let exposures = logged
            .iter()
            .flat_map(|payload| payload.events.as_array().unwrap())
            .filter(|event| event["eventName"] == "statsig::config_exposure")
            .collect::<Vec<_>>();
        assert_eq!(exposures.len(), 2);
        for event in &exposures {
            assert_eq!(event["metadata"]["config"], CONFIG_NAME);
        }
        assert!(
            exposures[0]["secondaryExposures"].is_null()
                || exposures[0]["secondaryExposures"] == json!([])
        );
        assert_eq!(exposures[1]["secondaryExposures"], json!([]));
    }
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn missing_list_recovery_keeps_last_good_values_conditions_and_metadata() {
    let server = MockServer::start().await;
    let first = Blob::new(json!({"limit": 5}));
    let second = Blob::new(json!({"limit": 6}));
    first.mount(&server, Duration::ZERO).await;
    // Hold the refresh in its retry state, so the assertions do not race a
    // fixed network delay or depend on how quickly the test is scheduled.
    Mock::given(method("GET"))
        .and(path(second.path.clone()))
        .respond_with(ResponseTemplate::new(403))
        .mount(&server)
        .await;

    let snapshot = |blob: &Blob, version, condition| {
        let mut config = blob.config(Some("lazy"), version);
        config["servedVersion"] = json!(version - 1);
        config["rules"] = json!([rule("member", &["condition"], json!({"limit": 100}))]);
        let mut body = dcs([(CONFIG_NAME, config)], version);
        body["condition_map"] = json!({"condition": condition});
        body
    };
    mount_dcs(&server, snapshot(&first, 17, missing_list())).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    let user = StatsigUser::with_user_id("retained");
    assert_real_default(&sdk.get_dynamic_config(&user, CONFIG_NAME));

    let next = snapshot(&second, 18, json!({"type": "public", "idType": "userID"}));
    store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&next).unwrap()),
            source: SpecsSource::Bootstrap,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();
    tokio::time::timeout(Duration::from_secs(3), async {
        while second.requests(&server).await == 0 {
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
    })
    .await
    .expect("refresh started");
    assert!(store.is_dynamic_config_deferred_for_testing(CONFIG_NAME));

    // The current condition is now public. The retained version must still use
    // its original missing-list condition, and therefore its own real default.
    assert_real_default(&sdk.get_dynamic_config(&user, CONFIG_NAME));
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn unset_and_disabled_lazy_loading_keep_eager_default_recovery() {
    for enabled in [None, Some(false)] {
        let server = MockServer::start().await;
        let blob = Blob::new(json!({"limit": 5}));
        blob.mount(&server, Duration::ZERO).await;
        mount_dcs(&server, mapped_snapshot(&blob)).await;
        let mut options = options_for(&server);
        Arc::make_mut(&mut options).enable_lazy_load_dc_to_lazy_load = enabled;
        let sdk = Statsig::new(SDK_KEY, Some(options));
        sdk.initialize().await.unwrap();
        assert_eq!(blob.requests(&server).await, 1);
        assert_real_default(
            &sdk.get_dynamic_config(&StatsigUser::with_user_id("eager"), CONFIG_NAME),
        );
        assert_eq!(blob.requests(&server).await, 1);
        sdk.shutdown().await.unwrap();
    }
}
