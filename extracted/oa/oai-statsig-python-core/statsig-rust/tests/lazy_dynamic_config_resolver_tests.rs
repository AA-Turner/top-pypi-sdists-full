#![cfg(feature = "testing")]

mod utils;

use futures::future::join_all;
use serde_json::{Value, json};
use statsig_rust::{SpecsSource, SpecsUpdate, Statsig, StatsigUser, networking::ResponseData};
use std::{sync::Arc, time::Duration};
use utils::lazy_dynamic_configs::{
    Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for, protobuf_response,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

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

async fn wait_for_refresh(sdk: &Statsig) {
    tokio::time::timeout(Duration::from_secs(5), async {
        while sdk
            .get_context()
            .spec_store
            .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
        {
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
    })
    .await
    .expect("background refresh completes without a getter");
}

#[tokio::test]
async fn loaded_lazy_config_keeps_rules_values_and_conditions_until_refresh_is_ready() {
    let server = MockServer::start().await;
    let first = Blob::new(json!({"answer": "first"}));
    let second = Blob::new(json!({"answer": "second"}));
    first.mount(&server, Duration::ZERO).await;
    second.mount(&server, Duration::from_millis(250)).await;
    let snapshot = |blob: &Blob, version, rule: &str| {
        let mut spec = blob.config(Some("lazy"), version);
        spec["rules"] = json!([{
            "id": rule, "name": rule, "salt": rule, "passPercentage": 100, "idType": "userID",
            "conditions": ["condition"], "groupName": rule,
            "returnValue": spec["defaultValue"],
            "remoteConfigMetadata": spec["remoteConfigMetadata"],
        }]);
        let mut body = dcs([(CONFIG_NAME, spec)], version);
        body["condition_map"] = json!({"condition": {"type": "public", "idType": "userID"}});
        body
    };
    mount_dcs(&server, snapshot(&first, 1, "first_rule")).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    let user = StatsigUser::with_user_id("test");
    assert_eq!(
        sdk.get_dynamic_config(&user, CONFIG_NAME).rule_id,
        "first_rule"
    );

    let mut next = snapshot(&second, 2, "second_rule");
    // The old rule must not accidentally read a replacement's condition definition.
    next["dynamic_configs"][CONFIG_NAME]["rules"][0]["conditions"] = json!(["new_condition"]);
    next["condition_map"] = json!({"new_condition": {"type": "public", "idType": "userID"}});
    publish(&sdk, next);
    wait_for_download(&second, &server).await;
    let serving = sdk.specs_snapshot();
    let cached = sdk.get_dynamic_config(&user, CONFIG_NAME);
    assert_eq!(cached.value.get("answer"), Some(&json!("first")));
    assert_eq!(cached.rule_id, "first_rule");
    assert_eq!(cached.__evaluation.as_ref().unwrap().base.version, Some(1));
    // A mixed serving revision must not masquerade as a fully current exported snapshot.
    assert!(sdk.get_context().spec_store.get_current_values().is_none());
    wait_for_refresh(&sdk).await;
    let refreshed = sdk.get_dynamic_config(&user, CONFIG_NAME);
    assert_eq!(refreshed.value.get("answer"), Some(&json!("second")));
    assert_eq!(refreshed.rule_id, "second_rule");
    let pinned = serving
        .dynamic_configs
        .get(&statsig_rust::interned_string::InternedString::from_str_ref(CONFIG_NAME))
        .unwrap();
    assert_eq!(pinned.as_spec_ref().version, Some(1));
    assert_eq!(
        refreshed.__evaluation.as_ref().unwrap().base.version,
        Some(2)
    );
    assert_eq!(second.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn failed_refresh_keeps_last_good_and_retries_without_getters() {
    use std::sync::atomic::{AtomicBool, Ordering};
    let server = MockServer::start().await;
    let first = Blob::new(json!({"answer": "first"}));
    let second = Blob::new(json!({"answer": "second"}));
    first.mount(&server, Duration::ZERO).await;
    let available = Arc::new(AtomicBool::new(false));
    let ready = Arc::clone(&available);
    let body = second.body.clone();
    Mock::given(method("GET"))
        .and(path(second.path.clone()))
        .respond_with(move |_: &wiremock::Request| {
            if ready.load(std::sync::atomic::Ordering::Acquire) {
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
        dcs([(CONFIG_NAME, first.config(Some("lazy"), 1))], 1),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    publish(
        &sdk,
        dcs([(CONFIG_NAME, second.config(Some("lazy"), 2))], 2),
    );
    wait_for_download(&second, &server).await;
    assert_eq!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .value
            .get("answer"),
        Some(&json!("first"))
    );
    available.store(true, Ordering::Release);
    wait_for_refresh(&sdk).await;
    assert_eq!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .value
            .get("answer"),
        Some(&json!("second"))
    );
    assert!(second.requests(&server).await >= 2);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn removing_a_config_during_background_refresh_does_not_restore_it() {
    let server = MockServer::start().await;
    let first = Blob::new(json!({"answer": "first"}));
    let second = Blob::new(json!({"answer": "second"}));
    first.mount(&server, Duration::ZERO).await;
    second.mount(&server, Duration::from_millis(100)).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, first.config(Some("lazy"), 1))], 1),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    publish(
        &sdk,
        dcs([(CONFIG_NAME, second.config(Some("lazy"), 2))], 2),
    );
    wait_for_download(&second, &server).await;
    publish(&sdk, dcs([], 3));
    tokio::time::sleep(Duration::from_millis(150)).await;
    assert!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .details
            .reason
            .contains("Unrecognized")
    );
    assert!(sdk.specs_snapshot().dynamic_configs.is_empty());
    sdk.shutdown().await.unwrap();
}

async fn wait_for_download(blob: &Blob, server: &MockServer) {
    tokio::time::timeout(Duration::from_secs(2), async {
        while blob.requests(server).await == 0 {
            tokio::time::sleep(Duration::from_millis(5)).await;
        }
    })
    .await
    .unwrap();
}

#[tokio::test]
async fn initialization_defers_only_with_explicit_local_opt_in() {
    for control in [None, Some(false), Some(true)] {
        let server = MockServer::builder().start().await;
        let blob = Blob::new(json!({"answer": "loaded"}));
        blob.mount(&server, Duration::ZERO).await;
        mount_dcs(
            &server,
            dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
        )
        .await;
        let mut options = options_for(&server);
        Arc::make_mut(&mut options).enable_lazy_load_dc_to_lazy_load = control;
        let sdk = Statsig::new(SDK_KEY, Some(options));
        sdk.initialize().await.unwrap();
        let store = sdk.get_context().spec_store;
        assert_eq!(
            store.is_dynamic_config_deferred_for_testing(CONFIG_NAME),
            control == Some(true)
        );
        assert_eq!(
            blob.requests(&server).await,
            usize::from(control != Some(true))
        );
        if control == Some(true) {
            assert!(store.get_current_values().is_none());
            let snapshot = sdk.specs_snapshot();
            assert!(
                snapshot
                    .dynamic_configs
                    .get(&statsig_rust::interned_string::InternedString::from_str_ref(CONFIG_NAME))
                    .unwrap()
                    .has_pending_lazy_values()
            );
            assert!(serde_json::to_string(snapshot.as_ref()).is_err());
        }
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .unwrap();
        let result = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
        assert_eq!(result.value.get("answer"), Some(&json!("loaded")));
        assert_eq!(blob.requests(&server).await, 1, "control={control:?}");
        assert!(store.get_current_values().is_some());
        assert!(
            !sdk.specs_snapshot()
                .dynamic_configs
                .get(&statsig_rust::interned_string::InternedString::from_str_ref(CONFIG_NAME))
                .unwrap()
                .has_pending_lazy_values()
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn absent_unknown_and_inline_policies_stay_ready() {
    for mode in [None, Some(""), Some("eager"), Some("future")] {
        let server = MockServer::builder().start().await;
        let blob = Blob::new(json!({"answer": "eager"}));
        blob.mount(&server, Duration::ZERO).await;
        mount_dcs(&server, dcs([(CONFIG_NAME, blob.config(mode, 1))], 1)).await;
        let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
        sdk.initialize().await.unwrap();
        assert!(
            !sdk.get_context()
                .spec_store
                .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
        );
        assert_eq!(blob.requests(&server).await, 1, "mode={mode:?}");
        sdk.shutdown().await.unwrap();
    }
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "inline"}));
    let mut config = blob.config(Some("lazy"), 1);
    config["defaultValue"] = json!({"answer": "inline"});
    config
        .as_object_mut()
        .unwrap()
        .remove("remoteConfigMetadata");
    mount_dcs(&server, dcs([(CONFIG_NAME, config)], 1)).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    assert!(
        !sdk.get_context()
            .spec_store
            .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
    );
    assert_eq!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .value
            .get("answer"),
        Some(&json!("inline"))
    );
    assert_eq!(blob.requests(&server).await, 0);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn concurrent_reads_share_one_config_load_and_verified_values() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "shared"}));
    blob.mount(&server, Duration::from_millis(40)).await;
    mount_dcs(
        &server,
        dcs(
            [
                (CONFIG_NAME, blob.config(Some("lazy"), 1)),
                ("second", blob.config(Some("lazy"), 1)),
            ],
            1,
        ),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    let results =
        join_all((0..20).map(|_| store.resolve_dynamic_config_for_testing(CONFIG_NAME))).await;
    assert!(results.into_iter().all(|result| result.is_ok()));
    assert_eq!(blob.requests(&server).await, 1);
    store
        .resolve_dynamic_config_for_testing("second")
        .await
        .unwrap();
    assert_eq!(
        blob.requests(&server).await,
        1,
        "completed verified value is shared across configs"
    );
    publish(
        &sdk,
        dcs(
            [
                (CONFIG_NAME, blob.config(Some("lazy"), 1)),
                ("second", blob.config(Some("lazy"), 1)),
            ],
            2,
        ),
    );
    assert!(!store.is_dynamic_config_deferred_for_testing(CONFIG_NAME));
    assert!(!store.is_dynamic_config_deferred_for_testing("second"));
    store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    assert_eq!(blob.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn eager_values_remain_available_from_verified_cache_after_lazy_policy_change() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "cached"}));
    blob.mount(&server, Duration::ZERO).await;
    mount_dcs(&server, dcs([(CONFIG_NAME, blob.config(None, 1))], 1)).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    assert_eq!(blob.requests(&server).await, 1);
    publish(&sdk, dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 2));
    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    assert_eq!(blob.requests(&server).await, 1);
    assert_eq!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .value
            .get("answer"),
        Some(&json!("cached"))
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn mapping_to_ready_target_does_not_require_the_original_lazy_value() {
    let server = MockServer::builder().start().await;
    let original = Blob::new(json!({"answer": "unused"}));
    let target = Blob::new(json!({"answer": "mapped"}));
    original.mount(&server, Duration::ZERO).await;
    target.mount(&server, Duration::ZERO).await;
    let mut body = dcs(
        [
            (CONFIG_NAME, original.config(Some("lazy"), 1)),
            ("target", target.config(Some("lazy"), 1)),
        ],
        1,
    );
    body["overrides"] =
        json!({CONFIG_NAME: [{"new_config_name": "target", "rules": [{"rule_name": "mapping"}]}]});
    body["override_rules"] = json!({"mapping": {"name": "mapping", "id": "mapping", "salt": "salt", "passPercentage": 100, "returnValue": {}, "conditions": [], "idType": "userID"}});
    mount_dcs(&server, body).await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    // Prepare only the selected target; a cold sync getter now starts its load.
    assert_eq!(original.requests(&server).await, 0);
    assert_eq!(target.requests(&server).await, 0);
    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing("target")
        .await
        .unwrap();
    let result = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
    assert_eq!(result.value.get("answer"), Some(&json!("mapped")));
    assert_eq!(original.requests(&server).await, 0);
    assert_eq!(target.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn changed_sha_with_same_entity_checksum_does_not_reuse_ready_value() {
    let server = MockServer::builder().start().await;
    let old = Blob::new(json!({"answer": "old"}));
    let new = Blob::new(json!({"answer": "new"}));
    old.mount(&server, Duration::ZERO).await;
    new.mount(&server, Duration::ZERO).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, old.config(Some("lazy"), 1))], 1),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    publish(&sdk, dcs([(CONFIG_NAME, new.config(Some("lazy"), 1))], 2));
    // A loaded config refreshes immediately in the background. Wait for its
    // publication instead of racing the request count or a ready fallback read.
    wait_for_refresh(&sdk).await;
    assert_eq!(
        sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
            .value
            .get("answer"),
        Some(&json!("new"))
    );
    assert_eq!(old.requests(&server).await, 1);
    assert_eq!(new.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn refresh_during_fetch_cannot_publish_the_old_value() {
    for delete in [false, true] {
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
        let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
        sdk.initialize().await.unwrap();
        let store = sdk.get_context().spec_store;
        let load = tokio::spawn({
            let store = Arc::clone(&store);
            async move { store.resolve_dynamic_config_for_testing(CONFIG_NAME).await }
        });
        wait_for_download(&old, &server).await;
        publish(
            &sdk,
            if delete {
                dcs([], 2)
            } else {
                dcs([(CONFIG_NAME, new.config(Some("lazy"), 2))], 2)
            },
        );
        let result = load.await.unwrap();
        assert_eq!(result.is_err(), delete);
        let value = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
        if delete {
            assert!(value.value.is_empty());
        } else {
            assert_eq!(value.value.get("answer"), Some(&json!("new")));
        }
        assert_eq!(new.requests(&server).await, usize::from(!delete));
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn failed_load_backs_off_and_new_version_can_recover() {
    let server = MockServer::builder().start().await;
    let bad = Blob::new(json!({"answer": "expected"}));
    Mock::given(method("GET"))
        .and(path(bad.path.clone()))
        .respond_with(ResponseTemplate::new(200).set_body_string("corrupt"))
        .mount(&server)
        .await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, bad.config(Some("lazy"), 1))], 1),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    assert!(
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .is_err()
    );
    assert!(
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .is_err()
    );
    assert_eq!(bad.requests(&server).await, 1);
    assert!(store.is_dynamic_config_deferred_for_testing(CONFIG_NAME));
    let good = Blob::new(json!({"answer": "recovered"}));
    good.mount(&server, Duration::ZERO).await;
    publish(&sdk, dcs([(CONFIG_NAME, good.config(Some("lazy"), 2))], 2));
    store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    assert_eq!(good.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn protobuf_full_and_delta_keep_remote_values_deferred() {
    for zstd in [false, true] {
        let server = MockServer::builder().start().await;
        let first = Blob::new(json!({"answer": "first"}));
        let second = Blob::new(json!({"answer": "second"}));
        first.mount(&server, Duration::ZERO).await;
        second.mount(&server, Duration::ZERO).await;
        let mut initial = protobuf_response(&first, Some("lazy"), 1, false, zstd);
        Mock::given(method("GET"))
            .and(path("/v2/download_config_specs"))
            .respond_with(
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/octet-stream")
                    .insert_header(
                        "content-encoding",
                        if zstd { "statsig-zstd" } else { "statsig-br" },
                    )
                    .set_body_bytes(initial.read_to_bytes().unwrap()),
            )
            .mount(&server)
            .await;
        let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
        sdk.initialize().await.unwrap();
        let store = sdk.get_context().spec_store;
        assert!(store.is_dynamic_config_deferred_for_testing(CONFIG_NAME));
        assert_eq!(first.requests(&server).await, 0);
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .unwrap();
        store
            .set_values(SpecsUpdate {
                data: protobuf_response(&second, Some("lazy"), 2, true, zstd),
                source: SpecsSource::Network,
                source_api: None,
                received_at: 0,
                has_updates: None,
            })
            .unwrap();
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .unwrap();
        assert_eq!(
            sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
                .value
                .get("answer"),
            Some(&json!("second"))
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn shutdown_cancels_inflight_resolution_and_rejects_new_work() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "slow"}));
    blob.mount(&server, Duration::from_secs(1)).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let sdk = Statsig::new(SDK_KEY, Some(options_for(&server)));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    let load = tokio::spawn({
        let store = Arc::clone(&store);
        async move { store.resolve_dynamic_config_for_testing(CONFIG_NAME).await }
    });
    wait_for_download(&blob, &server).await;
    sdk.shutdown().await.unwrap();
    assert!(
        tokio::time::timeout(Duration::from_millis(500), load)
            .await
            .unwrap()
            .unwrap()
            .is_err()
    );
    assert!(
        store
            .resolve_dynamic_config_for_testing(CONFIG_NAME)
            .await
            .is_err()
    );
    assert_eq!(blob.requests(&server).await, 1);
}
