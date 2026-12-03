use super::*;
use rusty_fork::rusty_fork_test;

rusty_fork_test! {
    #[test]
    fn negotiation_requires_local_opt_in_and_a_positive_cursor() {
        const ENV: &str = "STATSIG_ACCEPT_NO_UPDATE_204";
        for (setting, enabled) in [
            (None, false),
            (Some("false"), false),
            (Some("0"), false),
            (Some("yes"), false),
            (Some("true"), true),
            (Some("1"), true),
        ] {
            // Isolated test process.
            unsafe {
                match setting {
                    Some(value) => std::env::set_var(ENV, value),
                    None => std::env::remove_var(ENV),
                }
            }
            let adapter = StatsigHttpSpecsAdapter::new("secret-opt-in", None, None);
            for lcut in [None, Some(0), Some(42)] {
                let info = SpecsInfo { lcut, ..SpecsInfo::empty() };
                let mut args = adapter.get_request_args(&info, SpecsSyncTrigger::Manual, true);
                adapter.negotiate_no_update(&mut args);
                let params = args.query_params.unwrap();
                let expected = (enabled && lcut == Some(42)).then_some("true");
                assert_eq!(
                    params.get("accept_no_update_204").map(String::as_str),
                    expected,
                    "setting={setting:?}, lcut={lcut:?}",
                );
            }
        }
    }
}

#[test]
fn rejects_unavailable_or_inconsistent_204s() {
    let requested = SpecsInfo {
        lcut: Some(42),
        checksum: Some("first".into()),
        ..SpecsInfo::empty()
    };
    let mut data = ResponseData::from_bytes(Vec::new());
    assert!(!confirms_no_update(&data, &requested));
    data.append_header("x-since-time".into(), "42".into());
    assert!(!confirms_no_update(&data, &requested));
    data.append_header("x-cache-hit".into(), "true".into());
    assert!(confirms_no_update(&data, &requested));
    let mut newer = requested.clone();
    newer.lcut = Some(43);
    assert!(!confirms_no_update(&data, &newer));
    data.append_header("x-checksum".into(), "different".into());
    assert!(!confirms_no_update(&data, &requested));
}

#[cfg(not(feature = "custom_network_provider"))]
mod http {
    use super::*;
    use wiremock::{
        Mock, MockServer, Request, ResponseTemplate,
        matchers::{method, query_param, query_param_is_missing},
    };

    fn snapshot(time: u64, checksum: &str) -> serde_json::Value {
        serde_json::json!({
            "feature_gates": {}, "dynamic_configs": {}, "layer_configs": {},
            "condition_map": {}, "experiment_to_layer": {},
            "time": time, "checksum": checksum, "has_updates": true
        })
    }

    fn unchanged() -> ResponseTemplate {
        ResponseTemplate::new(204)
            .insert_header("x-since-time", "42")
            .insert_header("x-cache-hit", "true")
    }

