use super::*;
use crate::networking::{NetworkProvider, Response};
use parking_lot::Mutex;
use std::sync::atomic::{AtomicBool, AtomicU16, Ordering};

#[derive(Default)]
struct Provider {
    mixed_origins: bool,
    calls: Mutex<Vec<String>>,
    requests: Mutex<Vec<RequestArgs>>,
    file_status: AtomicU16,
    manifest_status: AtomicU16,
    skip_files: AtomicBool,
}

impl Provider {
    fn new(manifest_status: u16, file_status: u16, skip_files: bool) -> Self {
        Self {
            file_status: AtomicU16::new(file_status),
            manifest_status: AtomicU16::new(manifest_status),
            skip_files: AtomicBool::new(skip_files),
            ..Self::default()
        }
    }
}

#[async_trait]
impl NetworkProvider for Provider {
    fn does_not_follow_redirects(&self) -> bool {
        true
    }

    async fn send(&self, _: &HttpMethod, args: &RequestArgs) -> Response {
        self.calls.lock().push(args.url.clone());
        self.requests.lock().push(args.clone());
        let manifest = args.url.contains("manifest");
        let primary = args.url.starts_with("https://proxy.test");
        let status = if primary {
            if manifest {
                self.manifest_status.load(Ordering::SeqCst)
            } else {
                self.file_status.load(Ordering::SeqCst)
            }
        } else {
            200
        };
        let body = if manifest {
            let lists: HashMap<_, _> = (0..12)
                .map(|n| {
                    let name = format!("list{n}");
                    (
                        name.clone(),
                        IdListMetadata {
                            name,
                            url: if self.mixed_origins && n != 8 {
                                format!("https://proxy.test/file{n}")
                            } else {
                                format!("https://statsigcdn.openai.com/file{n}")
                            },
                            size: 10,
                            file_id: Some("generation1".into()),
                            creation_time: 1,
                        },
                    )
                })
                .collect();
            if self.skip_files.load(Ordering::SeqCst) {
                b"{}".to_vec()
            } else {
                serde_json::to_vec(&lists).unwrap()
            }
        } else {
            b"+AAAAAAAA\n".to_vec()
        };
        Response {
            status_code: Some(status),
            data: Some(ResponseData::from_bytes_with_headers(
                body,
                (status == 429).then(|| [("retry-after".into(), "2".into())].into()),
            )),
            error: None,
        }
    }
    async fn send_without_redirects(&self, method: &HttpMethod, args: &RequestArgs) -> Response {
        self.send(method, args).await
    }
}

#[derive(Default)]
struct Listener(AtomicU16);
impl IdListsUpdateListener for Listener {
    fn get_current_id_list_metadata(&self) -> IdListsResponse {
        HashMap::new()
    }
    fn did_receive_id_list_updates(&self, _: HashMap<String, IdListUpdate>) {
        self.0.fetch_add(1, Ordering::SeqCst);
    }
}

