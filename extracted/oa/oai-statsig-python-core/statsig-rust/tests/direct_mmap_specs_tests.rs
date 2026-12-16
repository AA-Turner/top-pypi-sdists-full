mod utils;

use std::{
    collections::HashMap,
    io::Write,
    process::Command,
    sync::{
        Arc,
        atomic::{AtomicUsize, Ordering},
    },
    time::Duration,
};

use prost::Message;
use serde_json::{Value, json};
use statsig_rust::{
    MmapSpecs, SpecsSource, SpecsUpdateListener, Statsig, StatsigOptions, StatsigUser,
    interned_values::InternedStore, sdk_event_emitter::SdkEvent,
    specs_response::statsig_config_specs as pb, user::StatsigUserInternal,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path, query_param},
};

const CONTROL: &str = "STATSIG_ENABLE_MMAP_SPECS";
const CHILD: &str = "STATSIG_DIRECT_MMAP_TEST_CHILD";
const KEY: &str = "secret-mmap";

fn run_child(control: Option<&str>, v3_only: bool) {
    let thread = std::thread::current();
    let test = thread.name().expect("libtest must name the test thread");
    let directory = tempfile::tempdir().unwrap();
    let mut command = Command::new(std::env::current_exe().unwrap());
    command
        .args(["--exact", test, "--nocapture"])
        .env(CHILD, "1")
        .env("TMPDIR", directory.path())
        .env("TMP", directory.path())
        .env("TEMP", directory.path())
        .env_remove(CONTROL)
        .env_remove("STATSIG_ENABLE_MMAP_V3_WRITE")
        .env_remove("STATSIG_DISABLE_MMAP_V2_WRITE");
    if v3_only {
        command.env("STATSIG_ENABLE_MMAP_V3_WRITE", "1");
        command.env("STATSIG_DISABLE_MMAP_V2_WRITE", "1");
    }
    if let Some(value) = control {
        command.env(CONTROL, value);
    }
    let output = command.output().unwrap();
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(
        output.status.success() && stdout.contains("1 passed;"),
        "{test} with {CONTROL}={control:?}, v3_only={v3_only}: {stdout}\n{}",
        String::from_utf8_lossy(&output.stderr)
    );
}

fn enabled_child() -> bool {
    if std::env::var_os(CHILD).is_some() {
        return true;
    }
    run_child(Some("1"), true);
    false
}

fn seed() -> Value {
    json!({
        "feature_gates": {"warm_gate": {
            "type": "feature_gate", "salt":"g", "defaultValue": true, "rules": [],
            "enabled": true, "idType":"userID", "entity":"feature_gate", "checksum":"71"
        }},
        "dynamic_configs": {}, "layer_configs": {}, "condition_map": {}, "experiment_to_layer": {},
        "response_format":"dcs-v2","time":100,"checksum":"base","has_updates":true,
        "sdk_configs":{"testSetting":true}, "default_environment":"staging"
    })
}

fn cursor_delta() -> Vec<u8> {
    let top = pb::SpecsTopLevel {
        has_updates: true, time: 101, checksum: "next".into(), response_format: "dcs-v2".into(),
        rest: br#"{"experiment_to_layer":{},"default_environment":"staging","sdk_configs":{"testSetting":true}}"#.to_vec(),
        ..Default::default()
    };
    let checksums = pb::RulesetsChecksums {
        field_checksums: HashMap::from([
            ("condition_map".into(), 0),
            ("dynamic_configs".into(), 0),
            ("feature_gates".into(), 71),
            ("layer_configs".into(), 0),
            ("param_stores".into(), 0),
        ]),
    };
    let mut compressor = brotli::CompressorWriter::new(Vec::new(), 4096, 2, 22);
    for (kind, data) in [
        (pb::SpecsEnvelopeKind::CopyPrev, None),
        (pb::SpecsEnvelopeKind::TopLevel, Some(top.encode_to_vec())),
        (
            pb::SpecsEnvelopeKind::Checksums,
            Some(checksums.encode_to_vec()),
        ),
        (pb::SpecsEnvelopeKind::Done, None),
    ] {
        let env = pb::SpecsEnvelope {
            kind: kind as i32,
            data,
            ..Default::default()
        };
        compressor
            .write_all(&env.encode_length_delimited_to_vec())
            .unwrap();
    }
    compressor.into_inner()
}

fn opts(server: &MockServer) -> StatsigOptions {
    StatsigOptions {
        specs_url: Some(format!("{}/specs", server.uri())),
        log_event_url: Some(format!("{}/logs", server.uri())),
        id_lists_url: Some(format!("{}/ids", server.uri())),
        disable_country_lookup: Some(true),
        enable_dcs_deltas: Some(true),
        specs_sync_interval_ms: Some(1000),
        ..Default::default()
    }
}

async fn stub_seed(server: &MockServer, body: Value) {
    Mock::given(method("GET"))
        .and(path("/specs"))
        .respond_with(ResponseTemplate::new(200).set_body_json(body))
        .mount(server)
        .await;
}

async fn publish(key: &str, options: &StatsigOptions) {
    InternedStore::fetch_and_write_mmap_with_specs_url(key, options.specs_url.as_deref().unwrap())
        .await
        .unwrap();
}

