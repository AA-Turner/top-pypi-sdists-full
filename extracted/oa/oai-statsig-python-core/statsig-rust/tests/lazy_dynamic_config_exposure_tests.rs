#![cfg(feature = "testing")]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{Statsig, StatsigUser};
use std::{sync::Arc, time::Duration};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for},
    mock_event_logging_adapter::MockEventLoggingAdapter,
};
use wiremock::MockServer;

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
async fn unavailable_lazy_config_preserves_exposures_and_explicit_disable_controls() {
    let server = MockServer::start().await;
    let blob = Blob::new(json!({"loaded": true}));
    blob.mount(&server, Duration::from_secs(2)).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;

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

    let user = StatsigUser::with_user_id("owned-unavailable");
    let result = sdk.get_dynamic_config(&user, CONFIG_NAME);
    assert!(result.details.is_blob_unavailable());
    assert!(result.value.is_empty());
    assert_eq!(
        result.get_typed_opt("loaded", Some(json!(false))),
        Some(json!(false))
    );

    sdk.manually_log_dynamic_config_exposure(
        &StatsigUser::with_user_id("manual-unavailable"),
        CONFIG_NAME,
    );

    #[cfg(feature = "ffi-support")]
    {
        sdk.use_raw_dynamic_config_with_options(
            &StatsigUser::with_user_id("raw-unavailable"),
            CONFIG_NAME,
            Default::default(),
            |raw| {
                assert!(raw.details.is_blob_unavailable());
                assert!(raw.value.is_none());
            },
        );
        let (_, token) = sdk.use_raw_dynamic_config_with_delayed_exposure(
            &StatsigUser::with_user_id("delayed-unavailable"),
            CONFIG_NAME,
            |raw| {
                assert!(raw.details.is_blob_unavailable());
                assert!(raw.value.is_none());
            },
        );
        assert!(
            sdk.log_delayed_exposure(
                &token.expect("unavailable evaluations retain exposure tokens")
            )
        );
    }

    sdk.flush_events().await;
    let expected = if cfg!(feature = "ffi-support") { 4 } else { 2 };
    assert_eq!(config_exposures(&events).len(), expected);
    let disabled_user = StatsigUser::with_user_id("explicitly-disabled");
    sdk.get_dynamic_config_with_options(
        &disabled_user,
        CONFIG_NAME,
        statsig_rust::DynamicConfigEvaluationOptions {
            disable_exposure_logging: true,
        },
    );
    #[cfg(feature = "ffi-support")]
    sdk.use_raw_dynamic_config_with_options(
        &disabled_user,
        CONFIG_NAME,
        statsig_rust::DynamicConfigEvaluationOptions {
            disable_exposure_logging: true,
        },
        |_| (),
    );
    sdk.flush_events().await;
    assert_eq!(config_exposures(&events).len(), expected);

    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    let result = sdk.get_dynamic_config(&user, CONFIG_NAME);
    assert_eq!(result.value.get("loaded"), Some(&json!(true)));
    sdk.flush_events().await;
    let logged = config_exposures(&events);
    assert_eq!(logged.len(), expected + 1);
    assert_eq!(logged[0]["metadata"]["config"], CONFIG_NAME);
    assert_eq!(blob.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}
