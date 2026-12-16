use std::sync::Arc;

use crate::{
    ClientInitResponseOptions, MmapSpecs, SpecsSource, SpecsUpdate, SpecsUpdateListener, Statsig,
    StatsigOptions, StatsigUser,
    hashing::HashAlgorithm,
    interned_values::InternedStore,
    snapshot_evaluation_session::SnapshotInitializeMode,
    spec_store::snapshot_backing_tests::{inline_proto, proto_update},
    specs_response::statsig_config_specs as pb,
};
use rusty_fork::rusty_fork_test;
use serde_json::{Value, json};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{path, query_param},
};

fn full_specs() -> Value {
    let config = |checksum, mode| {
        json!({
            "type":"dynamic_config", "entity":"dynamic_config", "salt":"s", "enabled":true,
            "idType":"userID", "rules":[], "defaultValue":{"on":true},
            "checksum":checksum, "sessionUpdateMode": mode
        })
    };
    json!({
        "feature_gates":{}, "layer_configs":{}, "condition_map":{}, "experiment_to_layer":{},
        "time":100, "has_updates":true, "checksum":"base", "response_format":"dcs-v2",
        "dynamic_configs":{
            "first":config("1", Some("live")), "second":config("2", None),
            "stable":config("3", Some("live"))
        }
    })
}

fn membership_delta() -> SpecsUpdate {
    let config = |mode: Option<&str>| pb::Spec {
        salt: "s".into(),
        id_type: Some(pb::IdType {
            id_type: Some(pb::id_type::IdType::KnownIdType(
                pb::KnownIdType::UserId as i32,
            )),
        }),
        session_update_mode: mode.map(str::to_string),
        ..inline_proto(json!({"on": true}))
    };
    proto_update(
        101,
        vec![
            ("first", 1, config(None)),
            ("second", 2, config(Some("live"))),
            ("stable", 3, config(Some("live"))),
        ],
        true,
        &[],
        6,
    )
}

fn responses(sdk: &Statsig, expected_live: &[&str], lcut: u64) -> Vec<Value> {
    let user = StatsigUser::with_user_id("session-modes");
    let session = sdk.snapshot_evaluation_session();
    let mut responses = Vec::new();
    for checksummed in [false, true] {
        let options = ClientInitResponseOptions {
            hash_algorithm: Some(HashAlgorithm::None),
            previous_response_hash: checksummed.then(String::new),
            ..Default::default()
        };
        let ordinary = sdk.get_client_init_response_with_options(&user, &options);
        assert_eq!(ordinary.time, lcut);
        assert_eq!(ordinary.dynamic_configs.len(), 3);
        assert_eq!(ordinary.full_checksum.is_some(), checksummed);
        responses.push(json!(ordinary));
        for mode in [
            SnapshotInitializeMode::Full,
            SnapshotInitializeMode::LiveOverlay,
        ] {
            let result = session
                .generate_client_initialize_response(&user, None, &options, mode)
                .unwrap();
            let overlay = mode == SnapshotInitializeMode::LiveOverlay;
            assert_eq!(result.response.time, lcut);
            assert_eq!(
                result
                    .live_entity_names
                    .dynamic_configs
                    .iter()
                    .map(|n| n.as_str())
                    .collect::<Vec<_>>(),
                expected_live
            );
            assert_eq!(
                result.response.dynamic_configs.len(),
                if overlay { expected_live.len() } else { 3 }
            );
            for name in expected_live {
                assert!(
                    result
                        .response
                        .dynamic_configs
                        .keys()
                        .any(|key| key.as_str() == *name)
                );
            }
            assert_eq!(
                result.response.full_checksum.is_some(),
                checksummed && !overlay
            );
            assert_eq!(result.live_seed_checksum.is_some(), !overlay);
            assert_eq!(result.live_overlay_checksum.is_some(), overlay);
            responses.push(json!([
                result.response,
                result.live_entity_names,
                result.live_seed_checksum,
                result.live_overlay_checksum
            ]));
        }
    }
    responses
}

rusty_fork_test! {
    #[test]
    #[cfg_attr(feature = "custom_network_provider", ignore = "requires the default HTTP client")]
    fn live_initialize_matches_network_before_and_after_mmap_delta() {
        isolated_parity(false);
    }

    #[test]
    #[cfg_attr(feature = "custom_network_provider", ignore = "requires the default HTTP client")]
    fn compiled_workers_attach_independent_plans_to_v3_before_first_delta() {
        isolated_parity(true);
    }
}