fn count_mmap_config_events(sdk: &Statsig) -> Arc<AtomicUsize> {
    let events = Arc::new(AtomicUsize::new(0));
    let count = events.clone();
    sdk.event_emitter
        .subscribe(SdkEvent::INTERNAL_SDK_CONFIGS_UPDATED, move |event| {
            if let SdkEvent::InternalSdkConfigsUpdated { sdk_configs } = event {
                assert!(sdk_configs.contains_key("testSetting"));
                count.fetch_add(1, Ordering::Relaxed);
            }
        });
    events
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn legacy_publication_cannot_bootstrap() {
    if std::env::var_os(CHILD).is_none() {
        run_child(Some("1"), false);
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(opts(&server));
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    let skipped = MmapSpecs::preload_keys(&[], &[KEY]).unwrap();
    assert_eq!(skipped.optional_formats, [None]);
    let report = MmapSpecs::preload_keys(&[KEY], &[]).unwrap();
    assert_eq!(
        report.required_formats,
        [statsig_rust::interned_values::MmapPreloadFormat::V2]
    );
    assert!(InternedStore::has_preloaded_mmap_project(KEY));
    assert!(MmapSpecs::preload_keys(&[KEY], &[]).is_err());
    let sdk = Statsig::new_from_mmap(KEY, Some(options));
    assert!(!sdk.is_config_spec_ready());
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn direct_attach_refresh_and_normal_init() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        specs_sync_interval_ms: Some(60_000),
        ..opts(&server)
    });
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    assert!(Statsig::new_from_mmap(KEY, None).is_config_spec_ready());
    server.reset().await;
    Mock::given(method("GET"))
        .and(path("/specs"))
        .and(query_param("sinceTime", "100"))
        .and(query_param("checksum", "base"))
        .and(query_param("accept_deltas", "true"))
        .respond_with(
            ResponseTemplate::new(200)
                .set_body_bytes(cursor_delta())
                .insert_header("content-type", "application/octet-stream")
                .insert_header("content-encoding", "statsig-br")
                .insert_header("x-deltas-used", "true"),
        )
        .mount(&server)
        .await;
    Mock::given(path("/logs"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({"success":true})))
        .mount(&server)
        .await;
    Mock::given(path("/ids"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({})))
        .mount(&server)
        .await;

    let sdk = Statsig::new_from_mmap(KEY, Some(options.clone()));
    let sibling = Statsig::new_from_mmap(KEY, Some(options.clone()));
    let user = StatsigUser::with_user_id("x");
    assert!(sdk.check_gate(&user, "warm_gate"));
    assert!(!sdk.is_initialized());
    #[cfg(feature = "testing")]
    assert_eq!(
        sdk.get_context()
            .spec_store
            .get_spec_storage_counts_for_testing(),
        (1, 1),
        "the attached gate should count toward mmap storage telemetry"
    );
    let configs_events = count_mmap_config_events(&sdk);
    let init = sdk.initialize_with_details();
    tokio::pin!(init);
    assert!(futures::poll!(&mut init).is_pending());
    assert_eq!(sdk.specs_snapshot().time, 100);
    assert!(sdk.check_gate(&user, "warm_gate"));
    let details = init.await.unwrap();
    assert!(details.init_success && details.is_config_spec_ready);
    assert!(details.failure_details.is_none());
    assert_eq!(details.source, SpecsSource::Network);
    assert_eq!(details.is_id_list_ready, Some(true));
    assert_eq!(configs_events.load(Ordering::Relaxed), 2);
    let initial_requests = server.received_requests().await.unwrap();
    assert!(initial_requests.iter().any(|r| r.url.path() == "/ids"));
    assert_eq!(
        initial_requests
            .iter()
            .filter(|r| r.url.path() == "/specs")
            .count(),
        1
    );
    sdk.log_event(&user, "mmap-event", None, None);
    sdk.flush_events().await;
    let requests = server.received_requests().await.unwrap();
    assert!(
        requests
            .iter()
            .filter(|r| r.url.path() == "/logs")
            .any(|r| {
                utils::mock_scrapi::decode_event_batch(&r.body)["events"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .any(|event| event["eventName"] == "mmap-event")
            })
    );

    let store = sdk.get_context().spec_store;
    assert_eq!(sdk.specs_snapshot().time, 101);
    assert_eq!(
        store.get_current_specs_info().checksum.as_deref(),
        Some("next")
    );
    assert!(sdk.check_gate(&user, "warm_gate"));
    assert_eq!(
        sibling
            .get_context()
            .spec_store
            .get_current_specs_info()
            .lcut,
        Some(100)
    );
    sdk.shutdown().await.unwrap();
    drop(sibling);

    let store = Arc::new(utils::mock_data_store::MockDataStore::new(false));
    let other_options = StatsigOptions {
        data_store: Some(store.clone()),
        ..(*options).clone()
    };
    let other_key = Statsig::new_from_mmap("secret-other", Some(Arc::new(other_options)));
    assert!(!other_key.is_config_spec_ready());
    assert_eq!(store.num_read_only_calls(), 0);
    let local = StatsigOptions {
        disable_network: Some(true),
        ..(*options).clone()
    };
    assert!(!Statsig::new_from_mmap(KEY, Some(Arc::new(local))).is_config_spec_ready());
    server.reset().await;
    let mut fresh = seed();
    fresh["time"] = json!(200);
    stub_seed(&server, fresh).await;
    let ordinary = Statsig::new(
        KEY,
        Some(Arc::new(StatsigOptions {
            disable_all_logging: Some(true),
            ..opts(&server)
        })),
    );
    assert!(!ordinary.is_config_spec_ready());
    ordinary.initialize().await.unwrap();
    assert_eq!(ordinary.specs_snapshot().time, 200);
    #[cfg(feature = "testing")]
    assert_eq!(
        ordinary
            .get_context()
            .spec_store
            .get_spec_storage_counts_for_testing(),
        (1, 0)
    );
    ordinary.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn preloaded_workers_share_the_index_and_refresh_independently() {
    use statsig_rust::global_configs::GlobalConfigs;

    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        disable_all_logging: Some(true),
        ..opts(&server)
    });
    let mut initial = seed();
    initial["sdk_configs"]["exposure_dedupe_ttl_ms"] = json!(1000);
    let parameters: Vec<_> = (0..1000).map(|i| format!("p{i}")).collect();
    initial["layer_configs"]["large_layer"] = json!({
        "type":"layer", "entity":"layer", "enabled":true, "idType":"userID", "salt":"l",
        "defaultValue":{}, "rules":[], "explicitParameters":parameters
    });
    stub_seed(&server, initial).await;
    publish(KEY, &options).await;

    let globals = GlobalConfigs::get_instance(KEY);
    let handle = MmapSpecs::load(KEY).unwrap();
    assert!(globals.use_sdk_config_value("testSetting", |v| v.is_none()));

    let attach =
        |key: &str, options| Statsig::new_with_preloaded_mmap_specs(key, Some(options), &handle);
    let worker = attach(KEY, options.clone());
    let sibling = attach(KEY, options.clone());
    assert!(Arc::ptr_eq(
        &worker.specs_snapshot(),
        &sibling.specs_snapshot()
    ));
    assert!(globals.use_sdk_config_value("testSetting", |v| v.is_some()));
    let user = StatsigUser::with_user_id("x");
    assert!(worker.check_gate(&user, "warm_gate"));
    let layer_params = |sdk: &Statsig| {
        sdk.get_layer(&user, "large_layer")
            .__evaluation
            .unwrap()
            .explicit_parameters
    };
    let first = layer_params(&worker);
    let second = layer_params(&sibling);
    assert_eq!(first.unperformant_to_vec(), parameters);
    assert!(std::ptr::eq(first.as_slice(), second.as_slice()));

    assert!(!attach("other-secret", options.clone()).is_config_spec_ready());
    let rejects = |options| !attach(KEY, Arc::new(options)).is_config_spec_ready();
    assert!(rejects(StatsigOptions {
        disable_network: Some(true),
        ..(*options).clone()
    }));
    assert!(rejects(StatsigOptions {
        disable_disk_access: Some(true),
        ..(*options).clone()
    }));
    // A capable publication may legitimately contain no live entities.
    let preserving_options = Arc::new(StatsigOptions {
        preserve_dcs_session_update_mode: Some(true),
        ..(*options).clone()
    });
    assert!(attach(KEY, preserving_options).is_config_spec_ready());

    server.reset().await;
    let mut next = seed();
    next["time"] = json!(101);
    next["sdk_configs"]["exposure_dedupe_ttl_ms"] = json!(2000);
    next["checksum"] = json!("new");
    next["feature_gates"]["warm_gate"]["defaultValue"] = json!(false);
    next["feature_gates"]["warm_gate"]["checksum"] = json!("72");
    stub_seed(&server, next).await;
    assert_eq!(
        worker.initialize_with_details().await.unwrap().source,
        SpecsSource::Network
    );
    assert_eq!(worker.specs_snapshot().time, 101);
    assert!(!worker.check_gate(&user, "warm_gate"));
    let late = attach(KEY, options);
    assert_eq!(
        globals.use_sdk_config_value("exposure_dedupe_ttl_ms", |v| v.and_then(|v| v.int_value)),
        Some(2000)
    );
    assert!(Arc::ptr_eq(
        &sibling.specs_snapshot(),
        &late.specs_snapshot()
    ));
    assert!(sibling.check_gate(&user, "warm_gate"));
    worker.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn cursor_only_refresh_protects_controls_from_an_older_archive() {
    use statsig_rust::{SpecsUpdate, global_configs::GlobalConfigs, networking::ResponseData};

    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(opts(&server));
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;

    let live = Statsig::new(KEY, Some(options.clone()));
    let store = live.get_context().spec_store;
    let mut current = seed();
    current["sdk_configs"]["testSetting"] = json!(false);
    current["checksum"] = json!("live");
    for time in [99, 103] {
        current["time"] = json!(time);
        store
            .set_values(SpecsUpdate {
                data: ResponseData::from_bytes(serde_json::to_vec(&current).unwrap()),
                source: SpecsSource::Network,
                received_at: time,
                source_api: None,
                has_updates: None,
            })
            .unwrap();
    }
    assert_eq!(live.specs_snapshot().time, 99);
    assert_eq!(store.get_current_specs_info().lcut, Some(103));
    let attached = Statsig::new_from_mmap(KEY, Some(options.clone()));
    assert_eq!(attached.specs_snapshot().time, 100);
    let controls = GlobalConfigs::get_instance(KEY);
    let setting = || controls.use_sdk_config_value("testSetting", |v| v.and_then(|v| v.bool_value));
    assert_eq!(setting(), Some(false));

    for (time, value, expected) in [(102, true, false), (103, true, true), (104, false, false)] {
        server.reset().await;
        current["time"] = json!(time);
        current["checksum"] = json!(format!("revision-{time}"));
        current["sdk_configs"]["testSetting"] = json!(value);
        stub_seed(&server, current.clone()).await;
        attached.initialize().await.unwrap();
        assert_eq!(attached.specs_snapshot().time, time);
        assert_eq!(setting(), Some(expected));
    }

    // Independently configured, ordinary SDKs retain their existing write behavior.
    server.reset().await;
    current["time"] = json!(100);
    current["sdk_configs"]["testSetting"] = json!(true);
    stub_seed(&server, current).await;
    let ordinary = Statsig::new(KEY, Some(options));
    assert!(!ordinary.has_mmap_bootstrap());
    ordinary.initialize().await.unwrap();
    assert_eq!(setting(), Some(true));
}

fn publish_settings(store: &statsig_rust::SpecStore, checksum: &str, setting: Option<bool>) {
    use statsig_rust::{SpecsUpdate, networking::ResponseData};

    // Equal LCUT with a different checksum is a valid replacement.
    let mut next = seed();
    next["checksum"] = json!(checksum);
    if let Some(setting) = setting {
        next["sdk_configs"]["testSetting"] = json!(setting);
    } else {
        next.as_object_mut().unwrap().remove("sdk_configs");
    }
    store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&next).unwrap()),
            source: SpecsSource::Network,
            received_at: 100,
            source_api: None,
            has_updates: None,
        })
        .unwrap();
}

