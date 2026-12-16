#![cfg(feature = "testing")]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{
    ClientInitResponseOptions, GCIRResponseFormat, HashAlgorithm, SpecsSource, SpecsUpdate,
    Statsig, StatsigUser, networking::ResponseData,
};
use std::{
    collections::HashSet,
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
    time::Duration,
};
use utils::lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

const LCUT: u64 = 12345;

fn bootstrap_options() -> ClientInitResponseOptions {
    ClientInitResponseOptions {
        hash_algorithm: Some(HashAlgorithm::None),
        ..Default::default()
    }
}

fn bootstrap(sdk: &Statsig) -> Value {
    serde_json::to_value(sdk.get_client_init_response_with_options(
        &StatsigUser::with_user_id("bootstrap-user"),
        &bootstrap_options(),
    ))
    .unwrap()
}

fn assert_bootstrap_formats(sdk: &Statsig, time: u64, has_config: bool) {
    assert!(
        sdk.is_config_spec_ready(),
        "intentional deferral keeps SDK ready"
    );
    let response = bootstrap(sdk);
    assert_eq!(response["time"], time);
    assert_eq!(response["has_updates"], true);
    assert_eq!(
        response["dynamic_configs"][CONFIG_NAME].is_object(),
        has_config
    );
    for response_format in [
        GCIRResponseFormat::Initialize,
        GCIRResponseFormat::InitializeWithSecondaryExposureMapping,
        GCIRResponseFormat::InitializeV2,
    ] {
        let response: Value =
            serde_json::from_str(&sdk.get_client_init_response_with_options_as_string(
                &StatsigUser::with_user_id("bootstrap-user"),
                &ClientInitResponseOptions {
                    response_format: Some(response_format),
                    ..bootstrap_options()
                },
            ))
            .unwrap();
        assert_eq!(response["time"], time);
        assert_eq!(response["has_updates"], true);
        assert_eq!(
            response["dynamic_configs"][CONFIG_NAME].is_object(),
            has_config
        );
    }
}

