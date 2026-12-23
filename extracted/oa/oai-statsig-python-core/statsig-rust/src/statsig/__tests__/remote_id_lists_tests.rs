use super::*;
use crate::StatsigUser;
#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

fn options_with_remote_id_lists() -> StatsigOptions {
    StatsigOptions {
        experimental_flags: Some(["remote_id_lists".into()].into()),
        ..Default::default()
    }
}

fn test_resolver() -> Arc<RemoteIdListResolver> {
    let opts = Arc::new(StatsigOptions {
        id_lists_url: Some("http://127.0.0.1/v1/get_id_lists".into()),
        ..options_with_remote_id_lists()
    });
    let runtime = StatsigRuntime::get_runtime();
    let client = Arc::new(RemoteIdListResolver::new(
        "secret-test",
        &opts,
        &Arc::new(OpsStatsForInstance::new()),
        &runtime,
        Arc::new(NetworkClient::with_sdk_headers("secret-test", &opts)),
    ));
    client.observe_manifest_poll(Some(&test_manifest(10)), None);
    client
}

fn test_manifest(size: u64) -> crate::id_lists_adapter::IdListManifest {
    serde_json::from_value(serde_json::json!({
        "qa": {"name":"qa", "url":"http://127.0.0.1/qa", "fileID":"qa", "lookupMode":"remote", "creationTime":1, "size":size},
        "remote": {"name":"remote", "url":"http://127.0.0.1/remote", "fileID":"remote", "lookupMode":"remote", "creationTime":1, "size":10}
    })).unwrap()
}

fn list_identity(client: &RemoteIdListResolver, name: &str) -> Option<Arc<RemoteListIdentity>> {
    match client.revisions.get(name)? {
        ObservedList::Remote(identity) => Some(identity),
        _ => None,
    }
}

fn lookup_user(
    session: &mut RemoteIdListSession<'_>,
    user: &StatsigUserInternal<'_, '_>,
    name: &str,
    id: &str,
) -> Option<bool> {
    let observed = list_identity(session.client, name);
    session.lookup(user, name, "userID", id, observed.as_ref())
}

fn user_entry(
    cache: &RemoteIdListCache,
    client: &RemoteIdListResolver,
    name: &str,
    id: &str,
) -> CachedLookup {
    cache.entry_for(list_identity(client, name).as_ref(), name, "userID", id)
}

fn pending_entry(
    client: &RemoteIdListResolver,
    cache: &RemoteIdListCache,
    list: &str,
    id: &str,
) -> Arc<MembershipCacheEntry> {
    let CachedLookup::Pending { entry, start: true } = user_entry(cache, client, list, id) else {
        panic!("expected a new pending entry");
    };
    entry
}

fn finish_matching(entry: &MembershipCacheEntry, member: bool) {
    let revision = entry.observed_list.as_ref().unwrap().revision.unwrap();
    entry.finish(Some(MembershipAnswer {
        is_member: member,
        revision: Some(revision),
    }));
}