#[test]
fn overlapping_ordinary_updates_keep_the_latest_sdk_configs() {
    let sdk = Statsig::new("ordinary-sdk-configs", None);
    let store = sdk.get_context().spec_store;
    let (entered_tx, entered_rx) = std::sync::mpsc::channel();
    let (resume_tx, resume_rx) = std::sync::mpsc::channel();
    let resume_rx = std::sync::Mutex::new(resume_rx);
    sdk.event_emitter
        .subscribe(SdkEvent::SPECS_UPDATED, move |event| {
            if let SdkEvent::SpecsUpdated { values, .. } = event {
                if values.checksum.as_deref() == Some("omitted") {
                    entered_tx.send(()).unwrap();
                    resume_rx
                        .lock()
                        .unwrap()
                        .recv_timeout(Duration::from_secs(5))
                        .unwrap();
                }
            }
        });
    let settings = Arc::new(std::sync::Mutex::new(Vec::new()));
    let recorded = Arc::clone(&settings);
    sdk.event_emitter
        .subscribe(SdkEvent::INTERNAL_SDK_CONFIGS_UPDATED, move |event| {
            if let SdkEvent::InternalSdkConfigsUpdated { sdk_configs } = event {
                recorded
                    .lock()
                    .unwrap()
                    .push(sdk_configs.get("testSetting").and_then(|v| v.bool_value));
            }
        });
    std::thread::scope(|threads| {
        threads.spawn(|| publish_settings(&store, "omitted", None));
        entered_rx.recv_timeout(Duration::from_secs(5)).unwrap();
        publish_settings(&store, "newer", Some(true));
        resume_tx.send(()).unwrap();
    });
    assert_eq!(*settings.lock().unwrap(), [Some(true)]);
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn first_initialize_announces_specs_updated_before_subscribing() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(opts(&server));
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    server.reset().await;
    stub_seed(&server, json!({"has_updates": false})).await;
    let sdk = Statsig::new_from_mmap(KEY, Some(options));
    publish_settings(
        &sdk.get_context().spec_store,
        "before-subscribe",
        Some(false),
    );

    let checksums = Arc::new(std::sync::Mutex::new(Vec::new()));
    let recorded = Arc::clone(&checksums);
    sdk.event_emitter
        .subscribe(SdkEvent::SPECS_UPDATED, move |event| {
            if let SdkEvent::SpecsUpdated { values, .. } = event {
                recorded
                    .lock()
                    .unwrap()
                    .push(values.checksum.as_deref().unwrap().to_owned());
            }
        });
    let configs = count_mmap_config_events(&sdk);
    sdk.initialize().await.unwrap();
    sdk.initialize().await.unwrap();
    assert_eq!(*checksums.lock().unwrap(), ["before-subscribe"]);
    assert_eq!(configs.load(Ordering::Relaxed), 0);
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn reentrant_refresh_delivers_current_specs_and_sdk_configs_after_bootstrap() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(opts(&server));
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    server.reset().await;
    stub_seed(&server, json!({"has_updates": false})).await;
    let sdk = Statsig::new_from_mmap(KEY, Some(options));
    let store = Arc::downgrade(&sdk.get_context().spec_store);
    let publish_configs = move |checksum: &str, configs| {
        publish_settings(&store.upgrade().unwrap(), checksum, configs);
    };

    let clear = publish_configs.clone();
    sdk.event_emitter
        .subscribe(SdkEvent::SPECS_UPDATED, move |event| {
            if matches!(
                event,
                SdkEvent::SpecsUpdated {
                    source: SpecsSource::Bootstrap,
                    ..
                }
            ) {
                let (sent, done) = std::sync::mpsc::channel();
                let update = clear.clone();
                std::thread::spawn(move || {
                    update("intermediate", Some(true));
                    let _ = sent.send(());
                });
                done.recv_timeout(Duration::from_secs(5)).unwrap();
                clear("clear", None);
            }
        });
    let checksums = Arc::new(std::sync::Mutex::new(Vec::new()));
    let recorded = Arc::clone(&checksums);
    sdk.event_emitter
        .subscribe(SdkEvent::SPECS_UPDATED, move |event| {
            if let SdkEvent::SpecsUpdated { values, .. } = event {
                recorded
                    .lock()
                    .unwrap()
                    .push(values.checksum.as_deref().unwrap().to_owned());
            }
        });
    let observed = Arc::new(std::sync::Mutex::new(Vec::new()));
    let results = observed.clone();
    sdk.event_emitter
        .subscribe_internal(SdkEvent::INTERNAL_SDK_CONFIGS_UPDATED, move |event| {
            if let SdkEvent::InternalSdkConfigsUpdated { sdk_configs } = event {
                let setting = sdk_configs.get("testSetting").and_then(|v| v.bool_value);
                results.lock().unwrap().push(setting);
                if setting.is_none() {
                    publish_configs("replacement", Some(false));
                }
            }
            true
        });
    sdk.initialize().await.unwrap();
    assert_eq!(
        sdk.specs_snapshot().checksum.as_deref(),
        Some("replacement")
    );
    // The revocation callback publishes the replacement before the queued clear is announced.
    assert_eq!(*checksums.lock().unwrap(), ["base", "replacement"]);
    assert_eq!(*observed.lock().unwrap(), [None, Some(false)]);
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn preloading_requires_explicit_opt_in() {
    if std::env::var_os(CHILD).is_none() {
        for control in [None, Some("0"), Some("true")] {
            run_child(control, true);
        }
        return;
    }
    let server = MockServer::start().await;
    let options = opts(&server);
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    assert!(MmapSpecs::load(KEY).is_none());
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn expiration_between_construction_and_initialize_revalidates_without_losing_source() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        disable_all_logging: Some(true),
        ..opts(&server)
    });
    stub_seed(&server, seed()).await;
    let ttl = Duration::from_secs(1);
    publish(KEY, &options).await;
    let handle = MmapSpecs::load_with_max_age(KEY, ttl).unwrap();
    let unbounded = MmapSpecs::load(KEY).unwrap();
    let worker = Statsig::new_with_mmap_specs(KEY, Some(options.clone()), ttl);
    assert!(worker.is_config_spec_ready());
    server.reset().await;
    Mock::given(path("/specs"))
        .and(query_param("sinceTime", "100"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({"has_updates":false})))
        .mount(&server)
        .await;
    tokio::time::sleep(ttl + Duration::from_millis(1)).await;
    // A late worker can attach the same publication when its handle has no age limit.
    assert!(
        Statsig::new_with_preloaded_mmap_specs(KEY, Some(options.clone()), &unbounded)
            .is_config_spec_ready()
    );
    assert!(Statsig::new_from_mmap(KEY, Some(options.clone())).is_config_spec_ready());
    assert!(!Statsig::new_with_mmap_specs(KEY, Some(options.clone()), ttl).is_config_spec_ready());
    let late = Statsig::new_with_preloaded_mmap_specs(KEY, Some(options), &handle);
    assert!(!late.is_config_spec_ready());
    let details = worker.initialize_with_details().await.unwrap();
    assert!(details.failure_details.is_none());
    assert!(details.is_config_spec_ready);
    assert_eq!(details.source, SpecsSource::Bootstrap);
    assert_eq!(
        server
            .received_requests()
            .await
            .unwrap()
            .iter()
            .filter(|r| r.url.path() == "/specs")
            .count(),
        1
    );
    server.reset().await;
    let mut fresh = seed();
    fresh["time"] = json!(200);
    stub_seed(&server, fresh).await;
    assert_eq!(
        late.initialize_with_details().await.unwrap().source,
        SpecsSource::Network
    );
    assert_eq!(late.specs_snapshot().time, 200);
    late.shutdown().await.unwrap();
    worker.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn mmap_default_environment_follows_background_and_foreground_refreshes() {
    if !enabled_child() {
        return;
    }
    use statsig_rust::evaluation::{
        evaluator::{Evaluator, SpecType},
        evaluator_context::{EvaluatorContext, IdListResolution},
    };
    use statsig_rust::gcir::gcir_formatter::GCIRFormatter;
    use statsig_rust::hashing::HashUtil;
    use statsig_rust::{ClientInitResponseOptions, HashAlgorithm};
    use utils::mock_event_logging_adapter::MockEventLoggingAdapter;

    let server = MockServer::start().await;
    let logs = Arc::new(MockEventLoggingAdapter::new());
    let options = Arc::new(StatsigOptions {
        event_logging_adapter: Some(logs.clone()),
        ..opts(&server)
    });
    let mut snapshot = seed();
    snapshot["condition_map"]["staging"] = json!({
        "type": "environment_field", "field": "tier", "operator": "any",
        "targetValue": ["staging"], "idType": "userID"
    });
    let gate = &mut snapshot["feature_gates"]["warm_gate"];
    gate["defaultValue"] = json!(false);
    gate["rules"] = json!([{
        "id": "staging", "name": "staging", "salt": "g", "conditions": ["staging"],
        "passPercentage": 100, "returnValue": true, "idType": "userID"
    }]);
    stub_seed(&server, snapshot.clone()).await;
    publish(KEY, &options).await;
    let worker = Statsig::new_from_mmap(KEY, Some(options.clone()));
    let sibling = Statsig::new_from_mmap(
        KEY,
        Some(Arc::new(StatsigOptions {
            specs_sync_interval_ms: Some(60_000),
            ..(*options).clone()
        })),
    );
    sibling.initialize().await.unwrap();
    let explicit = Statsig::new_from_mmap(
        KEY,
        Some(Arc::new(StatsigOptions {
            environment: Some("development".to_owned()),
            ..(*options).clone()
        })),
    );
    let user = StatsigUser::with_user_id("plain");
    assert!(worker.check_gate(&user, "warm_gate"));
    worker.initialize().await.unwrap();
    let pinned = worker.specs_snapshot();

    let logged_tier = |sdk: &Statsig, user: &StatsigUser| {
        let loggable = StatsigUserInternal::new(user, Some(sdk)).to_loggable();
        serde_json::to_value(loggable).unwrap()["statsigEnvironment"]["tier"].clone()
    };
    server.reset().await;
    snapshot["default_environment"] = json!("production");
    snapshot["time"] = json!(150);
    snapshot["checksum"] = json!("intermediate");
    stub_seed(&server, snapshot.clone()).await;
    assert_eventually_eq!(|| worker.specs_snapshot().time, 150, Duration::from_secs(8));
    assert!(!worker.check_gate(&user, "warm_gate"));
    assert_eq!(logged_tier(&worker, &user), "production");

    let internal = StatsigUserInternal::new(&user, Some(&worker));
    let hashing = HashUtil::new();
    let mut ctx = EvaluatorContext::new(
        &internal,
        &pinned,
        IdListResolution::Callback(&|_, _| false),
        &hashing,
        None,
        None,
        false,
        false,
    );
    Evaluator::evaluate(&mut ctx, "warm_gate", &SpecType::Gate).unwrap();
    assert!(
        ctx.result.bool_value,
        "the pinned rules still use their staging tier"
    );
    let options = ClientInitResponseOptions {
        hash_algorithm: Some(HashAlgorithm::None),
        ..Default::default()
    };
    let v1 = GCIRFormatter::generate_v1_format(&mut ctx, &options).unwrap();
    let v2 = GCIRFormatter::generate_v2_format(&mut ctx, &options).unwrap();
    let init_v2 = GCIRFormatter::generate_init_v2_format(&mut ctx, &options).unwrap();
    for (response, gate_value) in [
        (serde_json::to_value(v1).unwrap(), "value"),
        (serde_json::to_value(v2).unwrap(), "value"),
        (serde_json::to_value(init_v2).unwrap(), "v"),
    ] {
        assert_eq!(response["time"], 100);
        assert_eq!(response["feature_gates"]["warm_gate"][gate_value], true);
        assert_eq!(response["user"]["statsigEnvironment"]["tier"], "staging");
    }
    assert!(sibling.check_gate(&user, "warm_gate"));
    assert_eq!(logged_tier(&sibling, &user), "staging");
    assert!(!explicit.check_gate(&user, "warm_gate"));
    assert_eq!(logged_tier(&explicit, &user), "development");

    server.reset().await;
    snapshot
        .as_object_mut()
        .unwrap()
        .remove("default_environment");
    snapshot["time"] = json!(200);
    snapshot["checksum"] = json!("new");
    stub_seed(&server, snapshot).await;
    assert_eventually_eq!(|| worker.specs_snapshot().time, 200, Duration::from_secs(8));
    let after_removal = StatsigUser::with_user_id("after-removal");
    assert!(!worker.check_gate(&after_removal, "warm_gate"));
    worker.flush_events().await;
    {
        let payloads = logs.logged_payloads.lock().unwrap();
        let exposure = payloads
            .iter()
            .flat_map(|p| p.events.as_array().unwrap())
            .find(|event| {
                event["eventName"] == "statsig::gate_exposure"
                    && event["user"]["userID"] == "after-removal"
            })
            .expect("gate exposure for the worker after the background refresh");
        assert!(exposure["user"].get("statsigEnvironment").is_none());
    }
    sibling.initialize().await.unwrap();
    assert!(!sibling.check_gate(&user, "warm_gate"));
    assert!(logged_tier(&sibling, &user).is_null());
    let mut staging_user = StatsigUser::with_user_id("staging");
    staging_user.set_statsig_environment(Some([("tier", "staging")].into()));
    assert!(worker.check_gate(&staging_user, "warm_gate"));
    assert_eq!(logged_tier(&worker, &staging_user), "staging");
    sibling.shutdown().await.unwrap();
    worker.shutdown().await.unwrap();
}