#[tokio::test(start_paused = true)]
async fn files_count_once_per_refresh_and_manifest_success_does_not_reset_them() {
    let provider = Arc::new(Provider::new(200, 503, false));
    let listener = Arc::new(Listener::default());
    let mut adapter = StatsigHttpIdListsAdapter::new(
        "secret-test",
        &StatsigOptions {
            id_lists_url: Some("https://proxy.test/manifest".into()),
            download_id_list_file_api: Some("https://proxy.test".into()),
            fallback_to_statsig_api: Some(true),
            ..Default::default()
        },
    );
    let network_provider: Arc<dyn NetworkProvider> = provider.clone();
    adapter.set_network_provider_for_test(Arc::downgrade(&network_provider));
    adapter.set_listener(listener.clone());
    for refresh in 1..=10 {
        provider.calls.lock().clear();
        assert_eq!(
            adapter.refresh(RefreshTrigger::Background).await.is_ok(),
            refresh % 5 == 0
        );
        let calls = provider.calls.lock();
        assert_eq!(
            calls
                .iter()
                .filter(|url| url.starts_with("https://proxy.test/file"))
                .count(),
            24
        );
        assert_eq!(
            calls
                .iter()
                .filter(|url| url.starts_with("https://statsigcdn.openai.com/file"))
                .count(),
            if refresh % 5 == 0 { 12 } else { 0 }
        );
        assert_eq!(listener.0.load(Ordering::SeqCst), refresh / 5);
    }
    // Foreground success does not change the background streak; skipped files do not either.
    for _ in 0..4 {
        assert!(adapter.refresh(RefreshTrigger::Background).await.is_err());
    }
    assert!(adapter.sync_id_lists().await.is_ok());
    provider.skip_files.store(true, Ordering::SeqCst);
    assert!(adapter.refresh(RefreshTrigger::Background).await.is_ok());
    provider.skip_files.store(false, Ordering::SeqCst);
    assert!(adapter.refresh(RefreshTrigger::Background).await.is_ok());
    // A terminal file failure breaks the eligible streak and never contacts the CDN.
    for _ in 0..4 {
        assert!(adapter.refresh(RefreshTrigger::Background).await.is_err());
    }
    provider.file_status.store(401, Ordering::SeqCst);
    provider.calls.lock().clear();
    assert!(adapter.refresh(RefreshTrigger::Background).await.is_err());
    assert_eq!(provider.calls.lock().len(), 13);
    provider.file_status.store(503, Ordering::SeqCst);
    assert!(adapter.refresh(RefreshTrigger::Background).await.is_err());
    provider.file_status.store(200, Ordering::SeqCst);
    assert!(adapter.refresh(RefreshTrigger::Background).await.is_ok());
    provider.file_status.store(503, Ordering::SeqCst);
    assert!(adapter.refresh(RefreshTrigger::Background).await.is_err());
}

#[tokio::test(start_paused = true)]
async fn manifest_has_its_own_cadence_and_terminal_statuses_never_fallback() {
    let provider = Arc::new(Provider::new(503, 200, true));
    let mut adapter = StatsigHttpIdListsAdapter::new(
        "secret-test",
        &StatsigOptions {
            id_lists_url: Some("https://proxy.test/manifest".into()),
            fallback_to_statsig_api: Some(true),
            ..Default::default()
        },
    );
    assert!(adapter.pending_start.is_none());
    adapter.transport.fallback_url = Some("https://cdn.test/manifest".into());
    let network_provider: Arc<dyn NetworkProvider> = provider.clone();
    adapter.set_network_provider_for_test(Arc::downgrade(&network_provider));
    adapter.set_listener(Arc::new(Listener::default()));
    for n in 1..=10 {
        provider.calls.lock().clear();
        assert_eq!(
            adapter.refresh(RefreshTrigger::Background).await.is_ok(),
            n % 5 == 0
        );
        assert_eq!(provider.calls.lock().len(), if n % 5 == 0 { 3 } else { 2 });
    }
    for status in [400, 401, 403, 405, 413, 429, 501] {
        provider.manifest_status.store(status, Ordering::SeqCst);
        provider.calls.lock().clear();
        assert!(adapter.refresh(RefreshTrigger::Initialize).await.is_err());
        assert_eq!(provider.calls.lock().len(), 1);
    }
}

