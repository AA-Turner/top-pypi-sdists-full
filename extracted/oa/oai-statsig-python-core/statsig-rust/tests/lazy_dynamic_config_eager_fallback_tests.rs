#![cfg(feature = "testing")]

#[path = "utils/partial_blob_publication.rs"]
mod partial_blob_publication;
mod utils;

use serde_json::{Value, json};
use statsig_rust::{SpecsSource, SpecsUpdate, Statsig, StatsigUser, networking::ResponseData};
use std::time::Duration;
use utils::lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

fn publish(sdk: &Statsig, config: Value) {
    sdk.get_context()
        .spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(
                serde_json::to_vec(&dcs([(CONFIG_NAME, config)], 2)).unwrap(),
            ),
            source: SpecsSource::Bootstrap,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();
}

async fn deny_blob(server: &MockServer, blob: &Blob) {
    Mock::given(method("GET"))
        .and(path(blob.path.clone()))
        .respond_with(ResponseTemplate::new(403))
        .mount(server)
        .await;
}

#[tokio::test]
async fn incomplete_eager_values_never_become_a_successful_lazy_fallback() {
    let server = MockServer::start().await;
    let eager = Blob::new(json!({"answer": "missing-eager"}));
    let lazy = Blob::new(json!({"answer": "missing-lazy"}));
    deny_blob(&server, &eager).await;
    deny_blob(&server, &lazy).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, eager.config(Some("eager"), 1))], 1),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("test");
    assert!(
        sdk.get_dynamic_config(&user, CONFIG_NAME)
            .details
            .is_blob_unavailable()
    );

    publish(&sdk, lazy.config(Some("lazy"), 2));
    let result = sdk.get_dynamic_config(&user, CONFIG_NAME);
    assert!(
        result.details.is_blob_unavailable(),
        "{}",
        result.details.reason
    );
    assert!(result.value.is_empty());
    assert_eq!(
        result.get_typed_opt("answer", Some(json!("caller-default"))),
        Some(json!("caller-default"))
    );

    let store = sdk.get_context().spec_store;
    assert!(
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .is_err()
    );
    assert!(
        sdk.get_dynamic_config(&user, CONFIG_NAME)
            .details
            .is_blob_unavailable()
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn complete_eager_values_including_empty_objects_remain_valid_fallbacks() {
    for previous in [json!({"answer": "last-good"}), json!({})] {
        let server = MockServer::start().await;
        let eager = Blob::new(previous.clone());
        let lazy = Blob::new(json!({"answer": "unavailable-new-revision"}));
        eager.mount(&server, Duration::ZERO).await;
        deny_blob(&server, &lazy).await;
        mount_dcs(
            &server,
            dcs([(CONFIG_NAME, eager.config(Some("eager"), 1))], 1),
        )
        .await;
        let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
        sdk.initialize().await.unwrap();

        publish(&sdk, lazy.config(Some("lazy"), 2));
        let user = StatsigUser::with_user_id("test");
        let result = sdk.get_dynamic_config(&user, CONFIG_NAME);
        assert!(!result.details.is_blob_unavailable());
        assert_eq!(serde_json::to_value(&result.value).unwrap(), previous);
        assert_eq!(result.__evaluation.as_ref().unwrap().base.version, Some(1));

        assert!(
            sdk.get_context()
                .spec_store
                .resolve_dynamic_config_for_testing(CONFIG_NAME)
                .await
                .is_err()
        );
        let after_failure = sdk.get_dynamic_config(&user, CONFIG_NAME);
        assert!(!after_failure.details.is_blob_unavailable());
        assert_eq!(
            serde_json::to_value(&after_failure.value).unwrap(),
            previous
        );
        sdk.shutdown().await.unwrap();
    }
}
