use super::{DeferredConfig, MAX_CONFIG_LOADS, ResolvedConfig, SpecPointer, SpecStore};
use crate::{Statsig, StatsigOptions, interned_string::InternedString};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{sync::Arc, time::Duration};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

fn config(answer: &str, fallback: bool) -> SpecPointer {
    let body = serde_json::to_vec(&json!({"answer": answer})).unwrap();
    let sha = Sha256::digest(&body)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    let wire = json!({
        "type": "dynamic_config", "entity": "dynamic_config", "salt": "salt",
        "enabled": true, "defaultValue": {"value": format!("/v1/dynamic_config_value/{sha}")}, "rules": [],
        "remoteConfigMetadata": {"sha256": sha, "byteLength": body.len(),
            "contentType": "application/json", "compression": "none"},
        "idType": "userID", "version": 2, "loadMode": "lazy"
    });
    let config = DeferredConfig::from_json(&wire.to_string()).unwrap();
    if fallback {
        let mut old = wire;
        old["defaultValue"] = json!({"answer": "old"});
        old["version"] = json!(1);
        assert!(
            config
                .fallback
                .set((
                    ResolvedConfig {
                        pointer: SpecPointer::from_spec(serde_json::from_value(old).unwrap()),
                        verified: Arc::default(),
                    },
                    Default::default(),
                ))
                .is_ok()
        );
    }
    SpecPointer::from_deferred(config)
}

fn install(store: &SpecStore, name: &str, config: SpecPointer) {
    let mut data = store.load_data().as_ref().clone();
    let mut snapshot = data.snapshot.with_cursor(2, None).unwrap();
    snapshot
        .dynamic_configs
        .insert(InternedString::from_str_ref(name), config);
    data.snapshot = Arc::new(snapshot);
    store.publish_data(data);
}

async fn setup() -> (Statsig, MockServer) {
    let server = MockServer::start().await;
    for answer in ["new", "cold", "replacement"] {
        let body = serde_json::to_vec(&json!({"answer": answer})).unwrap();
        let sha = Sha256::digest(&body)
            .iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        Mock::given(method("GET"))
            .and(path(format!("/v1/dynamic_config_value/{sha}")))
            .respond_with(
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(body),
            )
            .mount(&server)
            .await;
    }
    let sdk = Statsig::new(
        "secret-refresh-admission",
        Some(Arc::new(StatsigOptions {
            enable_lazy_load_dc_to_lazy_load: Some(true),
            remote_config_value_source_url: Some(format!(
                "{}/v2/download_config_specs",
                server.uri()
            )),
            disable_all_logging: Some(true),
            disable_disk_access: Some(true),
            ..Default::default()
        })),
    );
    (sdk, server)
}

#[tokio::test]
async fn refresh_admission_precedes_later_cold_reads() {
    let (sdk, _server) = setup().await;
    let store = sdk.get_context().spec_store;
    let resolver = store.lazy_config_resolver.as_ref().unwrap();
    let refresh_config = config("new", true);
    install(&store, "refresh", refresh_config.clone());
    let refresh_config = refresh_config.deferred().unwrap();
    install(&store, "cold", config("cold", false));
    // Hold the same permits used by the eight active jobs, then explicitly
    // poll each waiter to establish queue order without scheduler sleeps.
    let mut occupied = Vec::new();
    for _ in 0..MAX_CONFIG_LOADS {
        occupied.push(resolver.jobs.clone().try_acquire_owned().unwrap());
    }
    let name = InternedString::from_str_ref("refresh");
    let mut refresh = std::pin::pin!(resolver.refresh(&name, refresh_config));
    assert!(futures::poll!(refresh.as_mut()).is_pending());
    let mut cold = std::pin::pin!(store.resolve_dynamic_config("cold"));
    assert!(futures::poll!(cold.as_mut()).is_pending());
    drop(occupied.pop());
    let (finished, _) = tokio::time::timeout(Duration::from_secs(2), refresh)
        .await
        .unwrap();
    assert!(
        finished,
        "refresh completion: {:?}",
        refresh_config
            .load_state
            .lock()
            .shared_load
            .as_ref()
            .map(|load| load.completion.lock().result.clone())
    );
    let published = store.load_data();
    let current = published
        .snapshot
        .dynamic_configs
        .get(&name)
        .unwrap()
        .deferred()
        .unwrap();
    assert!(current.ready().is_some());
    assert!(current.fallback.get().is_none());
    tokio::time::timeout(Duration::from_secs(2), cold)
        .await
        .unwrap()
        .unwrap();
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn refresh_admission_discards_a_replaced_revision() {
    let (sdk, _server) = setup().await;
    let store = sdk.get_context().spec_store;
    let resolver = store.lazy_config_resolver.as_ref().unwrap();
    let refresh_config = config("new", true);
    install(&store, "refresh", refresh_config.clone());
    let refresh_config = refresh_config.deferred().unwrap();
    let occupied = resolver
        .jobs
        .clone()
        .try_acquire_many_owned(MAX_CONFIG_LOADS as u32)
        .unwrap();
    let name = InternedString::from_str_ref("refresh");
    let mut refresh = std::pin::pin!(resolver.refresh(&name, refresh_config));
    assert!(futures::poll!(refresh.as_mut()).is_pending());
    let replacement = config("replacement", false);
    install(&store, "refresh", replacement.clone());
    let replacement = replacement.deferred().unwrap();
    drop(occupied);
    assert!(
        tokio::time::timeout(Duration::from_secs(2), refresh)
            .await
            .unwrap()
            .0
    );
    assert!(refresh_config.load_state.lock().shared_load.is_none());
    assert!(replacement.load_state.lock().shared_load.is_none());
    assert_eq!(resolver.jobs.available_permits(), MAX_CONFIG_LOADS);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn queued_getters_join_a_load_without_waiting_for_another_permit() {
    let (sdk, _server) = setup().await;
    let store = sdk.get_context().spec_store;
    let resolver = store.lazy_config_resolver.as_ref().unwrap();
    install(&store, "shared", config("new", false));
    install(&store, "unrelated", config("cold", false));
    let mut occupied = Vec::new();
    for _ in 0..MAX_CONFIG_LOADS {
        occupied.push(resolver.jobs.clone().try_acquire_owned().unwrap());
    }
    let mut first = std::pin::pin!(store.resolve_dynamic_config("shared"));
    assert!(futures::poll!(first.as_mut()).is_pending());
    let mut unrelated = std::pin::pin!(store.resolve_dynamic_config("unrelated"));
    assert!(futures::poll!(unrelated.as_mut()).is_pending());
    let mut second = std::pin::pin!(store.resolve_dynamic_config("shared"));
    assert!(futures::poll!(second.as_mut()).is_pending());
    drop(occupied.pop());
    tokio::time::timeout(Duration::from_secs(2), first)
        .await
        .unwrap()
        .unwrap();
    // The unrelated waiter owns the next permit reservation, but is deliberately
    // not polled. The second shared caller must wake on the existing load.
    assert_eq!(resolver.jobs.available_permits(), 0);
    tokio::time::timeout(Duration::from_secs(1), second)
        .await
        .unwrap()
        .unwrap();
    sdk.shutdown().await.unwrap();
}