#[tokio::test(start_paused = true)]
async fn configured_primary_budget_controls_manifests_and_each_file() {
    for (attempts, manifests, files) in [
        (None, 2, 2),
        (Some(0), 2, 2),
        (Some(-1), 2, 2),
        (Some(4294967296), 2, 2),
        (Some(1), 1, 1),
        (Some(2), 2, 2),
        (Some(3), 3, 3),
    ] {
        let provider = Arc::new(Provider::new(503, 503, false));
        let mut adapter = StatsigHttpIdListsAdapter::new(
            &format!("secret-id-budget-{attempts:?}"),
            &StatsigOptions {
                id_lists_url: Some("https://proxy.test/manifest".into()),
                download_id_list_file_api: Some("https://proxy.test".into()),
                state_read_primary_attempts: attempts,
                ..Default::default()
            },
        );
        let network_provider: Arc<dyn NetworkProvider> = provider.clone();
        adapter.set_network_provider_for_test(Arc::downgrade(&network_provider));
        adapter.set_listener(Arc::new(Listener::default()));
        let mut events = adapter.ops_stats.subscribe_for_test();
        assert!(adapter.refresh(RefreshTrigger::Initialize).await.is_err());
        assert_eq!(provider.calls.lock().len(), manifests);
        let mut manifest_indices = Vec::new();
        while let Ok(event) = events.try_recv() {
            if let crate::observability::ops_stats::OpsStatsEvent::Diagnostics(event) = event {
                if let Some(marker) = event.marker {
                    let marker = serde_json::to_value(marker).unwrap();
                    if marker["key"] == "get_id_list_sources"
                        && marker["step"] == "network_request"
                        && marker["action"] == "start"
                    {
                        manifest_indices.push(marker["attempt"].as_u64().unwrap());
                    }
                }
            }
        }
        assert_eq!(manifest_indices, (0..manifests as u64).collect::<Vec<_>>());
        provider.calls.lock().clear();
        provider.requests.lock().clear();
        provider.manifest_status.store(200, Ordering::SeqCst);
        assert!(adapter.refresh(RefreshTrigger::Initialize).await.is_err());
        let calls = provider.calls.lock();
        for file in 0..12 {
            assert_eq!(
                calls
                    .iter()
                    .filter(|url| **url == format!("https://proxy.test/file{file}"))
                    .count(),
                files
            );
        }
        assert_eq!(calls.len(), 1 + 12 * files);
        for request in provider
            .requests
            .lock()
            .iter()
            .filter(|request| request.url.contains("/file"))
        {
            assert_eq!(request.headers.as_ref().unwrap()["Range"], "bytes=0-");
            assert_eq!(request.retries, 0);
        }
        let mut file_indices = Vec::new();
        while let Ok(event) = events.try_recv() {
            if let crate::observability::ops_stats::OpsStatsEvent::Diagnostics(event) = event {
                if let Some(marker) = event.marker {
                    let marker = serde_json::to_value(marker).unwrap();
                    if marker["key"] == "get_id_list"
                        && marker["step"] == "network_request"
                        && marker["action"] == "start"
                    {
                        file_indices.push(marker["attempt"].as_u64().unwrap());
                    }
                }
            }
        }
        for index in 0..manifests as u64 {
            assert_eq!(
                file_indices.iter().filter(|value| **value == index).count(),
                12
            );
        }
    }
}

fn proxy_adapter(provider: &Arc<Provider>) -> StatsigHttpIdListsAdapter {
    let mut adapter = StatsigHttpIdListsAdapter::new(
        "secret-throttle",
        &StatsigOptions {
            id_lists_url: Some("https://proxy.test/manifest".into()),
            download_id_list_file_api: Some("https://proxy.test".into()),
            fallback_to_statsig_api: Some(true),
            experimental_flags: Some(["state_read_429_retry".into()].into()),
            ..Default::default()
        },
    );
    let network: Arc<dyn NetworkProvider> = provider.clone();
    adapter.set_network_provider_for_test(Arc::downgrade(&network));
    adapter.set_listener(Arc::new(Listener::default()));
    adapter
}

#[tokio::test(start_paused = true)]
async fn manifest_and_queued_files_wait_for_the_proxy_before_retrying() {
    for (manifest, file) in [(429, 200), (200, 429)] {
        let provider = Arc::new(Provider::new(manifest, file, false));
        let adapter = proxy_adapter(&provider);
        let listener = Arc::new(Listener::default());
        adapter.set_listener(listener.clone());
        let mut refresh = Box::pin(adapter.sync_id_lists());
        assert!(futures::poll!(&mut refresh).is_pending());
        let initial = provider.calls.lock().len();
        // The provider replies synchronously, so only the first failure reaches the wire.
        assert_eq!(initial, if manifest == 429 { 1 } else { 2 });
        provider.manifest_status.store(200, Ordering::SeqCst);
        provider.file_status.store(200, Ordering::SeqCst);
        tokio::time::advance(Duration::from_millis(1999)).await;
        assert!(futures::poll!(&mut refresh).is_pending());
        assert_eq!(provider.calls.lock().len(), initial);
        assert_eq!(listener.0.load(Ordering::SeqCst), 0);

        refresh.await.unwrap();
        assert_eq!(listener.0.load(Ordering::SeqCst), 1);
        let calls = provider.calls.lock();
        assert_eq!(calls.len(), 14); // manifest + 12 files + one retry
        assert_eq!(
            calls
                .iter()
                .filter(|url| **url == calls[initial - 1])
                .count(),
            2
        );
    }
}