#[cfg(feature = "ffi-support")]
#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn raw_config_exposures_keep_the_tier_used_before_the_callback() {
    use statsig_rust::{SpecsUpdate, networking::ResponseData};
    use utils::mock_event_logging_adapter::MockEventLoggingAdapter;

    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let logs = Arc::new(MockEventLoggingAdapter::new_with_background_flush(false));
    let options = Arc::new(StatsigOptions {
        event_logging_adapter: Some(logs.clone()),
        specs_sync_interval_ms: Some(60_000),
        ..opts(&server)
    });
    let mut snapshot = seed();
    snapshot["condition_map"]["staging"] = json!({
        "type": "environment_field", "field": "tier", "operator": "any",
        "targetValue": ["staging"], "idType": "userID"
    });
    snapshot["dynamic_configs"]["tier_config"] = json!({
        "type":"dynamic_config", "entity":"dynamic_config", "salt":"s", "enabled":true, "idType":"userID",
        "defaultValue":{"version": 0}, "rules":[{
            "id":"staging-rule", "name":"staging-rule", "salt":"r", "idType":"userID",
            "conditions":["staging"], "passPercentage":100, "returnValue":{"version":1}
        }]
    });
    stub_seed(&server, snapshot.clone()).await;
    publish(KEY, &options).await;
    let worker = Statsig::new_from_mmap(KEY, Some(options));
    worker.initialize().await.unwrap();
    let store = worker.get_context().spec_store;
    let mut publish = |lcut: u64, tier: Option<&str>| {
        snapshot["time"] = json!(lcut);
        snapshot["checksum"] = json!(lcut.to_string());
        snapshot["default_environment"] = json!(tier);
        store
            .did_receive_specs_update(SpecsUpdate {
                source: SpecsSource::Network,
                data: ResponseData::from_bytes(serde_json::to_vec(&snapshot).unwrap()),
                received_at: lcut,
                source_api: None,
                has_updates: Some(true),
            })
            .unwrap();
    };
    let user = StatsigUser::with_user_id("callback-user");
    let internal = StatsigUserInternal::new(&user, Some(&worker));
    let raw = worker.use_raw_dynamic_config_with_options_for_internal_user(
        &internal,
        "tier_config",
        Default::default(),
        |raw| {
            publish(101, None);
            serde_json::to_value(raw).unwrap()
        },
    );
    assert_eq!(raw["value"]["version"], 1);
    assert_eq!(raw["ruleID"], "staging-rule");

    let (raw_after, token) = worker
        .use_raw_dynamic_config_with_delayed_exposure_with_options_for_internal_user(
            &internal,
            "tier_config",
            true,
            |raw| {
                publish(102, Some("production"));
                serde_json::to_value(raw).unwrap()
            },
        );
    assert_eq!(raw_after["value"]["version"], 0);
    assert!(worker.log_delayed_exposure(&token.unwrap()));
    worker.flush_events().await;
    let current = serde_json::to_value(internal.to_loggable()).unwrap();
    assert_eq!(current["statsigEnvironment"]["tier"], "production");
    {
        let payloads = logs.logged_payloads.lock().unwrap();
        let exposures: Vec<_> = payloads
            .iter()
            .flat_map(|p| p.events.as_array().unwrap())
            .filter(|event| event["eventName"] == "statsig::config_exposure")
            .collect();
        assert_eq!(exposures.len(), 2);
        assert_eq!(exposures[0]["metadata"]["ruleID"], raw["ruleID"]);
        assert_eq!(
            exposures[0]["user"]["statsigEnvironment"]["tier"],
            "staging"
        );
        assert_eq!(exposures[1]["metadata"]["ruleID"], raw_after["ruleID"]);
        assert!(exposures[1]["user"].get("statsigEnvironment").is_none());
    }
    worker.shutdown().await.unwrap();
}