fn isolated_parity(enabled: bool) {
    let directory = tempfile::tempdir().unwrap();
    // Only the forked test process writes archives or registers a worker bootstrap.
    unsafe {
        for name in ["TMPDIR", "TMP", "TEMP"] {
            std::env::set_var(name, directory.path());
        }
        std::env::set_var(
            "STATSIG_COMPILED_EVALUATION",
            if enabled { "1" } else { "0" },
        );
        std::env::set_var("STATSIG_ENABLE_MMAP_SPECS", "1");
        std::env::set_var("STATSIG_ENABLE_MMAP_V3_WRITE", "1");
        std::env::set_var("STATSIG_DISABLE_MMAP_V2_WRITE", "1");
    }
    tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .unwrap()
        .block_on(run_parity(enabled));
}

async fn run_parity(enabled: bool) {
    const KEY: &str = "secret-live-mmap-parity";
    let server = MockServer::start().await;
    let options = Arc::new(StatsigOptions {
        specs_url: Some(format!("{}/specs", server.uri())),
        preserve_dcs_session_update_mode: Some(true),
        enable_dcs_deltas: Some(true),
        id_lists_url: Some(format!("{}/lists", server.uri())),
        disable_remote_telemetry: Some(true),
        fallback_to_statsig_api: Some(false),
        disable_all_logging: Some(true),
        disable_country_lookup: Some(true),
        specs_sync_interval_ms: Some(60_000),
        ..Default::default()
    });
    Mock::given(path("/specs"))
        .respond_with(ResponseTemplate::new(200).set_body_json(full_specs()))
        .mount(&server)
        .await;
    Mock::given(path("/lists"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({})))
        .mount(&server)
        .await;
    let network = Statsig::new(KEY, Some(options.clone()));
    assert_eq!(
        network.initialize_with_details().await.unwrap().source,
        SpecsSource::Network
    );
    InternedStore::fetch_and_write_mmap_with_specs_url(KEY, options.specs_url.as_deref().unwrap())
        .await
        .unwrap();
    let direct = Statsig::new_from_mmap(KEY, Some(options.clone()));
    MmapSpecs::preload_keys(&[KEY], &[]).unwrap();
    let worker = Statsig::new(KEY, Some(options.clone()));
    let sibling = Statsig::new(KEY, Some(options));
    let first = worker.get_context().spec_store.load_data();
    let other = sibling.get_context().spec_store.load_data();
    assert!(Arc::ptr_eq(&first.snapshot, &other.snapshot));
    assert!(
        worker
            .get_context()
            .spec_store
            .preloaded_mmap_specs()
            .unwrap()
            .data
            .compiled
            .is_none()
    );
    for data in [&first, &other, &direct.get_context().spec_store.load_data()] {
        assert_eq!(data.compiled.is_some(), enabled);
        if let Some(plan) = &data.compiled {
            assert!(Arc::ptr_eq(plan.source(), &data.snapshot));
        }
    }
    if enabled {
        assert!(!Arc::ptr_eq(
            first.compiled.as_ref().unwrap(),
            other.compiled.as_ref().unwrap()
        ));
    }
    assert!(direct.is_config_spec_ready() && worker.is_config_spec_ready());
    let initial = responses(&network, &["first", "stable"], 100);
    for sdk in [&direct, &worker] {
        assert_eq!(responses(sdk, &["first", "stable"], 100), initial);
    }

    server.reset().await;
    Mock::given(path("/lists"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({})))
        .mount(&server)
        .await;
    Mock::given(path("/specs"))
        .and(query_param("sinceTime", "100"))
        .and(query_param("checksum", "base"))
        .respond_with(
            ResponseTemplate::new(200)
                .set_body_bytes(membership_delta().data.read_to_bytes().unwrap())
                .insert_header("content-type", "application/octet-stream")
                .insert_header("content-encoding", "statsig-br")
                .insert_header("x-deltas-used", "true"),
        )
        .expect(1)
        .mount(&server)
        .await;
    assert_eq!(
        worker.initialize_with_details().await.unwrap().source,
        SpecsSource::Network
    );
    network
        .get_context()
        .spec_store
        .did_receive_specs_update(membership_delta())
        .unwrap();
    let updated = responses(&network, &["second", "stable"], 101);
    assert_eq!(responses(&worker, &["second", "stable"], 101), updated);
    let stable = crate::interned_string::InternedString::from_str_ref("stable");
    assert!(
        worker
            .specs_snapshot()
            .dynamic_configs
            .get(&stable)
            .unwrap()
            .is_mmap()
    );
    assert_eq!(responses(&direct, &["first", "stable"], 100), initial);
    sibling.shutdown().await.unwrap();
    direct.shutdown().await.unwrap();
    worker.shutdown().await.unwrap();
    network.shutdown().await.unwrap();
}
