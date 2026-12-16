use super::*;
use statsig_rust::{
    SpecAdapterConfig,
    SpecsAdapterType::{self, DataStore, NetworkHttp},
    StatsigHttpSpecsAdapter,
};
use utils::mock_data_store::MockDataStore;

fn source(adapter_type: SpecsAdapterType, specs_url: Option<String>) -> SpecAdapterConfig {
    SpecAdapterConfig {
        adapter_type,
        specs_url,
        init_timeout_ms: 1000,
        authentication_mode: None,
        ca_cert_path: None,
        client_cert_path: None,
        client_key_path: None,
        domain_name: None,
    }
}

async fn published_handle(server: &MockServer) -> MmapSpecs {
    let options = opts(server);
    stub_seed(server, seed()).await;
    publish(KEY, &options).await;
    let handle = MmapSpecs::load(KEY).unwrap();
    server.reset().await;
    handle
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn follower_refreshes_from_its_configured_source() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let handle = published_handle(&server).await;
    Mock::given(path("/fallback"))
        .respond_with(ResponseTemplate::new(404))
        .expect(0)
        .mount(&server)
        .await;
    let mut successor = seed();
    successor["time"] = json!(101);
    successor["checksum"] = json!("next");
    let user = StatsigUser::with_user_id("test");
    for (first, store_supports_polling, startup_requests, poll_requests) in [
        (DataStore, true, 0, 0),
        (DataStore, false, 0, 1),
        (NetworkHttp, true, 1, 1),
    ] {
        let store = Arc::new(
            MockDataStore::new_with_byte_cache(store_supports_polling).with_read_only(true),
        );
        store.mock_json_bytes(&successor.to_string());
        let _http = Mock::given(path("/specs"))
            .and(query_param("sinceTime", "100"))
            .and(query_param("checksum", "base"))
            .respond_with(ResponseTemplate::new(200).set_body_json(&successor))
            .expect(startup_requests)
            .mount_as_scoped(&server)
            .await;
        let options = opts(&server);
        let mut sources = vec![
            source(DataStore, None),
            source(NetworkHttp, options.specs_url.clone()),
            source(NetworkHttp, Some(format!("{}/fallback", server.uri()))),
        ];
        if matches!(first, NetworkHttp) {
            sources.swap(0, 1);
        }
        let options = StatsigOptions {
            data_store: Some(store.clone()),
            spec_adapters_config: Some(sources),
            disable_all_logging: Some(true),
            ..options
        };
        let sdk = Statsig::new_with_preloaded_mmap_specs(KEY, Some(Arc::new(options)), &handle);
        assert!(sdk.check_gate(&user, "warm_gate"));
        assert_eq!(store.num_get_bytes_calls(), 0);
        assert!(sdk.initialize_with_details().await.unwrap().init_success);
        assert_eq!(sdk.specs_snapshot().time, 101);
        let request = store.last_get_bytes_request.lock().unwrap().clone();
        if startup_requests == 0 {
            let request = request.expect("the first source must receive the saved cursor");
            assert_eq!(request.since_time, Some(100));
            assert_eq!(request.checksum.as_deref(), Some("base"));
        } else {
            assert!(request.is_none());
        }
        let mut next = successor.clone();
        next["time"] = json!(102);
        next["checksum"] = json!("latest");
        store.mock_json_bytes(&next.to_string());
        let _poll = Mock::given(path("/specs"))
            .and(query_param("sinceTime", "101"))
            .and(query_param("checksum", "next"))
            .respond_with(ResponseTemplate::new(200).set_body_json(next))
            .expect(poll_requests)
            .mount_as_scoped(&server)
            .await;
        assert_eventually_eq!(|| sdk.specs_snapshot().time, 102, Duration::from_secs(8));
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn follower_timeout_continues_the_same_datastore_initialization() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let handle = published_handle(&server).await;
    Mock::given(path("/ids"))
        .respond_with(ResponseTemplate::new(200).set_body_json(json!({})))
        .mount(&server)
        .await;
    let started = Arc::new(tokio::sync::Semaphore::new(0));
    let release = Arc::new(tokio::sync::Semaphore::new(0));
    let store = MockDataStore::new_with_byte_cache(true)
        .with_read_only(true)
        .with_blocked_initialize(started.clone(), release.clone());
    let mut successor = seed();
    successor["time"] = json!(101);
    successor["checksum"] = json!("next");
    store.mock_json_bytes(&successor.to_string());
    let sdk = Statsig::new_with_preloaded_mmap_specs(
        KEY,
        Some(Arc::new(StatsigOptions {
            data_store: Some(Arc::new(store)),
            disable_all_logging: Some(true),
            init_timeout_ms: Some(5000),
            ..opts(&server).suppress_diagnostic_output(true)
        })),
        &handle,
    );

    let (details, ()) = tokio::join!(sdk.initialize_with_details(), async {
        let entered = tokio::time::timeout(Duration::from_secs(3), started.acquire())
            .await
            .expect("datastore initialization should start before the deadline")
            .unwrap();
        drop(entered);
        tokio::time::pause();
        tokio::time::advance(Duration::from_secs(5)).await;
    });
    tokio::time::resume();
    let details = details.unwrap();
    assert_eq!(
        details.failure_details.unwrap().reason,
        "Initialization timed out"
    );
    assert!(details.is_config_spec_ready);
    assert_eq!(details.source, SpecsSource::Bootstrap);
    assert!(sdk.check_gate(&StatsigUser::with_user_id("x"), "warm_gate"));

    tokio::time::pause();
    let retry = sdk.initialize_with_details().await.unwrap();
    // Let both timeout handlers reach the blocked store before releasing it.
    tokio::time::sleep(Duration::from_millis(1)).await;
    tokio::time::resume();
    assert_eq!(
        retry.failure_details.unwrap().reason,
        "Initialization timed out"
    );
    assert!(retry.is_config_spec_ready);

    release.add_permits(1);
    sdk.statsig_runtime
        .await_tasks_with_tag("start_background_tasks")
        .await;
    assert_eventually_eq!(|| sdk.specs_snapshot().time, 101, Duration::from_secs(8));
    let tasks = sdk.statsig_runtime.get_running_task_ids();
    let count = |tag: &str| tasks.iter().filter(|(name, _)| name == tag).count();
    assert_eq!(started.available_permits(), 1, "datastore initialize calls");
    assert_eq!(count("http_id_list_bg_sync"), 1);
    assert_eq!(count("data_store_specs_adapter"), 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn writable_store_skips_the_handle_and_publishes_from_http() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let handle = published_handle(&server).await;
    let mut network = seed();
    network["time"] = json!(101);
    network["checksum"] = json!("http");
    let network_bytes = serde_json::to_vec(&network).unwrap();
    Mock::given(path("/specs"))
        .respond_with(ResponseTemplate::new(200).set_body_json(&network))
        .expect(1)
        .mount(&server)
        .await;
    let writer = Arc::new(MockDataStore::new_with_byte_cache(false).with_write_once());
    let leader = Statsig::new_with_preloaded_mmap_specs(
        KEY,
        Some(Arc::new(StatsigOptions {
            data_store: Some(writer.clone()),
            disable_all_logging: Some(true),
            ..opts(&server)
        })),
        &handle,
    );
    assert_eq!(leader.specs_snapshot().time, 0);
    leader.initialize().await.unwrap();
    assert_eventually!(|| writer.stored_json_bytes().as_deref() == Some(network_bytes.as_slice()));
    assert_eq!(writer.num_set_bytes_calls(), 1);
    leader.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn configured_bootstrap_requires_an_http_source() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let handle = published_handle(&server).await;
    let attach =
        |options| Statsig::new_with_preloaded_mmap_specs(KEY, Some(Arc::new(options)), &handle);

    let http = attach(StatsigOptions {
        spec_adapters_config: Some(vec![
            source(DataStore, None),
            source(NetworkHttp, Some(format!("{}/worker", server.uri()))),
        ]),
        ..opts(&server)
    });
    assert_eq!(http.specs_snapshot().time, 100);

    let store_only = attach(StatsigOptions {
        spec_adapters_config: Some(vec![source(DataStore, None)]),
        data_store: Some(Arc::new(MockDataStore::new(true).with_read_only(true))),
        ..opts(&server)
    });
    assert!(!store_only.is_config_spec_ready());
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn custom_adapter_refreshes_explicit_worker_bootstrap() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    stub_seed(&server, seed()).await;
    let options = opts(&server);
    publish(KEY, &options).await;
    MmapSpecs::preload_keys(&[KEY], &[]).unwrap();
    server.reset().await;

    let mut newer = seed();
    newer["time"] = json!(101);
    newer["checksum"] = json!("new");
    Mock::given(path("/specs"))
        .and(query_param("sinceTime", "100"))
        .and(query_param("checksum", "base"))
        .respond_with(ResponseTemplate::new(200).set_body_json(newer))
        .expect(1)
        .mount(&server)
        .await;
    let sdk = Statsig::new(
        KEY,
        Some(Arc::new(StatsigOptions {
            specs_adapter: Some(Arc::new(StatsigHttpSpecsAdapter::new(
                KEY,
                Some(&options),
                None,
            ))),
            disable_network: Some(true),
            ..options
        })),
    );
    assert_eq!(sdk.specs_snapshot().time, 100);
    sdk.initialize().await.unwrap();
    assert_eq!(sdk.specs_snapshot().time, 101);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn missing_local_specs_fail_initialization_but_keep_the_snapshot_ready() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let handle = published_handle(&server).await;
    let dir = tempfile::tempdir().unwrap();
    let adapter = statsig_rust::StatsigLocalFileSpecsAdapter::new(
        KEY,
        dir.path().to_str().unwrap(),
        None,
        false,
        true,
    );
    let options = StatsigOptions {
        specs_adapter: Some(Arc::new(adapter)),
        disable_all_logging: Some(true),
        ..opts(&server)
    };
    let worker = Statsig::new_with_preloaded_mmap_specs(KEY, Some(Arc::new(options)), &handle);
    assert!(matches!(
        worker.initialize().await,
        Err(statsig_rust::StatsigErr::FileError(_))
    ));
    let details = worker.get_initialize_details();
    assert!(!details.init_success);
    assert!(details.is_config_spec_ready);
    assert!(worker.check_gate(&StatsigUser::with_user_id("reader"), "warm_gate"));
    worker.shutdown().await.unwrap();
}
