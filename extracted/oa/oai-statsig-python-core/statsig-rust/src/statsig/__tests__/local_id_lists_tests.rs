use super::*;
use crate::id_lists_adapter::{IdList, IdListMetadata};
use rusty_fork::rusty_fork_test;

#[test]
fn timed_out_local_revision_stays_missing_only_for_the_current_getter() {
    let list = IdList {
        metadata: IdListMetadata {
            name: "members".into(),
            url: "http://localhost/file".into(),
            file_id: Some("file".into()),
            size: 10,
            creation_time: 1,
        },
        ids: Arc::new(Default::default()),
    };
    let wait = LocalIdListWait {
        remaining: Duration::ZERO,
        timed_out: [(
            "members".into(),
            TimedOutLocalRevision::Observed(list.metadata.file_version().membership_revision()),
        )]
        .into(),
        ..LocalIdListWait::new(DEFAULT_LAZY_ID_LIST_LOAD_TIMEOUT)
    };
    let mut data = SpecStoreData::default();
    data.id_lists = Arc::new([("members".into(), list.clone())].into());
    let data = Arc::new(data);
    assert!(
        !wait
            .retain_timeouts(data.clone())
            .id_lists
            .contains_key("members")
    );
    assert!(data.id_lists.contains_key("members"));
    assert!(Arc::ptr_eq(
        &data,
        &LocalIdListWait::new(DEFAULT_LAZY_ID_LIST_LOAD_TIMEOUT).retain_timeouts(data.clone())
    ));

    let mut changed = data.as_ref().clone();
    let mut next = list;
    next.metadata.size += 1;
    changed.id_lists = Arc::new([("members".into(), next)].into());
    let changed = Arc::new(changed);
    assert!(Arc::ptr_eq(
        &changed,
        &wait.retain_timeouts(changed.clone())
    ));
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn sync_and_async_hydration_retries_preserve_the_first_local_list_timeout() {
    use crate::{StatsigUser, statsig::DynamicConfigEvaluationState};
    use base64::{Engine, engine::general_purpose::STANDARD};
    use serde_json::json;
    use sha2::{Digest, Sha256};
    use wiremock::{Mock, MockServer, ResponseTemplate, matchers::path};

    for asynchronous in [false, true] {
        let server = MockServer::start().await;
        let body = br#"{"answer":"default"}"#;
        let sha = Sha256::digest(body)
            .iter()
            .map(|byte| format!("{byte:02x}"))
            .collect::<String>();
        let blob_path = format!("/v1/dynamic_config_value/{sha}");
        let member = STANDARD.encode(Sha256::digest(b"member"));
        let list = format!("+{}\n", &member[..8]);
        Mock::given(path("/specs")).respond_with(ResponseTemplate::new(200).set_body_json(json!({
            "dynamic_configs": {"config": {
                "type":"dynamic_config", "entity":"dynamic_config", "enabled":true,
                "salt":"salt", "idType":"userID", "version":1, "loadMode":"lazy",
                "defaultValue":{"value":blob_path},
                "remoteConfigMetadata":{"sha256":sha,"byteLength":body.len(),"contentType":"application/json","compression":"none"},
                "rules":[{"id":"member-rule","name":"member-rule","idType":"userID","passPercentage":100,
                    "conditions":["membership"],"returnValue":{"answer":"member"}}]
            }},
            "condition_map":{"membership":{"type":"unit_id","operator":"in_segment_list","targetValue":"members","idType":"userID"}},
            "feature_gates":{},"layer_configs":{},"experiment_to_layer":{},"time":1,"has_updates":true
        }))).mount(&server).await;
        Mock::given(path("/ids")).respond_with(ResponseTemplate::new(200).set_body_json(json!({
            "members":{"name":"members","fileID":"first","creationTime":1,"size":list.len(),"url":format!("{}/list",server.uri())}
        }))).mount(&server).await;
        Mock::given(path("/list"))
            .respond_with(
                ResponseTemplate::new(206)
                    .insert_header(
                        "Content-Range",
                        format!("bytes 0-{}/{}", list.len() - 1, list.len()),
                    )
                    .set_body_string(list)
                    .set_delay(Duration::from_millis(250)),
            )
            .expect(1)
            .mount(&server)
            .await;
        Mock::given(path(blob_path))
            .respond_with(
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(body),
            )
            .mount(&server)
            .await;
        let sdk = Statsig::new(
            "secret-local-retry",
            Some(Arc::new(StatsigOptions {
                specs_url: Some(format!("{}/specs", server.uri())),
                id_lists_url: Some(format!("{}/ids", server.uri())),
                remote_config_value_source_url: Some(server.uri()),
                enable_lazy_load_dc_to_lazy_load: Some(true),
                lazy_load_id_lists: Some(true),
                disable_all_logging: Some(true),
                disable_country_lookup: Some(true),
                disable_disk_access: Some(true),
                ..Default::default()
            })),
        );
        sdk.initialize().await.unwrap();
        let user = StatsigUser::with_user_id("member");
        let internal = sdk.internalize_user(&user);
        let mut state = DynamicConfigEvaluationState::new(true, sdk.lazy_id_list_load_timeout);
        let (_, pending) = if asynchronous {
            sdk.evaluate_lazy_dynamic_config_attempt(&internal, "config", true, true, &mut state)
                .await
        } else {
            sdk.evaluate_lazy_dynamic_config_sync_attempt(
                &internal, "config", true, true, &mut state,
            )
        };
        assert_eq!(pending.unwrap().as_str(), "config");
        assert!(state.local_wait.remaining.is_zero());
        // Let the actual HTTP response publish before the hydration retry. Test
        // the retry boundary directly so this race doesn't require a narrow
        // scheduler-dependent gap between the local-list and hydration waits.
        tokio::time::timeout(Duration::from_secs(3), async {
            while !sdk.spec_store.load_data().id_lists.contains_key("members") {
                tokio::time::sleep(Duration::from_millis(1)).await;
            }
        })
        .await
        .unwrap();
        sdk.spec_store
            .resolve_dynamic_config("config")
            .await
            .unwrap();
        let (outcome, pending) = if asynchronous {
            sdk.evaluate_lazy_dynamic_config_attempt(&internal, "config", true, true, &mut state)
                .await
        } else {
            sdk.evaluate_lazy_dynamic_config_sync_attempt(
                &internal, "config", true, true, &mut state,
            )
        };
        assert!(pending.is_none());
        assert_eq!(
            outcome.evaluation.unwrap().rule_id.unwrap().as_str(),
            "default"
        );
        assert!(
            outcome
                .details
                .reason
                .ends_with(":PartialEvaluation:IdListLoadTimeout")
        );
        // Only this getter keeps the timeout. The following getter sees the
        // successfully published list and selects the member rule.
        assert_eq!(
            sdk.get_dynamic_config(&user, "config").rule_id,
            "member-rule"
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn timed_out_getter_masks_another_callers_publication_before_its_worker_starts() {
    use crate::{StatsigUser, statsig::DynamicConfigEvaluationState};
    let (mut sdk, _provider) =
        crate::statsig::tests::setup_lazy_config_test_with_options(StatsigOptions {
            enable_lazy_load_dc_to_lazy_load: Some(true),
            ..Default::default()
        })
        .await;
    let LocalIdLists::Worker(adapter) = &sdk.id_lists_adapter else {
        panic!("HTTP adapter required")
    };
    let adapter = Arc::clone(adapter);
    // Keep this caller's queued worker unpolled on the test's current-thread
    // runtime. The second caller below runs independently and shares the store.
    let owned_runtime = std::mem::replace(&mut sdk.statsig_runtime, StatsigRuntime::get_runtime());
    let mut state = DynamicConfigEvaluationState::new(true, sdk.lazy_id_list_load_timeout);
    let first = sdk.ensure_spec_id_lists_with_wait(
        "lazy-config",
        &SpecType::DynamicConfig,
        &mut state.local_wait,
    );
    assert!(matches!(first.status, LazyIdListLoadStatus::Timeout));
    assert_eq!(adapter.lazy_revision_read_count_for_test(), 0);
    std::thread::spawn({
        let adapter = Arc::clone(&adapter);
        move || {
            tokio::runtime::Builder::new_current_thread()
                .enable_all()
                .build()
                .unwrap()
                .block_on(adapter.process_id_list("lazy-members"))
                .unwrap()
        }
    })
    .join()
    .unwrap();
    assert!(
        sdk.spec_store
            .load_data()
            .id_lists
            .contains_key("lazy-members")
    );
    assert_eq!(
        adapter.lazy_revision_read_count_for_test(),
        0,
        "the first caller's record is still empty"
    );
    let user = StatsigUser::with_user_id("lazy-member");
    let internal = sdk.internalize_user(&user);
    let (retry, _) = sdk.evaluate_lazy_dynamic_config_sync_attempt(
        &internal,
        "lazy-config",
        true,
        true,
        &mut state,
    );
    let retry = Statsig::dynamic_config_from_outcome("lazy-config", retry);
    assert_eq!(retry.get_opt::<bool>("loaded"), Some(false));
    assert!(
        retry
            .details
            .reason
            .ends_with(":PartialEvaluation:IdListLoadTimeout")
    );
    assert_eq!(
        sdk.get_dynamic_config(&user, "lazy-config")
            .get_opt::<bool>("loaded"),
        Some(true)
    );
    sdk.statsig_runtime.shutdown();
    sdk.statsig_runtime = owned_runtime;
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn cold_id_list_reads_capture_revisions_only_for_hydration_retries() {
    use crate::StatsigUser;
    for enabled in [None, Some(false), Some(true)] {
        for route in ["gate", "experiment", "config", "async_config"] {
            let (sdk, _provider) =
                crate::statsig::tests::setup_lazy_config_test_with_options(StatsigOptions {
                    enable_lazy_load_dc_to_lazy_load: enabled,
                    ..Default::default()
                })
                .await;
            let LocalIdLists::Worker(adapter) = &sdk.id_lists_adapter else {
                panic!("HTTP adapter required")
            };
            assert_eq!(adapter.lazy_revision_read_count_for_test(), 0);
            let user = StatsigUser::with_user_id("lazy-member");
            match route {
                "gate" => assert!(sdk.get_feature_gate(&user, "lazy-list-gate").value),
                "experiment" => assert_eq!(
                    sdk.get_experiment(&user, "lazy-experiment")
                        .get_opt::<String>("group")
                        .as_deref(),
                    Some("member")
                ),
                "config" => assert_eq!(
                    sdk.get_dynamic_config(&user, "lazy-config")
                        .get_opt::<bool>("loaded"),
                    Some(true)
                ),
                _ => assert_eq!(
                    sdk.get_dynamic_config_async(&user, "lazy-config")
                        .await
                        .get_opt::<bool>("loaded"),
                    Some(true)
                ),
            }
            let expected =
                usize::from(enabled == Some(true) && matches!(route, "config" | "async_config"));
            assert_eq!(
                adapter.lazy_revision_read_count_for_test(),
                expected,
                "{enabled:?} {route}"
            );
            sdk.shutdown().await.unwrap();
        }
    }
}

rusty_fork_test! {
    #[test]
    fn local_wait_environment_requires_positive_milliseconds_and_lazy_loading() {
        // Isolate process environment changes before any SDK runtimes start.
        let options = StatsigOptions {
            lazy_load_id_lists: Some(true),
            ..Default::default()
        };
        unsafe { std::env::remove_var(LAZY_ID_LIST_LOAD_TIMEOUT_ENV); }
        assert_eq!(lazy_id_list_load_timeout(&options), Duration::from_millis(120));
        for value in ["", "0", "-1", "30ms", "1.5", " 30", "4294967296"] {
            unsafe { std::env::set_var(LAZY_ID_LIST_LOAD_TIMEOUT_ENV, value); }
            assert_eq!(lazy_id_list_load_timeout(&options), Duration::from_millis(120), "{value}");
        }
        for value in [1_u32, 30, 120, 250, u32::MAX] {
            unsafe { std::env::set_var(LAZY_ID_LIST_LOAD_TIMEOUT_ENV, value.to_string()); }
            assert_eq!(lazy_id_list_load_timeout(&options), Duration::from_millis(u64::from(value)));
        }
        for enabled in [None, Some(false)] {
            let eager = StatsigOptions { lazy_load_id_lists: enabled, ..Default::default() };
            assert_eq!(lazy_id_list_load_timeout(&eager), Duration::from_millis(120));
        }
    }
}
