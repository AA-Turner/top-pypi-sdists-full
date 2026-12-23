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

#[tokio::test]
async fn sync_admission_charges_runtime_lookup_and_registration_to_deadline() {
    use std::time::Instant;
    let (sdk, _server) = setup().await;
    let store = sdk.get_context().spec_store;
    let resolver = store.lazy_config_resolver.as_ref().unwrap();
    for name in ["runtime_busy", "registry_busy", "slot_busy"] {
        install(&store, name, config("cold", false));
    }
    let check = |name| {
        let started = Instant::now();
        let deadline = started + Duration::from_millis(30);
        assert!(
            store
                .start_dynamic_config_load_sync(name, deadline)
                .is_err()
        );
        assert!(started.elapsed() >= Duration::from_millis(30));
        // The former spawn path waits five seconds per lock.
        assert!(started.elapsed() < Duration::from_millis(200));
    };
    {
        let global = crate::statsig_global::StatsigGlobal::get();
        let _runtime = global.tokio_runtime.lock();
        check("runtime_busy");
    }
    resolver
        .runtime
        .with_task_registry_locked_for_testing(|| check("registry_busy"));
    {
        let data = store.load_data();
        let config = data
            .snapshot
            .dynamic_configs
            .get(&InternedString::from_str_ref("slot_busy"))
            .unwrap()
            .deferred()
            .unwrap();
        let _slot = config.load_state.lock();
        check("slot_busy");
    }
    assert_eq!(resolver.jobs.available_permits(), MAX_CONFIG_LOADS);
    // No download started, so a subsequent async caller can retry as soon as
    // these locks clear, without waiting through a shared failure cooldown.
    for name in ["runtime_busy", "registry_busy", "slot_busy"] {
        store.resolve_dynamic_config(name).await.unwrap();
    }
    sdk.shutdown().await.unwrap();
}

#[test]
fn completion_lock_is_also_bounded_by_the_sync_deadline() {
    use std::time::Instant;
    let load = super::LazyDynamicConfigLoad::new(None, None, None);
    let _completion = load.completion.lock();
    let started = Instant::now();
    assert!(
        load.wait_until(started + Duration::from_millis(5))
            .is_none()
    );
    assert!(started.elapsed() < Duration::from_millis(100));
}

#[tokio::test]
async fn async_waiter_retries_a_joined_job_when_sync_admission_times_out() {
    use std::time::Instant;
    let (sdk, server) = setup().await;
    let store = sdk.get_context().spec_store;
    let resolver = store.lazy_config_resolver.as_ref().unwrap();
    let pointer = config("cold", false);
    let slot = Arc::clone(pointer.deferred().unwrap());
    install(&store, "joined", pointer);

    // Publish the same provisional state as a sync caller before runtime
    // registration. Control its rejection explicitly so scheduling cannot let
    // the 30ms admission deadline expire before the async caller joins it.
    // Real runtime/registration deadlines are covered separately.
    let permit = resolver.jobs.clone().try_acquire_owned().unwrap();
    let provisional = Arc::new(super::LazyDynamicConfigLoad::new(Some(&slot), None, None));
    slot.load_state.lock().shared_load = Some(Arc::clone(&provisional));
    let mut joining = std::pin::pin!(store.resolve_dynamic_config("joined"));
    assert!(futures::poll!(joining.as_mut()).is_pending());
    assert!(Arc::ptr_eq(
        slot.load_state.lock().shared_load.as_ref().unwrap(),
        &provisional,
    ));
    assert_eq!(resolver.jobs.available_permits(), MAX_CONFIG_LOADS - 1);
    assert!(server.received_requests().await.unwrap().is_empty());

    provisional.complete(
        Err(super::admission_timeout().into_error()),
        Some(Instant::now()),
    );
    drop(permit);
    assert_eq!(resolver.jobs.available_permits(), MAX_CONFIG_LOADS);
    tokio::time::timeout(Duration::from_secs(2), joining)
        .await
        .unwrap()
        .unwrap();
    assert!(slot.ready().is_some());
    assert!(!Arc::ptr_eq(
        slot.load_state.lock().shared_load.as_ref().unwrap(),
        &provisional,
    ));
    let downloads = server
        .received_requests()
        .await
        .unwrap()
        .into_iter()
        .filter(|request| request.url.path().starts_with("/v1/dynamic_config_value/"))
        .count();
    assert_eq!(downloads, 1);
    sdk.shutdown().await.unwrap();
}