#[tokio::test]
async fn omitted_lazy_config_does_not_advance_client_freshness_before_hydration() {
    let server = MockServer::start().await;
    let blob = Blob::new(json!({"answer": "loaded"}));
    blob.mount(&server, Duration::ZERO).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], LCUT),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    let initialized = sdk.initialize_with_details().await.unwrap();
    assert!(initialized.init_success);
    assert!(initialized.is_config_spec_ready);

    let cold = bootstrap(&sdk);
    assert_bootstrap_formats(&sdk, 0, false);
    assert_eq!(sdk.specs_snapshot().time, LCUT);
    assert_eq!(blob.requests(&server).await, 0, "bootstrap does not fetch");

    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();

    let hydrated = bootstrap(&sdk);
    assert_bootstrap_formats(&sdk, LCUT, true);
    assert_eq!(
        hydrated["dynamic_configs"][CONFIG_NAME]["value"],
        json!({"answer": "loaded"})
    );
    assert_eq!(
        sdk.specs_snapshot().time,
        LCUT,
        "producer LCUT is unchanged"
    );
    assert!(
        hydrated["time"].as_u64().unwrap() > cold["time"].as_u64().unwrap(),
        "a client polling since its cold bootstrap can receive the repaired values"
    );
    assert_eq!(blob.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn inline_lazy_config_preserves_client_freshness() {
    let server = MockServer::start().await;
    let mut config = Blob::new(json!({"unused": true})).config(Some("lazy"), 1);
    config["defaultValue"] = json!({"answer": "inline"});
    config
        .as_object_mut()
        .unwrap()
        .remove("remoteConfigMetadata");
    mount_dcs(&server, dcs([(CONFIG_NAME, config)], LCUT)).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();

    assert_bootstrap_formats(&sdk, LCUT, true);
    assert_eq!(
        bootstrap(&sdk)["dynamic_configs"][CONFIG_NAME]["value"],
        json!({"answer": "inline"})
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn disabled_or_unset_lazy_loading_preserves_client_freshness() {
    for control in [None, Some(false)] {
        let server = MockServer::start().await;
        let blob = Blob::new(json!({"answer": "eager"}));
        blob.mount(&server, Duration::ZERO).await;
        mount_dcs(
            &server,
            dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], LCUT),
        )
        .await;
        let mut options = options_for(&server);
        Arc::make_mut(&mut options).enable_lazy_load_dc_to_lazy_load = control;
        let sdk = Statsig::new(SDK_KEY, Some(options));
        sdk.initialize().await.unwrap();

        assert_bootstrap_formats(&sdk, LCUT, true);
        assert_eq!(
            bootstrap(&sdk)["dynamic_configs"][CONFIG_NAME]["value"],
            json!({"answer": "eager"})
        );
        assert_eq!(blob.requests(&server).await, 1);
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn retained_lazy_fallback_does_not_advance_client_freshness_before_refresh() {
    let server = MockServer::start().await;
    let first = Blob::new(json!({"answer": "last-good"}));
    let second = Blob::new(json!({"answer": "replacement"}));
    first.mount(&server, Duration::ZERO).await;
    let available = Arc::new(AtomicBool::new(false));
    let ready = Arc::clone(&available);
    let body = second.body.clone();
    Mock::given(method("GET"))
        .and(path(second.path.clone()))
        .respond_with(move |_: &wiremock::Request| {
            if ready.load(Ordering::Acquire) {
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(body.clone())
            } else {
                ResponseTemplate::new(403)
            }
        })
        .mount(&server)
        .await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, first.config(Some("lazy"), 1))], LCUT),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();

    store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(
                serde_json::to_vec(&dcs(
                    [(CONFIG_NAME, second.config(Some("lazy"), 2))],
                    LCUT + 1,
                ))
                .unwrap(),
            ),
            source: SpecsSource::Bootstrap,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();

    tokio::time::timeout(Duration::from_secs(5), async {
        while second.requests(&server).await == 0 {
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
    })
    .await
    .expect("refresh attempts the unavailable replacement");
    assert!(store.is_dynamic_config_deferred_for_testing(CONFIG_NAME));
    assert_bootstrap_formats(&sdk, 0, true);
    assert_eq!(
        bootstrap(&sdk)["dynamic_configs"][CONFIG_NAME]["value"],
        json!({"answer": "last-good"})
    );
    assert_eq!(sdk.specs_snapshot().time, LCUT + 1);

    available.store(true, Ordering::Release);
    tokio::time::timeout(Duration::from_secs(5), async {
        loop {
            if store
                .resolve_dynamic_config_for_testing(CONFIG_NAME)
                .await
                .is_ok()
            {
                break;
            }
            tokio::time::sleep(Duration::from_millis(10)).await;
        }
    })
    .await
    .expect("lazy refresh retries after the shared failure cooldown");

    assert!(!store.is_dynamic_config_deferred_for_testing(CONFIG_NAME));
    assert_bootstrap_formats(&sdk, LCUT + 1, true);
    assert_eq!(
        bootstrap(&sdk)["dynamic_configs"][CONFIG_NAME]["value"],
        json!({"answer": "replacement"})
    );
    assert_eq!(
        sdk.specs_snapshot().time,
        LCUT + 1,
        "no new DCS publication"
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn filtered_lazy_config_keeps_snapshot_freshness_conservative() {
    let server = MockServer::start().await;
    let blob = Blob::new(json!({"answer": "loaded"}));
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], LCUT),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();

    let response = sdk.get_client_init_response_with_options(
        &StatsigUser::with_user_id("bootstrap-user"),
        &ClientInitResponseOptions {
            dynamic_config_filter: Some(HashSet::new()),
            ..bootstrap_options()
        },
    );
    assert!(response.dynamic_configs.is_empty());
    assert_eq!(response.time, 0, "freshness describes the whole snapshot");
    assert_eq!(blob.requests(&server).await, 0);
    sdk.shutdown().await.unwrap();
}