    #[tokio::test]
    async fn repeated_polls_share_a_url_and_preserve_specs_until_the_next_update() {
        use SpecsSyncTrigger::{Background, Initial, Manual};

        let server = MockServer::start().await;
        let options = StatsigOptions {
            enable_dcs_deltas: Some(true),
            specs_url: Some(format!("{}/v2/download_config_specs", server.uri())),
            ..StatsigOptions::default()
        };
        let key = "secret-poll-204";
        let mut adapter = StatsigHttpSpecsAdapter::new(key, Some(&options), None);
        adapter.accept_no_update_204 = true;
        let store = Arc::new(SpecStore::new(
            key,
            key.into(),
            StatsigRuntime::get_runtime(),
            Arc::default(),
            Some(&options),
        ));
        adapter.initialize_spec_store(store.clone());

        let with_body =
            || Mock::given(method("GET")).and(query_param_is_missing("accept_no_update_204"));
        with_body()
            .and(query_param_is_missing("sinceTime"))
            .respond_with(ResponseTemplate::new(200).set_body_json(snapshot(42, "first")))
            .expect(1)
            .mount(&server)
            .await;
        let sync = |trigger| adapter.manually_sync_specs(store.get_current_specs_info(), trigger);
        sync(Initial).await.unwrap();
        let first = store.load_data();
        assert_eq!(first.lcut(), 42);

        let legacy_body = r#"{"has_updates":false}"#;
        let legacy = ResponseTemplate::new(200).set_body_raw(legacy_body, "application/json");
        with_body()
            .and(query_param("sinceTime", "42"))
            .respond_with(legacy.clone())
            .expect(2)
            .mount(&server)
            .await;
        let raw = adapter
            .fetch_specs_from_network(store.get_current_specs_info(), Manual)
            .await
            .unwrap();
        let hydrated = adapter
            .fetch_hydrated_specs_from_network(store.get_current_specs_info(), Manual)
            .await
            .unwrap();
        for mut response in [raw, hydrated] {
            assert_eq!(response.data.read_to_string().unwrap(), legacy_body);
        }

        const QUERY: &str = "sinceTime=42&accept_deltas=true&accept_no_update_204=true&checksum=first&supports_proto=true";
        let poll = async |response: ResponseTemplate| {
            let _mock = Mock::given(method("GET"))
                .and(|req: &Request| req.url.query() == Some(QUERY))
                .respond_with(response)
                .expect(1)
                .mount_as_scoped(&server)
                .await;
            sync(Background).await.unwrap();
        };
        let confirmed = unchanged()
            .insert_header("x-checksum", "first")
            .insert_header("x-deltas-used", "true");
        for response in [confirmed, legacy] {
            poll(response).await;
            assert!(Arc::ptr_eq(&first, &store.load_data()));
        }
        poll(ResponseTemplate::new(200).set_body_json(snapshot(43, "second"))).await;
        let latest = store.get_current_specs_info();
        assert_eq!(latest.lcut, Some(43));
        assert_eq!(latest.checksum.as_deref(), Some("second"));
        assert_eq!(server.received_requests().await.unwrap().len(), 6);
    }

    rusty_fork_test! {
        #[test]
        fn conditional_writers_accept_bodyless_polls() {
            // Isolated process, before starting the runtime.
            unsafe { std::env::set_var("STATSIG_ACCEPT_NO_UPDATE_204", "true"); }
            tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap()
                .block_on(check_writers());
        }
    }

    async fn check_writers() {
        use crate::{
            StatsigLocalFileSpecsAdapter,
            hashing::djb2,
            interned_values::{InternedStore, MmapSyncCursor, MmapWriteOutcome},
        };
        use std::fs;

        let server = MockServer::start().await;
        Mock::given(method("GET"))
            .and(query_param("sinceTime", "42"))
            .and(query_param("accept_no_update_204", "true"))
            .respond_with(unchanged())
            .expect(2)
            .mount(&server)
            .await;
        let url = format!("{}/v2/download_config_specs", server.uri());
        let key = "secret-conditional-writer-204";
        let dir = tempfile::tempdir().unwrap();
        let file = dir.path().join(format!("{}_specs.json", djb2(key)));
        let initial = serde_json::to_vec(&snapshot(42, "first")).unwrap();
        fs::write(&file, &initial).unwrap();
        let adapter = StatsigLocalFileSpecsAdapter::new(
            key,
            dir.path().to_str().unwrap(),
            Some(url.clone()),
            false,
            false,
        );
        adapter.fetch_and_write_to_file().await.unwrap();
        assert_eq!(fs::read(file).unwrap(), initial);

        let cursor = MmapSyncCursor {
            lcut: 42,
            checksum: None,
        };
        let result =
            InternedStore::fetch_and_write_mmap_with_specs_url_if_changed(key, &url, Some(&cursor))
                .await
                .unwrap();
        assert_eq!(result, MmapWriteOutcome::NoUpdate);
    }
}