#[test]
fn only_builtin_http_adapter_supports_remote_lists() {
    let has_resolver = |options| {
        Statsig::new("secret-test", Some(Arc::new(options))).has_remote_id_list_resolver()
    };
    let enabled = options_with_remote_id_lists();
    for flags in [None, Some(["REMOTE_ID_LISTS".into()].into())] {
        assert!(!has_resolver(StatsigOptions {
            experimental_flags: flags,
            ..enabled.clone()
        }));
    }
    assert!(has_resolver(enabled.clone()));

    let mut custom_specs = enabled.clone();
    custom_specs.specs_adapter = Some(Arc::new(crate::StatsigHttpSpecsAdapter::new(
        "secret-test",
        None,
        None,
    )));
    assert!(has_resolver(custom_specs));

    let mut offline = enabled.clone();
    offline.disable_network = Some(true);
    assert!(!has_resolver(offline));

    let mut custom = enabled;
    custom.id_lists_adapter = Some(Arc::new(crate::StatsigHttpIdListsAdapter::new(
        "secret-test",
        &custom,
    )));
    assert!(!has_resolver(custom));
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
#[tokio::test]
async fn get_layer_shares_its_membership_wait_across_shared_control_experiments() {
    use crate::{SpecsAdapter, StatsigBootstrapSpecsAdapter};
    use serde_json::json;

    let proxy = MockServer::start().await;
    let calls = Mock::given(method("POST"))
        .and(path("/v1/id_list_membership"))
        .respond_with(ResponseTemplate::new(200).set_delay(Duration::from_secs(1)))
        .expect(3)
        .mount_as_scoped(&proxy)
        .await;
    let mut specs = json!({
        "time": 1, "has_updates": true, "feature_gates": {}, "experiment_to_layer": {},
        "dynamic_configs": {}, "condition_map": {},
        "layer_configs": {"shared": {
            "type": "layer", "entity": "layer", "idType": "userID", "enabled": true,
            "salt": "shared", "defaultValue": {}, "useNewLayerEval": true,
            "rules": [{"name": "shared", "id": "shared", "conditions": [], "returnValue": {},
                "passPercentage": 100, "idType": "userID", "sharedControlExperiments": []}]
        }}
    });
    let lists = ["qa", "remote", "extra"];
    mock_membership_lists(&proxy, &lists).await;
    for name in lists {
        specs["condition_map"][name] = json!({
            "type": "unit_id", "operator": "not_in_segment_list", "targetValue": name, "idType": "userID"
        });
        specs["dynamic_configs"][name] = json!({
            "type": "dynamic_config", "entity": "experiment", "idType": "userID",
            "enabled": true, "isActive": true, "salt": name, "defaultValue": {},
            "rules": [{"name": "control", "id": "control", "conditions": [name], "returnValue": {},
                "passPercentage": 100, "idType": "userID", "isExperimentGroup": true}]
        });
        specs["layer_configs"]["shared"]["rules"][0]["sharedControlExperiments"]
            .as_array_mut()
            .unwrap()
            .push(json!({"name": name, "controlGroupID": "control"}));
    }
    let sdk = Statsig::new(
        "secret-test",
        Some(Arc::new(StatsigOptions {
            id_lists_url: Some(format!("{}/v1/get_id_lists", proxy.uri())),
            disable_all_logging: Some(true),
            ..options_with_remote_id_lists()
        })),
    );
    let specs = Arc::new(StatsigBootstrapSpecsAdapter::new(specs.to_string()));
    specs.initialize(sdk.spec_store.clone());
    specs.start(&sdk.statsig_runtime).await.unwrap();
    poll_lists(&sdk).await.unwrap();

    let user = StatsigUser::with_user_id("test-id");
    let start = Instant::now();
    let layer = sdk.get_layer(&user, "shared");
    let elapsed = start.elapsed();
    assert!(layer.__shared_control_exposures.is_empty());
    assert!(
        (SERVE_WAIT..2 * SERVE_WAIT).contains(&elapsed),
        "get_layer took {elapsed:?}"
    );
    tokio::time::timeout(Duration::from_secs(5), calls.wait_until_satisfied())
        .await
        .unwrap();
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
#[tokio::test(flavor = "current_thread")]
async fn synchronous_membership_lookup_uses_the_sdk_runtime() {
    let proxy = MockServer::start().await;
    mock_membership_lists(&proxy, &["qa"]).await;
    Mock::given(method("POST"))
        .and(path("/v1/id_list_membership"))
        .respond_with(ResponseTemplate::new(200).set_body_json(serde_json::json!({
            "is_member": true
        })))
        .expect(2)
        .mount(&proxy)
        .await;
    let sdk = Statsig::new(
        "secret-test",
        Some(Arc::new(StatsigOptions {
            id_lists_url: Some(format!("{}/v1/get_id_lists", proxy.uri())),
            ..options_with_remote_id_lists()
        })),
    );
    let resolver = sdk.remote_id_list_resolver.as_ref().unwrap();
    let local = serde_json::from_value(serde_json::json!({
        "local": {"name": "local", "lookupMode": "local", "size": 0, "creationTime": 1, "url": proxy.uri()}
    })).unwrap();
    resolver.prepare_runtime(&local).await;
    assert!(resolver.io_id.get().is_none());
    poll_lists(&sdk).await.unwrap();
    assert!(resolver.io_id.get().is_some());
    // Let the caller's connection driver return its socket to the idle pool.
    tokio::time::sleep(Duration::from_millis(20)).await;
    let user = StatsigUser::with_user_id("id");
    let internal = crate::user::StatsigUserInternal::new(&user, Some(&sdk));

    // Give the fixture time to respond even on a busy CI runner. The production
    // wait budget is covered by the shared-control layer test.
    let deadline = Some(Instant::now() + Duration::from_secs(5));
    let mut evaluation = resolver.session(deadline);
    // A legacy SFP can answer without a revision. Share that reply within this
    // evaluation; a fresh evaluation with the same user must request it again.
    for _ in 0..2 {
        assert_eq!(
            lookup_user(&mut evaluation, &internal, "qa", "id"),
            Some(true)
        );
    }
    let mut next = resolver.session(deadline);
    assert_eq!(lookup_user(&mut next, &internal, "qa", "id"), Some(true));

    let io = StatsigRuntime::try_get_owned_runtime_handle(Instant::now()).unwrap();
    let _sdk_runtime = io.enter();
    let mut eval = resolver.session(Some(Instant::now() + Duration::from_secs(5)));
    let _pending = pending_entry(resolver, eval.cache_for(&internal), "qa", "other");
    let start = Instant::now();
    assert_eq!(lookup_user(&mut eval, &internal, "qa", "other"), None);
    assert!(start.elapsed() < Duration::from_secs(1));
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
async fn mock_membership_lists(proxy: &MockServer, names: &[&str]) -> serde_json::Value {
    let mut manifest = serde_json::json!({});
    for name in names {
        manifest[*name] = serde_json::json!({
            "fileID":name, "name":name, "size":10, "creationTime":1, "lookupMode":"remote", "url":format!("{}/{name}", proxy.uri())
        });
    }
    Mock::given(method("POST"))
        .and(path("/v1/get_id_lists"))
        .respond_with(ResponseTemplate::new(200).set_body_json(&manifest))
        .mount(proxy)
        .await;
    manifest
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
async fn poll_lists(sdk: &Statsig) -> Result<(), crate::StatsigErr> {
    sdk.id_lists_adapter
        .adapter()
        .unwrap()
        .start(&sdk.statsig_runtime, sdk.spec_store.clone())
        .await
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
async fn fail_next_manifest(proxy: &MockServer, status: u16) {
    Mock::given(method("POST"))
        .and(path("/v1/get_id_lists"))
        .respond_with(ResponseTemplate::new(status))
        .with_priority(1)
        .up_to_n_times(1)
        .mount(proxy)
        .await;
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
#[tokio::test]
async fn shared_base_worker_reuses_membership_across_manifest_routes() {
    let proxy = MockServer::start().await;
    let directory = tempfile::tempdir().unwrap();
    let options = StatsigOptions {
        shared_id_lists_dir: Some(directory.path().to_str().unwrap().to_owned()),
        fallback_to_statsig_api: Some(true),
        id_lists_url: Some(format!("{}/v1/get_id_lists", proxy.uri())),
        state_read_primary_attempts: Some(1),
        ..options_with_remote_id_lists()
    };
    let sdk = crate::id_lists_adapter::TEST_CDN_MANIFEST_URL
        .sync_scope(format!("{}/cdn", proxy.uri()), || {
            Statsig::new("secret-shared", Some(Arc::new(options)))
        });
    let resolver = sdk.remote_id_list_resolver.as_ref().unwrap();
    let manifest = mock_membership_lists(&proxy, &["qa"]).await;
    poll_lists(&sdk).await.unwrap();
    let cache = RemoteIdListCache::new(resolver);
    finish_matching(&pending_entry(resolver, &cache, "qa", "id"), true);

    // The CDN first advertises the same list, then removes it. A failed poll
    // between those observations keeps the last successful revision.
    let removed = serde_json::json!({});
    for (status, cdn_manifest) in [(503, &manifest), (401, &manifest), (503, &removed)] {
        if status == 503 {
            Mock::given(method("GET"))
                .and(path("/cdn"))
                .respond_with(ResponseTemplate::new(200).set_body_json(cdn_manifest))
                .up_to_n_times(1)
                .expect(1)
                .mount(&proxy)
                .await;
        }
        fail_next_manifest(&proxy, status).await;
        assert_eq!(poll_lists(&sdk).await.is_ok(), status == 503);
        let lookup = user_entry(&cache, resolver, "qa", "id");
        assert_eq!(
            matches!(lookup, CachedLookup::Ready(true)),
            cdn_manifest.get("qa").is_some()
        );
    }
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
#[tokio::test]
async fn remote_workers_skip_the_shared_file_and_respect_revision_expiry() {
    async fn advance(seconds: u64) {
        tokio::time::pause();
        tokio::time::advance(Duration::from_secs(seconds)).await;
        tokio::time::resume();
    }
    let directory = tempfile::tempdir().unwrap();
    let proxy = MockServer::start().await;
    mock_membership_lists(&proxy, &["qa"]).await;
    Mock::given(method("GET"))
        .and(path("/qa"))
        .respond_with(ResponseTemplate::new(200).set_body_string("+AAAAAAAA\n"))
        .expect(1)
        .mount(&proxy)
        .await;

    let worker = |shared: bool, options| {
        let options = StatsigOptions {
            shared_id_lists_dir: shared.then(|| directory.path().to_str().unwrap().to_owned()),
            id_lists_url: Some(format!("{}/v1/get_id_lists", proxy.uri())),
            ..options
        };
        Statsig::new("secret-test", Some(Arc::new(options)))
    };
    let local = worker(true, StatsigOptions::default());
    poll_lists(&local).await.unwrap();
    assert!(local.spec_store.load_data().id_lists["qa"].ids.is_mapped());

    for (shared, lazy, interval_ms, window, expires) in [
        (true, false, 1_000, 180, true),
        (true, false, 90_000, 270, true),
        (false, false, 1_000, 180, false),
        (true, true, 1_000, 180, false),
    ] {
        let options = StatsigOptions {
            lazy_load_id_lists: Some(lazy),
            id_lists_sync_interval_ms: Some(interval_ms),
            ..options_with_remote_id_lists()
        };
        let sdk = worker(shared, options);
        let resolver = sdk.remote_id_list_resolver.as_ref().unwrap();
        let cache = RemoteIdListCache::new(resolver);
        let cached = || user_entry(&cache, resolver, "qa", "id");
        let next_request = || pending_entry(resolver, &cache, "qa", "id");
        poll_lists(&sdk).await.unwrap();
        if let (true, super::super::LocalIdLists::Worker(adapter)) = (lazy, &sdk.id_lists_adapter) {
            assert!(adapter.process_id_list("qa").await.is_err());
        }
        assert!(sdk.spec_store.load_data().id_lists.is_empty());
        finish_matching(&next_request(), true);

        advance(window - 10).await;
        poll_lists(&sdk).await.unwrap(); // The same manifest renews the window.
        advance(window - 10).await;
        fail_next_manifest(&proxy, 401).await;
        assert!(poll_lists(&sdk).await.is_err());
        assert!(matches!(cached(), CachedLookup::Ready(true)));

        advance(20).await;
        fail_next_manifest(&proxy, 401).await;
        assert!(poll_lists(&sdk).await.is_err());
        if expires {
            next_request();
            poll_lists(&sdk).await.unwrap();
            finish_matching(&next_request(), false);
            assert!(matches!(cached(), CachedLookup::Ready(false)));
        } else {
            assert!(matches!(cached(), CachedLookup::Ready(true)));
        }
    }
}

#[test]
fn a_late_reply_only_warms_the_next_evaluation() {
    let client = test_resolver();
    let mut evaluation = client.session(Some(Instant::now()));
    let user = StatsigUser::with_user_id("id");
    let internal = StatsigUserInternal::new(&user, None);
    let pending = pending_entry(&client, evaluation.cache_for(&internal), "qa", "id");
    assert_eq!(lookup_user(&mut evaluation, &internal, "qa", "id"), None);

    finish_matching(&pending, true);
    assert_eq!(lookup_user(&mut evaluation, &internal, "qa", "id"), None);
    let mut next = client.session(None);
    assert_eq!(lookup_user(&mut next, &internal, "qa", "id"), Some(true));
}

#[test]
fn hydration_preserves_the_deadline_and_timed_out_revision() {
    for changed in [false, true] {
        let client = test_resolver();
        let deadline = Instant::now();
        let mut evaluation = client.session(Some(deadline));
        let user = StatsigUser::with_user_id("id");
        let internal = StatsigUserInternal::new(&user, None);
        let entry = pending_entry(&client, evaluation.cache_for(&internal), "qa", "id");
        assert_eq!(lookup_user(&mut evaluation, &internal, "qa", "id"), None);
        let answers = evaluation.into_answers();
        finish_matching(&entry, true);
        if changed {
            client.observe_manifest_poll(Some(&test_manifest(20)), None);
        }
        let mut resumed = client.session(None);
        resumed.enable_async_wait();
        resumed.restore_answers(answers);
        assert_eq!(resumed.deadline, Some(deadline));
        assert_eq!(resumed.unconfirmed.is_empty(), changed);
        if !changed {
            assert_eq!(lookup_user(&mut resumed, &internal, "qa", "id"), None);
            assert!(!resumed.has_pending());
            assert_eq!(
                lookup_user(&mut client.session(None), &internal, "qa", "id"),
                Some(true)
            );
        }
    }
}

#[test]
fn user_cache_is_scoped_to_its_sdk_and_identity() {
    let cache_for = |resolver: &Arc<RemoteIdListResolver>, user: &StatsigUser| {
        let internal = StatsigUserInternal::new(user, None);
        let eval = resolver.session(None);
        Arc::clone(eval.cache_for(&internal))
    };
    let mut user = StatsigUser::with_user_id("first");
    let first = test_resolver();
    let second = test_resolver();
    let original = cache_for(&first, &user);
    assert!(!Arc::ptr_eq(&original, &cache_for(&second, &user)));
    assert!(Arc::ptr_eq(&original, &cache_for(&first, &user.clone())));

    first.shutdown();
    assert!(first.is_closed());
    assert!(!first.network.shutdown_flag().load(Ordering::Relaxed));
    let shared = cache_for(&second, &user);
    assert!(Arc::ptr_eq(&shared, &cache_for(&second, &user)));
    user.set_user_id("changed");
    assert!(!Arc::ptr_eq(&shared, &cache_for(&second, &user)));
}

#[test]
fn concurrent_misses_start_one_request() {
    let client = test_resolver();
    let cache = RemoteIdListCache::new(&client);
    let barrier = std::sync::Barrier::new(2);
    let lookup = || {
        barrier.wait();
        let CachedLookup::Pending { entry, start } = user_entry(&cache, &client, "qa", "id") else {
            panic!("expected a pending entry");
        };
        (entry, start)
    };
    std::thread::scope(|scope| {
        let other = scope.spawn(lookup);
        let (entry, start) = lookup();
        let (other_entry, other_start) = other.join().unwrap();
        assert!(Arc::ptr_eq(&entry, &other_entry));
        assert_ne!(start, other_start);
    });
}

#[test]
fn manifest_changes_invalidate_only_the_affected_entries() {
    let client = test_resolver();
    let cache = RemoteIdListCache::new(&client);
    let old = pending_entry(&client, &cache, "qa", "id");
    let unaffected = pending_entry(&client, &cache, "remote", "id");
    finish_matching(&unaffected, true);

    client.observe_manifest_poll(Some(&test_manifest(20)), None);
    let current = pending_entry(&client, &cache, "qa", "id");
    finish_matching(&current, false);
    finish_matching(&old, true);
    assert!(matches!(
        user_entry(&cache, &client, "qa", "id"),
        CachedLookup::Ready(false)
    ));
    assert!(matches!(
        user_entry(&cache, &client, "remote", "id"),
        CachedLookup::Ready(true)
    ));

    client.observe_manifest_poll(Some(&Default::default()), None);
    client.observe_manifest_poll(Some(&test_manifest(20)), None);
    pending_entry(&client, &cache, "qa", "id");
}

#[test]
fn hydration_retains_answers_only_while_the_observed_revision_survives() {
    for change in ["unchanged", "other", "changed", "removed", "expired"] {
        let client = test_resolver();
        let user = StatsigUser::with_user_id("id");
        let internal = StatsigUserInternal::new(&user, None);
        let mut session = client.session(None);
        let cache = Arc::clone(session.cache_for(&internal));
        let entry = pending_entry(&client, &cache, "qa", "id");
        entry.finish(Some(MembershipAnswer {
            is_member: true,
            revision: None,
        }));
        // A completed non-cacheable answer is still authoritative for this getter.
        session.unconfirmed.push((entry, Some(true)));
        let retained = session.into_answers();
        let mut manifest = test_manifest(10);
        match change {
            "other" => {
                manifest.remove("remote");
            }
            "changed" => {
                manifest = test_manifest(20);
            }
            "removed" => client.observe_manifest_poll(Some(&Default::default()), None),
            _ => {}
        }
        client.observe_manifest_poll(Some(&manifest), None);
        if change == "expired" {
            client.revisions.expire();
        } else {
            // A separate evaluation may have populated a newer answer meanwhile.
            finish_matching(&pending_entry(&client, &cache, "qa", "id"), false);
        }
        let mut resumed = client.session(None);
        resumed.restore_answers(retained);
        if change == "expired" {
            assert!(resumed.unconfirmed.is_empty());
        } else {
            assert_eq!(
                lookup_user(&mut resumed, &internal, "qa", "id"),
                Some(matches!(change, "unchanged" | "other")),
                "{change}"
            );
        }
    }
}

#[test]
fn cached_answers_require_matching_revisions_and_identities() {
    let client = test_resolver();
    let cache = RemoteIdListCache::new(&client);
    pending_entry(&client, &cache, "qa", "id").finish(None);
    for revision in [
        None,
        Some(list_identity(&client, "remote").unwrap().revision.unwrap()),
    ] {
        let entry = pending_entry(&client, &cache, "qa", "id");
        entry.finish(Some(MembershipAnswer {
            is_member: true,
            revision,
        }));
    }
    let matching = pending_entry(&client, &cache, "qa", "id");
    finish_matching(&matching, true);
    let observed = list_identity(&client, "qa");
    let workspace = || cache.entry_for(observed.as_ref(), "qa", "workspaceID", "workspace");
    let CachedLookup::Pending { entry, start: true } = workspace() else {
        panic!("expected a separate lookup for workspaceID");
    };
    finish_matching(&entry, false);
    assert!(matches!(workspace(), CachedLookup::Ready(false)));
    assert!(matches!(
        user_entry(&cache, &client, "qa", "id"),
        CachedLookup::Ready(true)
    ));
    pending_entry(&client, &cache, "qa", "changed-id");
}

#[test]
fn unversioned_membership_survives_hydration_but_not_the_next_getter() {
    for answer in [Some(true), Some(false), None] {
        for change in [
            "unchanged",
            "other",
            "url_renewal",
            "creation_time",
            "size",
            "versioned",
            "removed",
            "local",
            "recreated",
            "local_then_remote",
            "expired",
        ] {
            let client = test_resolver();
            let mut manifest = test_manifest(10);
            manifest.get_mut("qa").unwrap().metadata.file_id = None;
            client.observe_manifest_poll(Some(&manifest), None);
            let user = StatsigUser::with_user_id("id");
            let internal = StatsigUserInternal::new(&user, None);
            let mut session = client.session(None);
            let cache = Arc::clone(session.cache_for(&internal));
            let entry = pending_entry(&client, &cache, "qa", "id");
            entry.finish(answer.map(|is_member| MembershipAnswer {
                is_member,
                revision: None,
            }));
            session.unconfirmed.push((entry, answer));
            let retained = session.into_answers();
            match change {
                "other" => {
                    manifest.remove("remote");
                }
                "url_renewal" => {
                    manifest.get_mut("qa").unwrap().metadata.url += "?se=2&sig=renewed";
                }
                "creation_time" => manifest.get_mut("qa").unwrap().metadata.creation_time += 1,
                "size" => manifest.get_mut("qa").unwrap().metadata.size += 1,
                "versioned" => {
                    manifest = test_manifest(20);
                }
                "recreated" => client.observe_manifest_poll(Some(&Default::default()), None),
                "local_then_remote" => {
                    let mut local = manifest.clone();
                    local.insert(
                        "qa".into(),
                        serde_json::from_value(serde_json::json!({
                            "name":"qa", "url":"http://127.0.0.1/qa", "creationTime":1,
                            "size":10, "lookupMode":"local"
                        }))
                        .unwrap(),
                    );
                    client.observe_manifest_poll(Some(&local), None);
                }
                "expired" => client.revisions.expire(),
                "removed" => {
                    manifest.remove("qa");
                }
                "local" => {
                    manifest.insert(
                        "qa".into(),
                        serde_json::from_value(serde_json::json!({
                            "name":"qa", "url":"http://127.0.0.1/qa", "creationTime":1, "size":10,
                            "lookupMode":"local"
                        }))
                        .unwrap(),
                    );
                }
                _ => {}
            }
            client.observe_manifest_poll(Some(&manifest), None);
            let mut resumed = client.session(None);
            resumed.restore_answers(retained);
            if matches!(change, "unchanged" | "other" | "url_renewal") {
                assert_eq!(resumed.unconfirmed.len(), 1);
                assert_eq!(lookup_user(&mut resumed, &internal, "qa", "id"), answer);
                // Even a successful answer must not become reusable by the next getter.
                assert!(matches!(
                    user_entry(&cache, &client, "qa", "id"),
                    CachedLookup::Pending { start: true, .. }
                ));
            } else {
                assert!(resumed.unconfirmed.is_empty(), "{change}");
            }
        }
    }
}

impl Statsig {
    pub(crate) fn set_test_id_list_mode(&self, name: &str, mode: &str) {
        let manifest = serde_json::from_value(serde_json::json!({
            (name): {"name": name, "fileID": name, "creationTime": 1, "size": 10,
                     "url": "https://example.com/list", "lookupMode": mode}
        }))
        .unwrap();
        self.remote_id_list_resolver
            .as_ref()
            .unwrap()
            .observe_manifest_poll(Some(&manifest), None);
    }
}

async fn assignment_sdk(options: StatsigOptions) -> Statsig {
    use crate::{SpecsAdapter, StatsigBootstrapSpecsAdapter};
    use serde_json::json;

    let mut specs = json!({
        "time": 1, "has_updates": true, "feature_gates": {}, "experiment_to_layer": {"E": "L"},
        "condition_map": {
            "member": {"type":"unit_id","operator":"in_segment_list","targetValue":"A","idType":"userID"},
            "public": {"type":"public","idType":"userID"}
        },
        "dynamic_configs": {"E": {
            "type":"dynamic_config","entity":"experiment","salt":"E","idType":"userID",
            "enabled":true,"isActive":true,"defaultValue":{},"rules":[
                {"name":"A","id":"A","conditions":["member"],"idType":"userID","passPercentage":0,"returnValue":{}},
                {"name":"B","id":"B","conditions":["public"],"idType":"userID","passPercentage":100,"isExperimentGroup":true,"returnValue":{}}
            ]
        }},
        "layer_configs": {"L": {
            "type":"dynamic_config","entity":"layer","salt":"L","idType":"userID",
            "enabled":true,"defaultValue":{},"rules":[
                {"name":"delegate","id":"delegate","conditions":["public"],"idType":"userID",
                 "passPercentage":100,"configDelegate":"E","returnValue":{}}
            ]
        }}
    });
    specs["condition_map"]["nonmember"] = specs["condition_map"]["member"].clone();
    specs["condition_map"]["nonmember"]["operator"] = json!("not_in_segment_list");
    specs["dynamic_configs"]["exclusion"] = specs["dynamic_configs"]["E"].clone();
    specs["dynamic_configs"]["exclusion"]["rules"][0]["conditions"] = json!(["nonmember"]);
    let sdk = Statsig::new(
        "secret-test",
        Some(Arc::new(StatsigOptions {
            disable_all_logging: Some(true),
            ..options
        })),
    );
    let adapter = Arc::new(StatsigBootstrapSpecsAdapter::new(specs.to_string()));
    adapter.initialize(sdk.spec_store.clone());
    adapter.start(&sdk.statsig_runtime).await.unwrap();
    sdk
}

#[tokio::test]
async fn only_confirmed_remote_lists_require_a_membership_answer() {
    // The fixture starts only its bootstrap adapter; no membership endpoint is
    // configured. Keep the resolver present without starting network requests.
    let sdk = assignment_sdk(options_with_remote_id_lists()).await;
    let user = StatsigUser::with_user_id("user");
    let check = |expected: &str| {
        assert_eq!(sdk.get_experiment(&user, "E").rule_id, expected);
        assert_eq!(sdk.get_layer(&user, "L").rule_id, expected);
    };
    check("B");
    sdk.set_test_id_list_mode("A", "local");
    check("B");
    sdk.set_test_id_list_mode("A", "remote");
    assert_eq!(
        sdk.get_experiment(&user, "E").details.reason,
        "Bootstrap:Unavailable"
    );
    assert_eq!(
        sdk.get_layer(&user, "L").details.reason,
        "Bootstrap:Unavailable"
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn unlisted_exclusion_does_not_make_the_fallback_sticky() {
    for encoded_files in [false, true] {
        check_missing_list_persistence(encoded_files).await;
    }
}

async fn check_missing_list_persistence(encoded_files: bool) {
    use crate::{
        ExperimentEvaluationOptions, PersistentStorage, StickyValues, UserPersistedValues,
    };

    #[derive(Default)]
    struct Storage(Mutex<HashMap<String, UserPersistedValues>>);
    impl PersistentStorage for Storage {
        fn load(&self, key: String) -> Option<UserPersistedValues> {
            Some(self.0.lock().get(&key).cloned().unwrap_or_default())
        }
        fn save(&self, key: &str, name: &str, value: StickyValues) {
            self.0
                .lock()
                .entry(key.into())
                .or_default()
                .insert(name.into(), value);
        }
        fn delete(&self, key: &str, name: &str) {
            if let Some(values) = self.0.lock().get_mut(key) {
                values.remove(name);
            }
        }
    }

    let mut options = options_with_remote_id_lists();
    if encoded_files {
        options
            .experimental_flags
            .as_mut()
            .unwrap()
            .insert("variable_width_id_lists".into());
    }
    let storage = Arc::new(Storage::default());
    let sdk = assignment_sdk(StatsigOptions {
        persistent_storage: Some(storage.clone()),
        id_lists_url: Some("http://127.0.0.1/v1/get_id_lists".into()),
        ..options
    })
    .await;
    let get = |user: &StatsigUser| {
        sdk.get_experiment_with_options(
            user,
            "E",
            ExperimentEvaluationOptions {
                user_persisted_values: storage.get_values_for_user(user, "userID"),
                ..Default::default()
            },
        )
    };
    let member = StatsigUser::with_user_id("member");
    assert_eq!(get(&member).rule_id, "B");
    assert_eq!(sdk.get_experiment(&member, "exclusion").rule_id, "A");
    assert!(storage.0.lock().is_empty());

    // A known Local list permits persisting the ordinary missing-file fallback.
    sdk.set_test_id_list_mode("A", "local");
    let local = StatsigUser::with_user_id("listed-local");
    assert_eq!(get(&local).rule_id, "B");
    assert_eq!(get(&local).details.reason, "Persisted");

    // Seed matching SFP answers without waiting on a network round trip.
    sdk.set_test_id_list_mode("A", "remote");
    let resolver = sdk.remote_id_list_resolver.as_ref().unwrap();
    let other = StatsigUser::with_user_id("other");
    for (user, id, answer) in [(&member, "member", true), (&other, "other", false)] {
        let cache = RemoteIdListCache::for_user(&sdk.internalize_user(user), resolver);
        finish_matching(&pending_entry(resolver, &cache, "A", id), answer);
    }
    assert_eq!(get(&member).rule_id, "A");
    assert_eq!(get(&other).rule_id, "B");
    assert_eq!(get(&other).details.reason, "Persisted");
    sdk.shutdown().await.unwrap();
}

#[test]
fn restoring_initial_answers_preserves_the_callers_deadline() {
    let client = test_resolver();
    let deadline = Instant::now();
    let mut session = client.session(Some(deadline));
    session.restore_answers(RemoteIdListAnswers::default());
    assert_eq!(session.deadline, Some(deadline));
}

#[test]
fn unversioned_updates_do_not_join_an_old_membership_request() {
    for change in ["recreated", "creation_time", "size"] {
        let client = test_resolver();
        let mut manifest = test_manifest(10);
        manifest.get_mut("qa").unwrap().metadata.file_id = None;
        client.observe_manifest_poll(Some(&manifest), None);
        let cache = RemoteIdListCache::new(&client);
        let old = pending_entry(&client, &cache, "qa", "id");
        // Unrelated changes must not break singleflight for a surviving list.
        manifest.remove("remote");
        client.observe_manifest_poll(Some(&manifest), None);
        assert!(matches!(
            user_entry(&cache, &client, "qa", "id"),
            CachedLookup::Pending { start: false, .. }
        ));
        match change {
            "creation_time" => manifest.get_mut("qa").unwrap().metadata.creation_time += 1,
            "size" => manifest.get_mut("qa").unwrap().metadata.size += 1,
            _ => client.observe_manifest_poll(Some(&Default::default()), None),
        }
        client.observe_manifest_poll(Some(&manifest), None);
        let new = pending_entry(&client, &cache, "qa", "id");
        assert!(!Arc::ptr_eq(&old, &new), "{change}");
        old.finish(Some(MembershipAnswer {
            is_member: true,
            revision: None,
        }));
        assert!(
            new.answer.get().is_none(),
            "{change}: old completion must stay detached"
        );
    }
}

#[cfg(all(feature = "reqwest", not(feature = "custom_network_provider")))]
mod selected_file {
    use super::*;
    use crate::StatsigBootstrapSpecsAdapter;
    use serde_json::{Value, json};
    use wiremock::matchers::{body_json, header, query_param};

    // Golden files emitted by the TypeScript snapshot and append writers.
    const FIXTURE: &str = include_str!("../../../tests/data/id_list_files.json");
    const KEY: &str = "secret-test-file-selection";

    fn membership_specs() -> String {
        let mut specs: Value =
            serde_json::from_str(include_str!("../../../tests/data/lazy_id_lists_dcs.json"))
                .unwrap();
        for (name, field, setting) in [
            ("exclusion", "operator", "not_in_segment_list"),
            ("workspace", "idType", "workspaceID"),
        ] {
            let conditions = &mut specs["condition_map"];
            conditions[name] = conditions["member"].clone();
            conditions[name][field] = json!(setting);
            let configs = &mut specs["dynamic_configs"];
            configs[name] = configs["membership"].clone();
            configs[name]["rules"][0]["conditions"] = json!([name]);
        }
        specs.to_string()
    }

    async fn serve_manifest(server: &MockServer, row: &Value) {
        Mock::given(path("/v1/get_id_lists"))
            .respond_with(ResponseTemplate::new(200).set_body_json(json!({"members":row})))
            .up_to_n_times(1)
            .mount(server)
            .await;
    }

    fn check(sdk: &Statsig, id: &str, member: bool) {
        let user = StatsigUser::with_user_id(id);
        for (config, included) in [("membership", true), ("exclusion", false)] {
            assert_eq!(
                sdk.get_dynamic_config(&user, config).value["member"],
                member == included,
                "{config}: {id}"
            );
        }
    }

    #[tokio::test]
    async fn local_file_selection_and_remote_lookups_are_independent() {
        let fixture: Value = serde_json::from_str(FIXTURE).unwrap();
        let member = fixture["member"].as_str().unwrap();
        let collision = fixture["collision"].as_str().unwrap();
        let exact = fixture["vectors"]
            .as_array()
            .unwrap()
            .iter()
            .find(|v| v["encoding"] == "user-id-144")
            .unwrap();
        let base = exact["base"].as_str().unwrap();
        let delta = exact["delta"].as_str().unwrap();
        let committed = (base.len() + delta.len()) as u64;
        let file = "idlist-v2.user-id-144.generation";
        let route = format!("/v1/download_id_list_file/company%2F{file}");
        let server = MockServer::start().await;
        let mut row = json!({
            "name":"members", "size":10, "creationTime":1, "fileID":"generation",
            "url":format!("{}/legacy", server.uri()),
            "encodedFile":{"size":base.len(), "fileID":file,
                "encoding":"user-id-144", "companyID":"company"}
        });
        Mock::given(path("/legacy"))
            .respond_with(
                ResponseTemplate::new(200)
                    .set_body_string(fixture["legacy"]["base"].as_str().unwrap()),
            )
            .expect(2)
            .mount(&server)
            .await;
        let header_end = base.find('\n').unwrap() + 1;
        for (start, records) in [
            (0, &base[..header_end]),
            (header_end, &base[header_end..]),
            (base.len(), delta),
        ] {
            let end = start + records.len();
            let partial = ResponseTemplate::new(206)
                .insert_header(
                    "Content-Range",
                    format!("bytes {start}-{}/{}", end - 1, end.max(base.len())),
                )
                .set_body_string(records);
            Mock::given(path(&route))
                .and(header("range", format!("bytes={start}-")))
                .and(query_param("private", "true"))
                .and(header("statsig-api-key", KEY))
                .respond_with(partial)
                .expect(1)
                .mount(&server)
                .await;
        }

        let mut seen = 0;
        let mut expect_downloads = async |expected: &[&str]| {
            let requests = server.received_requests().await.unwrap();
            let paths: Vec<_> = requests[seen..]
                .iter()
                .filter(|r| r.method == "GET")
                .map(|r| r.url.path())
                .collect();
            assert_eq!(paths, expected);
            seen = requests.len();
        };

        let bootstrap = membership_specs();
        let worker = |flag: &str| {
            let options = StatsigOptions {
                id_lists_url: Some(format!("{}/v1/get_id_lists", server.uri())),
                specs_adapter: Some(Arc::new(StatsigBootstrapSpecsAdapter::new(
                    bootstrap.clone(),
                ))),
                experimental_flags: Some([flag.into()].into()),
                disable_all_logging: Some(true),
                disable_country_lookup: Some(true),
                disable_remote_telemetry: Some(true),
                ..Default::default()
            };
            Statsig::new(KEY, Some(Arc::new(options)))
        };
        serve_manifest(&server, &row).await;
        let legacy = worker("remote_id_lists");
        legacy.initialize().await.unwrap();
        check(&legacy, collision, true);
        expect_downloads(&["/legacy"]).await;

        serve_manifest(&server, &row).await;
        let sdk = worker("variable_width_id_lists");
        assert!(!sdk.has_remote_id_list_resolver());
        sdk.initialize().await.unwrap();
        // The first range ends on the header newline. Commit it and resume
        // at the first record on the next poll.
        check(&sdk, member, false);
        expect_downloads(&[route.as_str()]).await;
        serve_manifest(&server, &row).await;
        poll_lists(&sdk).await.unwrap();
        check(&sdk, member, true);
        check(&sdk, collision, false);
        check(&sdk, &format!("{member}__workspace"), false);
        check(&sdk, &member.to_ascii_lowercase(), false);

        let mut user = StatsigUser::with_user_id(collision);
        user.set_custom_ids(HashMap::from([("workspaceID", member)]));
        assert_eq!(
            sdk.get_dynamic_config(&user, "workspace").value["member"],
            true
        );

        row["encodedFile"]["size"] = json!(committed);
        // A server may ignore Range. Change only the header so the valid
        // append is still exactly at the installed cursor.
        let wrong_version = base.replacen("-v2 ", "-v1 ", 1) + delta;
        Mock::given(path(&route))
            .and(header("range", format!("bytes={}-", base.len())))
            .respond_with(ResponseTemplate::new(200).set_body_string(wrong_version))
            .with_priority(1)
            .up_to_n_times(1)
            .expect(1)
            .mount(&server)
            .await;
        serve_manifest(&server, &row).await;
        assert!(poll_lists(&sdk).await.is_err());
        check(&sdk, member, true);
        check(&sdk, collision, false);

        serve_manifest(&server, &row).await;
        poll_lists(&sdk).await.unwrap();
        check(&sdk, member, false);
        check(&sdk, collision, true);

        expect_downloads(&[route.as_str(); 3]).await;

        fail_next_manifest(&server, 403).await;
        assert!(poll_lists(&sdk).await.is_err());
        check(&sdk, collision, true); // A failed refresh preserves the installed file.

        row["encodedFile"] = Value::Null;
        serve_manifest(&server, &row).await;
        assert!(poll_lists(&sdk).await.is_err());
        check(&sdk, member, false);
        check(&sdk, collision, true);
        expect_downloads(&[]).await;

        row["lookupMode"] = json!("remote");
        serve_manifest(&server, &row).await;
        poll_lists(&sdk).await.unwrap();

        // Without RPC, main downloads the original file for this Remote row.
        check(&sdk, member, true);
        check(&sdk, collision, true);
        expect_downloads(&["/legacy"]).await;
        serve_manifest(&server, &row).await;
        poll_lists(&legacy).await.unwrap();
        Mock::given(path("/v1/id_list_membership"))
            .and(header("statsig-api-key", KEY))
            .and(body_json(json!({
                "list_id": "members", "id_type": "userID", "id": collision
            })))
            .respond_with(ResponseTemplate::new(200).set_body_json(json!({"is_member": true})))
            .expect(2)
            .mount(&server)
            .await;
        check(&legacy, collision, true);
        legacy.shutdown().await.unwrap();

        // Only the lookup mode changes. The installed legacy cursor still
        // matches, but Local has no usable file at this revision.
        row["lookupMode"] = json!("local");
        serve_manifest(&server, &row).await;
        let error = poll_lists(&sdk).await.unwrap_err();
        assert!(error.to_string().contains("no selected ID-list file"));
        check(&sdk, member, true);
        check(&sdk, collision, true);
        expect_downloads(&[]).await;

        let replacement = "idlist-v2.user-id-144.ready";
        let ready_route = format!("/v1/download_id_list_file/company%2F{replacement}");
        row["fileID"] = json!("ready");
        row["encodedFile"] = json!({
            "companyID": "company", "fileID": replacement,
            "encoding": "user-id-144", "size": base.len(),
        });
        // Serve the same full body twice. Until the manifest commits the
        // delta, neither membership nor the append cursor may include it.
        for start in [0, base.len()] {
            Mock::given(path(&ready_route))
                .and(header("range", format!("bytes={start}-")))
                .respond_with(ResponseTemplate::new(200).set_body_string(format!("{base}{delta}")))
                .expect(1)
                .mount(&server)
                .await;
        }
        serve_manifest(&server, &row).await;
        poll_lists(&sdk).await.unwrap();
        check(&sdk, member, true);
        check(&sdk, collision, false);
        expect_downloads(&[ready_route.as_str()]).await;
        row["encodedFile"]["size"] = json!(committed);
        serve_manifest(&server, &row).await;
        poll_lists(&sdk).await.unwrap();
        check(&sdk, member, false);
        check(&sdk, collision, true);
        expect_downloads(&[ready_route.as_str()]).await;
        sdk.shutdown().await.unwrap();
        expect_downloads(&[]).await;
    }
}