#[tokio::test(start_paused = true)]
async fn exhausted_file_throttle_allows_other_origins_and_cached_bases() {
    use crate::sdk_event_emitter::SdkEventEmitter;

    let dir = tempfile::tempdir().unwrap();
    let provider = Arc::new(Provider {
        mixed_origins: true,
        ..Provider::new(200, 200, false)
    });
    let worker = |lazy| {
        let options = StatsigOptions {
            id_lists_url: Some("https://proxy.test/manifest".into()),
            fallback_to_statsig_api: Some(true),
            lazy_load_id_lists: Some(lazy),
            shared_id_lists_dir: Some(dir.path().display().to_string()),
            experimental_flags: Some(
                [
                    "state_read_429_retry".into(),
                    "partial_id_list_refresh".into(),
                ]
                .into(),
            ),
            ..Default::default()
        };
        let store = Arc::new(SpecStore::new(
            "secret-test",
            "worker".into(),
            StatsigRuntime::get_runtime(),
            Arc::new(SdkEventEmitter::default()),
            Some(&options),
        ));
        let mut adapter =
            StatsigHttpIdListsAdapter::new_with_store("secret-test", &options, store.clone());
        let network: Arc<dyn NetworkProvider> = provider.clone();
        adapter.set_network_provider_for_test(Arc::downgrade(&network));
        (Arc::new(adapter), store)
    };
    // list9 sorts last, outside the initial window of concurrent downloads.
    let (first, _) = worker(true);
    first.sync_id_lists().await.unwrap();
    first.process_id_list("list9").await.unwrap();
    provider.calls.lock().clear();
    provider.file_status.store(429, Ordering::SeqCst);
    let (adapter, store) = worker(false);
    assert!(adapter.sync_id_lists().await.is_err());
    let data = store.load_data();
    assert_eq!(data.id_lists.len(), 2);
    assert!(data.id_lists["list8"].ids.contains("AAAAAAAA"));
    assert!(data.id_lists["list9"].ids.contains("AAAAAAAA"));
    let calls = std::mem::take(&mut *provider.calls.lock());
    let mut counts = HashMap::new();
    for url in calls
        .iter()
        .filter(|u| u.starts_with("https://proxy.test/file"))
    {
        *counts.entry(url).or_insert(0) += 1;
    }
    assert!(counts.len() <= ID_LIST_DOWNLOAD_CONCURRENCY);
    assert_eq!(counts.values().max(), Some(&2));

    provider.file_status.store(200, Ordering::SeqCst);
    adapter.refresh(RefreshTrigger::Background).await.unwrap();
    let calls = provider.calls.lock();
    assert_eq!(calls.len(), 11);
    assert_eq!(store.load_data().id_lists.len(), 12);
}

#[tokio::test(start_paused = true)]
async fn persistent_throttle_gets_one_early_refresh() {
    let provider = Arc::new(Provider::new(429, 200, true));
    let adapter = Arc::new(proxy_adapter(&provider));
    let runtime = StatsigRuntime::get_runtime();
    assert!(
        adapter
            .clone()
            .start(&runtime, Arc::new(Listener::default()))
            .await
            .is_err()
    );
    assert_eq!(provider.calls.lock().len(), 2);
    adapter
        .clone()
        .schedule_background_sync(&runtime)
        .await
        .unwrap();
    tokio::time::sleep(Duration::from_secs(20)).await;
    assert_eq!(
        provider.calls.lock().as_slice(),
        ["https://proxy.test/manifest"; 3]
    );
    adapter.shutdown(Duration::from_secs(1)).await.unwrap();
}
