#![cfg(feature = "testing")]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{Statsig, StatsigUser, statsig_types::DynamicConfig};
use std::{
    sync::Arc,
    time::{Duration, Instant},
};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for},
    mock_event_logging_adapter::MockEventLoggingAdapter,
};
use wiremock::MockServer;

const PARTIAL_REASON: &str = ":PartialEvaluation:IdListUnavailable";
const EXPECTED_SYNC_WAIT: Duration = Duration::from_millis(30);
const SCHEDULER_ALLOWANCE: Duration = Duration::from_millis(200);

async fn setup(
    server: &MockServer,
    default: &Blob,
    target: &Blob,
) -> (Statsig, Arc<MockEventLoggingAdapter>) {
    let mut config = default.config(Some("lazy"), 17);
    config["servedVersion"] = json!(16);
    let mut body = dcs(
        [
            (CONFIG_NAME, config),
            ("target", target.config(Some("lazy"), 17)),
        ],
        17,
    );
    body["condition_map"] = json!({"missing": {
        "type": "unit_id", "operator": "in_segment_list", "idType": "userID",
        "targetValue": "unavailable_members",
    }});
    body["overrides"] = json!({CONFIG_NAME: [{
        "new_config_name": "target", "rules": [{"rule_name": "mapping"}],
    }]});
    body["override_rules"] = json!({"mapping": {
        "name": "mapping", "id": "mapping", "idType": "userID",
        "conditions": ["missing"], "passPercentage": 100, "returnValue": {},
    }});
    mount_dcs(server, body).await;

    let events = Arc::new(MockEventLoggingAdapter::new_with_background_flush(false));
    let mut options = options_for(server);
    let settings = Arc::make_mut(&mut options);
    settings.disable_all_logging = Some(false);
    settings.disable_remote_telemetry = Some(true);
    settings.disable_country_lookup = Some(true);
    settings.event_logging_adapter = Some(events.clone());
    let sdk = Statsig::new(SDK_KEY, Some(options));
    sdk.initialize().await.unwrap();
    (sdk, events)
}

fn assert_real_default(config: &DynamicConfig) {
    assert_eq!(json!(config.value), json!({"limit": 5}));
    assert_eq!(config.rule_id, "default");
    assert_eq!(config.details.version, Some(17));
    assert_eq!(config.details.served_version, Some(16));
    assert!(config.details.reason.ends_with(PARTIAL_REASON));
    assert!(
        config
            .__evaluation
            .as_ref()
            .unwrap()
            .base
            .secondary_exposures
            .is_empty()
    );
}

fn exposures(events: &MockEventLoggingAdapter) -> Vec<Value> {
    events
        .logged_payloads
        .lock()
        .unwrap()
        .iter()
        .flat_map(|payload| payload.events.as_array().unwrap())
        .filter(|event| event["eventName"] == "statsig::config_exposure")
        .cloned()
        .collect()
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn async_getter_resolves_the_real_default_when_mapping_membership_is_unknown() {
    let server = MockServer::start().await;
    let default = Blob::new(json!({"limit": 5}));
    let target = Blob::new(json!({"limit": 100}));
    default.mount(&server, Duration::ZERO).await;
    target.mount(&server, Duration::ZERO).await;
    let (sdk, events) = setup(&server, &default, &target).await;
    assert_eq!(default.requests(&server).await, 0);
    assert_eq!(target.requests(&server).await, 0);

    // Recovery must preserve the original config as pending so the async loop
    // loads its real default, rather than finalizing the metadata template's {}.
    let loaded = sdk
        .get_dynamic_config_async(&StatsigUser::with_user_id("async"), CONFIG_NAME)
        .await;
    assert_real_default(&loaded);
    assert_eq!(default.requests(&server).await, 1);
    assert_eq!(target.requests(&server).await, 0);
    sdk.flush_events().await;
    let logged = exposures(&events);
    assert_eq!(
        logged.len(),
        1,
        "incomplete attempts must not expose the config"
    );
    assert_eq!(logged[0]["metadata"]["config"], CONFIG_NAME);
    assert!(
        logged[0]["metadata"]["reason"]
            .as_str()
            .unwrap()
            .ends_with(PARTIAL_REASON)
    );
    assert_eq!(logged[0]["secondaryExposures"], json!([]));
    sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn sync_timeout_and_async_recovery_share_the_missing_lists_default_load() {
    let server = MockServer::start().await;
    let default = Blob::new(json!({"limit": 5}));
    let target = Blob::new(json!({"limit": 100}));
    default.mount(&server, Duration::from_secs(2)).await;
    target.mount(&server, Duration::ZERO).await;
    let (sdk, events) = setup(&server, &default, &target).await;

    let started = Instant::now();
    let pending = sdk.get_dynamic_config(&StatsigUser::with_user_id("sync"), CONFIG_NAME);
    let elapsed = started.elapsed();
    assert!(pending.details.is_blob_unavailable());
    assert!(pending.value.is_empty());
    assert!(
        pending
            .__evaluation
            .as_ref()
            .is_none_or(|evaluation| { evaluation.base.secondary_exposures.is_empty() })
    );
    assert!(elapsed >= EXPECTED_SYNC_WAIT);
    assert!(elapsed < EXPECTED_SYNC_WAIT + SCHEDULER_ALLOWANCE);
    assert!(
        sdk.get_context()
            .spec_store
            .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
    );

    // The synchronous wait has stopped, but its shared load is still running.
    // The async call joins that load and returns a real, partial spec default.
    let loaded = sdk
        .get_dynamic_config_async(
            &StatsigUser::with_user_id("async-after-timeout"),
            CONFIG_NAME,
        )
        .await;
    assert_real_default(&loaded);
    assert_eq!(default.requests(&server).await, 1);
    assert_eq!(target.requests(&server).await, 0);
    sdk.flush_events().await;
    let logged = exposures(&events);
    assert_eq!(
        logged.len(),
        2,
        "only the two completed public calls expose"
    );
    assert_eq!(logged[0]["metadata"]["config"], CONFIG_NAME);
    assert_eq!(logged[0]["metadata"]["reason"], pending.details.reason);
    assert!(
        logged[0]["secondaryExposures"].is_null() || logged[0]["secondaryExposures"] == json!([])
    );
    assert_eq!(logged[1]["metadata"]["config"], CONFIG_NAME);
    assert_eq!(logged[1]["metadata"]["reason"], loaded.details.reason);
    assert_eq!(logged[1]["secondaryExposures"], json!([]));
    sdk.shutdown().await.unwrap();
}