fn shared_control_specs(experiment_condition: Value, layer_conditions: &[&str]) -> Value {
    let mut specs = seed();
    specs["condition_map"] = json!({
        "targeting": experiment_condition,
        "in_control": {
            "type": "experiment_group", "field": "ranking", "operator": "any",
            "targetValue": ["Control"], "idType": "userID"
        }
    });
    specs["dynamic_configs"]["ranking"] = json!({
        "type": "dynamic_config", "entity": "experiment", "enabled": true, "isActive": true,
        "idType": "userID", "salt": "e", "defaultValue": {}, "explicitParameters": ["model"],
        "rules": [{
            "name": "Control", "id": "control", "groupName": "Control", "isExperimentGroup": true,
            "conditions": ["targeting"], "passPercentage": 100, "returnValue": {"model": "default"},
            "idType": "userID"
        }]
    });
    specs["layer_configs"]["ads"] = json!({
        "type": "layer", "entity": "layer", "enabled": true, "idType": "userID", "salt": "l",
        "defaultValue": {}, "rules": [{
            "name": "shared", "id": "shared", "conditions": layer_conditions, "passPercentage": 100,
            "returnValue": {"model": "default"}, "idType": "userID",
            "sharedControlExperiments": [{"name": "ranking", "controlGroupID": "control"}]
        }]
    });
    specs
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn shared_control_experiment_uses_the_layer_snapshot() {
    use statsig_rust::{SpecsUpdate, networking::ResponseData};

    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(opts(&server));
    let mut specs = shared_control_specs(
        json!({
            "type": "environment_field", "field": "tier", "operator": "any",
            "targetValue": ["staging"], "idType": "userID"
        }),
        &["in_control"],
    );
    stub_seed(&server, specs.clone()).await;
    publish(KEY, &options).await;
    let worker = Statsig::new_from_mmap(KEY, Some(options));

    // The targeting experiment emits this event after the layer evaluated its rules
    // and before it evaluates the shared-control experiment for the parameter exposure.
    specs["default_environment"] = json!("production");
    specs["time"] = json!(101);
    specs["checksum"] = json!("next");
    let store = worker.get_context().spec_store;
    let subscription = worker.subscribe(SdkEvent::EXPERIMENT_EVALUATED, move |_| {
        store
            .did_receive_specs_update(SpecsUpdate {
                source: SpecsSource::Network,
                data: ResponseData::from_bytes(serde_json::to_vec(&specs).unwrap()),
                received_at: 101,
                source_api: None,
                has_updates: Some(true),
            })
            .unwrap();
    });
    let layer = worker.get_layer(&StatsigUser::with_user_id("layer-user"), "ads");
    worker.unsubscribe_by_id(&subscription);
    assert_eq!(worker.specs_snapshot().time, 101);
    assert_eq!(layer.details.lcut, Some(100));
    assert_eq!(layer.rule_id, "shared");
    assert_eq!(
        serde_json::to_value(&layer.__user).unwrap()["statsigEnvironment"]["tier"],
        "staging"
    );
    assert_eq!(layer.__shared_control_exposures.len(), 1);
    assert_eq!(
        layer.__shared_control_exposures[0]
            .control_group_id
            .as_str(),
        "control"
    );
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn shared_control_layer_loads_experiment_exclusion_list() {
    use utils::mock_event_logging_adapter::MockEventLoggingAdapter;

    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let logs = Arc::new(MockEventLoggingAdapter::new_with_background_flush(false));
    let options = Arc::new(StatsigOptions {
        event_logging_adapter: Some(logs.clone()),
        lazy_load_id_lists: Some(true),
        ..opts(&server)
    });
    let mut specs = shared_control_specs(
        json!({"type":"unit_id", "operator":"not_in_segment_list",
               "targetValue":"excluded", "idType":"userID"}),
        &[],
    );
    let mut unconditional_control = specs["dynamic_configs"]["ranking"].clone();
    unconditional_control["rules"][0]["conditions"] = json!([]);
    unconditional_control["rules"][0]["id"] = json!("independent-control");
    specs["dynamic_configs"]["independent"] = unconditional_control.clone();
    unconditional_control["rules"][0]["id"] = json!("mapped-control");
    specs["dynamic_configs"]["mapped"] = unconditional_control;
    specs["condition_map"]["in_list"] = json!({
        "type":"unit_id", "operator":"in_segment_list", "targetValue":"excluded", "idType":"userID"
    });
    specs["override_rules"] = json!({"members": {
        "name":"members", "id":"members", "conditions":["in_list"], "passPercentage":100,
        "returnValue":true, "idType":"userID"
    }});
    specs["overrides"] = json!({"mapped":[{
        "new_config_name":"ranking", "rules":[{"rule_name":"members"}]
    }]});
    specs["layer_configs"]["ads"]["rules"][0]["sharedControlExperiments"] = json!([
        {"name":"ranking","controlGroupID":"control"}, {"name":"mapped","controlGroupID":"mapped-control"},
        {"name":"independent","controlGroupID":"independent-control"}
    ]);
    stub_seed(&server, specs).await;
    publish(KEY, &options).await;
    let worker = Statsig::new_from_mmap(KEY, Some(options));
    assert!(worker.is_config_spec_ready());

    let member = StatsigUser::with_user_id("member");
    let unavailable = worker.get_layer(&member, "ads");
    assert_eq!(unavailable.get_string("model", String::new()), "default");
    assert_eq!(unavailable.__shared_control_exposures.len(), 1);
    assert_eq!(
        unavailable.__shared_control_exposures[0]
            .allocated_experiment_name
            .as_str(),
        "independent"
    );
    assert!(
        unavailable
            .details
            .reason
            .ends_with(":PartialEvaluation:IdListLoadFailure")
    );

    let hash = statsig_rust::hashing::HashUtil::new().sha256("member");
    let body = format!("+{}\n", &hash[..8]);
    Mock::given(path("/ids"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({
            "excluded": {"name":"excluded", "url":format!("{}/excluded", server.uri()),
                         "size":body.len(), "creationTime":1, "fileID":"1"}
        })))
        .mount(&server)
        .await;
    Mock::given(path("/excluded"))
        .respond_with(ResponseTemplate::new(200).set_body_string(body))
        .expect(1)
        .mount(&server)
        .await;
    let details = worker.initialize_with_details().await.unwrap();
    assert_eq!(details.is_id_list_ready, Some(true));

    let excluded = worker.get_layer(&member, "ads");
    assert_eq!(excluded.get_string("model", String::new()), "default");
    assert!(!excluded.details.reason.contains("PartialEvaluation"));
    let control = worker.get_layer(&StatsigUser::with_user_id("other"), "ads");
    assert_eq!(control.get_string("model", String::new()), "default");
    worker.shutdown().await.unwrap();
    let payloads = logs.logged_payloads.lock().unwrap();
    let mut controls = std::collections::BTreeSet::new();
    for event in payloads.iter().flat_map(|p| p.events.as_array().unwrap()) {
        let metadata = &event["metadata"];
        if let Some(experiment) = metadata["allocatedExperiment"]
            .as_str()
            .filter(|e| !e.is_empty())
        {
            controls.insert((
                event["user"]["userID"].as_str().unwrap(),
                experiment,
                metadata["ruleID"].as_str().unwrap(),
            ));
        }
    }
    assert_eq!(
        controls,
        [
            ("member", "independent", "independent-control"),
            ("other", "ranking", "control"),
            ("other", "mapped", "mapped-control"),
            ("other", "independent", "independent-control"),
        ]
        .into()
    );
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn local_list_timeout_keeps_only_confirmed_remote_control_exposures() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        lazy_load_id_lists: Some(true),
        experimental_flags: Some(["remote_id_lists".into()].into()),
        disable_all_logging: Some(true),
        ..opts(&server)
    });
    let mut specs = shared_control_specs(
        json!({"type":"unit_id", "operator":"not_in_segment_list",
               "targetValue":"local", "idType":"userID"}),
        &[],
    );
    specs["condition_map"]["remote"] = specs["condition_map"]["targeting"].clone();
    specs["condition_map"]["remote"]["targetValue"] = json!("remote");
    specs["dynamic_configs"]["remote_exp"] = specs["dynamic_configs"]["ranking"].clone();
    specs["dynamic_configs"]["remote_exp"]["rules"][0]["conditions"] = json!(["remote"]);
    specs["layer_configs"]["ads"]["rules"][0]["sharedControlExperiments"]
        .as_array_mut()
        .unwrap()
        .push(json!({"name":"remote_exp","controlGroupID":"control"}));
    stub_seed(&server, specs).await;
    publish(KEY, &options).await;

    Mock::given(path("/ids"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({
            "local": {"name":"local", "url":format!("{}/local", server.uri()),
                      "size":10, "creationTime":1, "fileID":"local"},
            "remote": {"name":"remote", "url":format!("{}/remote", server.uri()),
                       "size":10, "creationTime":1, "fileID":"remote", "lookupMode":"remote"}
        })))
        .mount(&server)
        .await;
    Mock::given(path("/local"))
        .respond_with(ResponseTemplate::new(200).set_delay(Duration::from_secs(5)))
        .mount(&server)
        .await;

    let worker = Statsig::new_from_mmap(KEY, Some(options));
    assert!(worker.is_config_spec_ready());
    let details = worker.initialize_with_details().await.unwrap();
    assert_eq!(details.is_id_list_ready, Some(true));

    // The rule requires non-membership. An omitted answer is not a confirmed "no".
    for (id, reply, expected) in [
        ("known", json!({"is_member":false}), vec!["remote_exp"]),
        ("unknown", json!({}), vec![]),
    ] {
        let _lookup = Mock::given(method("POST"))
            .and(path("/v1/id_list_membership"))
            .and(wiremock::matchers::body_partial_json(
                json!({"list_id":"remote", "id":id}),
            ))
            .respond_with(ResponseTemplate::new(200).set_body_json(reply))
            .expect(1)
            .mount_as_scoped(&server)
            .await;
        let layer = worker.get_layer(&StatsigUser::with_user_id(id), "ads");
        assert!(
            layer
                .details
                .reason
                .ends_with(":PartialEvaluation:IdListLoadTimeout")
        );
        let exposed: Vec<_> = layer
            .__shared_control_exposures
            .iter()
            .map(|e| e.allocated_experiment_name.as_str())
            .collect();
        assert_eq!(exposed, expected, "{id}");
    }
    worker.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn zero_init_timeout_still_notifies_mmap_config_subscribers_once() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        init_timeout_ms: Some(0),
        disable_all_logging: Some(true),
        ..opts(&server)
    });
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    server.reset().await;
    stub_seed(&server, json!({"has_updates": false})).await;
    // At the initial paused tick the zero deadline expires before Tokio polls initialization.
    tokio::task::spawn_blocking(move || {
        tokio::runtime::Builder::new_current_thread()
            .enable_all()
            .start_paused(true)
            .build()
            .unwrap()
            .block_on(async {
                let worker = Statsig::new_from_mmap(KEY, Some(options));
                let events = count_mmap_config_events(&worker);
                for _ in 0..2 {
                    assert!(worker.initialize().await.is_err());
                    let details = worker.get_initialize_details();
                    assert!(!details.init_success);
                    assert_eq!(
                        details.failure_details.unwrap().reason,
                        "Initialization timed out"
                    );
                    assert!(details.is_config_spec_ready);
                    assert_eq!(details.source, SpecsSource::Bootstrap);
                    assert_eq!(events.load(Ordering::Relaxed), 1);
                }
                tokio::time::resume();
                worker.shutdown().await.unwrap();
            });
    })
    .await
    .unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn unchanged_response_keeps_the_attached_snapshot() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        disable_all_logging: Some(true),
        specs_sync_interval_ms: Some(60_000),
        ..opts(&server)
    });
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    server.reset().await;
    Mock::given(path("/specs"))
        .and(query_param("sinceTime", "100"))
        .and(query_param("checksum", "base"))
        .and(query_param("accept_deltas", "true"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({"has_updates": false})))
        .expect(1)
        .mount(&server)
        .await;

    let worker = Statsig::new_from_mmap(KEY, Some(options));
    let baseline = worker.specs_snapshot();
    let details = worker.initialize_with_details().await.unwrap();
    assert!(details.init_success && details.is_config_spec_ready);
    assert!(details.failure_details.is_none());
    assert_eq!(details.source, SpecsSource::Bootstrap);
    assert!(Arc::ptr_eq(&worker.specs_snapshot(), &baseline));
    assert!(worker.check_gate(&StatsigUser::with_user_id("x"), "warm_gate"));
    worker.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn failed_foreground_refresh_retains_mmap_until_the_next_poll() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        disable_all_logging: Some(true),
        state_read_primary_attempts: Some(1),
        ..opts(&server)
    });
    let mut initial = seed();
    let gates = &mut initial["feature_gates"];
    let mut unchecked = gates["warm_gate"].clone();
    unchecked.as_object_mut().unwrap().remove("checksum");
    gates["equal"] = unchecked.clone();
    gates["changed"] = unchecked;
    gates["warm_gate"]["sessionUpdateMode"] = json!("live");
    initial["dynamic_configs"]["stable"] = json!({
        "type":"dynamic_config", "entity":"dynamic_config", "enabled":true, "idType":"userID",
        "salt":"c", "rules":[], "checksum":"2", "defaultValue":{"on":true}, "sessionUpdateMode":"live"
    });
    stub_seed(&server, initial.clone()).await;
    publish(KEY, &options).await;
    server.reset().await;
    let conditional_request = || {
        Mock::given(path("/specs"))
            .and(query_param("sinceTime", "100"))
            .and(query_param("checksum", "base"))
    };
    MmapSpecs::preload_keys(&[KEY], &[]).unwrap();
    let worker = Statsig::new(KEY, Some(options));
    let baseline = worker.specs_snapshot();
    conditional_request()
        .respond_with(ResponseTemplate::new(503))
        .with_priority(1)
        .up_to_n_times(1)
        .expect(1)
        .mount(&server)
        .await;
    let mut updated = initial;
    updated["feature_gates"]["changed"]["defaultValue"] = json!(false);
    updated["time"] = json!(101);
    updated["checksum"] = json!("next");
    conditional_request()
        .respond_with(ResponseTemplate::new(200).set_body_json(updated))
        .mount(&server)
        .await;
    worker.initialize().await.unwrap();
    let details = worker.get_initialize_details();
    assert!(details.init_success);
    assert!(worker.is_initialized());
    assert!(details.failure_details.is_some());
    assert!(details.is_config_spec_ready);
    assert_eq!(details.source, SpecsSource::Bootstrap);
    assert!(Arc::ptr_eq(&baseline, &worker.specs_snapshot()));
    assert!(worker.check_gate(&StatsigUser::with_user_id("reader"), "warm_gate"));
    assert_eventually_eq!(|| worker.specs_snapshot().time, 101, Duration::from_secs(8));
    let user = StatsigUser::with_user_id("reader");
    assert!(worker.check_gate(&user, "equal"));
    assert!(!worker.check_gate(&user, "changed"));
    #[cfg(feature = "testing")]
    assert_eq!(
        worker
            .get_context()
            .spec_store
            .get_spec_storage_counts_for_testing(),
        (4, 3)
    );
    worker.shutdown().await.unwrap();
}

#[path = "direct_mmap_specs_tests/adapter_tests.rs"]
mod adapter_tests;

#[path = "direct_mmap_specs_tests/preload_tests.rs"]
mod preload_tests;
