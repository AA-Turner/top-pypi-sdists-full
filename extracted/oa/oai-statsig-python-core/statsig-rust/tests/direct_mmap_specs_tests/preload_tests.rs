use super::*;

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn preload_registers_by_key_only_after_all_required_keys_load() {
    if !enabled_child() {
        return;
    }
    const OTHER: &str = "secret-other-project";
    const MISSING: &str = "secret-missing";
    assert!(MmapSpecs::preload_keys(&[], &[]).is_err());
    let empty = MmapSpecs::preload_keys(&[], &[MISSING]).unwrap();
    assert_eq!(empty.loaded, 0);
    assert_eq!(empty.skipped_optional[0].index, 0);

    let first = MockServer::start().await;
    let first_options = Arc::new(opts(&first));
    stub_seed(&first, seed()).await;
    publish(KEY, &first_options).await;
    assert!(MmapSpecs::preload_keys(&[KEY, KEY], &[]).is_err());
    assert!(MmapSpecs::preload_keys(&[KEY, MISSING], &[]).is_err());
    assert!(!Statsig::new(KEY, Some(first_options.clone())).is_config_spec_ready());

    // A rejected batch must leave the key eligible for a newer publication on retry.
    first.reset().await;
    let mut updated = seed();
    updated["time"] = json!(101);
    updated["checksum"] = json!("next");
    stub_seed(&first, updated).await;
    publish(KEY, &first_options).await;

    let second = MockServer::start().await;
    let second_options = Arc::new(opts(&second));
    stub_seed(&second, seed()).await;
    publish(OTHER, &second_options).await;
    let report = MmapSpecs::preload_keys(&[KEY], &[MISSING, OTHER, KEY]).unwrap();
    assert_eq!(report.loaded, 2);
    assert_eq!(
        report
            .skipped_optional
            .iter()
            .map(|s| s.index)
            .collect::<Vec<_>>(),
        [0, 2]
    );
    assert!(MmapSpecs::preload_keys(&[KEY], &[]).is_err());

    let worker = Statsig::new(KEY, Some(second_options.clone()));
    let sibling = Statsig::new(KEY, Some(first_options.clone()));
    assert_eq!(worker.specs_snapshot().time, 101);
    assert!(Arc::ptr_eq(
        &worker.specs_snapshot(),
        &sibling.specs_snapshot()
    ));
    assert_eq!(
        Statsig::new(OTHER, Some(second_options.clone()))
            .specs_snapshot()
            .time,
        100
    );
    // An explicit handle or age limit takes precedence over the registered snapshot.
    let other_handle = MmapSpecs::load(OTHER).unwrap();
    assert!(
        !Statsig::new_with_preloaded_mmap_specs(KEY, Some(first_options.clone()), &other_handle)
            .is_config_spec_ready()
    );
    assert!(
        !Statsig::new_with_mmap_specs(KEY, Some(first_options), Duration::ZERO)
            .is_config_spec_ready()
    );

    second.reset().await;
    let mut refresh = seed();
    refresh["time"] = json!(102);
    refresh["checksum"] = json!("latest");
    Mock::given(path("/specs"))
        .and(query_param("sinceTime", "101"))
        .and(query_param("checksum", "next"))
        .respond_with(ResponseTemplate::new(200).set_body_json(refresh))
        .expect(1)
        .mount(&second)
        .await;
    worker.initialize().await.unwrap();
    assert_eq!(worker.specs_snapshot().time, 102);
    assert_eq!(sibling.specs_snapshot().time, 101);
    worker.shutdown().await.unwrap();
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn ordinary_worker_rechecks_registered_publication_age() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = Arc::new(opts(&server));
    stub_seed(&server, seed()).await;
    publish(KEY, &options).await;
    let ttl = Duration::from_secs(1);
    assert_eq!(
        MmapSpecs::preload(&[KEY], &[], Some(ttl)).unwrap().loaded,
        1
    );
    assert!(Statsig::new(KEY, Some(options.clone())).is_config_spec_ready());
    tokio::time::sleep(ttl + Duration::from_millis(1)).await;
    assert!(!Statsig::new(KEY, Some(options.clone())).is_config_spec_ready());
    // A looser worker limit cannot extend the parent's limit.
    assert!(
        !Statsig::new_with_mmap_specs(KEY, Some(options), Duration::from_secs(60))
            .is_config_spec_ready()
    );
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn failed_required_preload_preserves_mapping_capacity_for_retry() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let options = opts(&server);
    stub_seed(&server, seed()).await;
    let keys: Vec<_> = (0..65).map(|i| format!("secret-capacity-{i}")).collect();
    for key in &keys {
        publish(key, &options).await;
    }
    let keys: Vec<_> = keys.iter().map(String::as_str).collect();
    // Only 64 archives fit. A failed batch must leave those slots available
    // for a different set of projects, including the final key.
    assert!(MmapSpecs::preload_keys(&keys, &[]).is_err());
    assert_eq!(MmapSpecs::preload_keys(&keys[1..], &[]).unwrap().loaded, 64);
    assert!(Statsig::new(keys[64], Some(Arc::new(options))).is_config_spec_ready());
}

#[tokio::test]
#[cfg_attr(
    feature = "custom_network_provider",
    ignore = "requires the default HTTP client"
)]
async fn legacy_v3_without_session_modes_only_bootstraps_ordinary_workers() {
    if !enabled_child() {
        return;
    }
    let server = MockServer::start().await;
    let mut specs = seed();
    specs["feature_gates"]["warm_gate"]["sessionUpdateMode"] = json!("live");
    stub_seed(&server, specs).await;
    let options = Arc::new(opts(&server));
    publish(KEY, &options).await;
    let mut manifests = std::fs::read_dir(std::env::temp_dir().join("statsig-interned-store"))
        .unwrap()
        .map(|entry| entry.unwrap())
        .filter(|entry| {
            entry
                .file_name()
                .to_string_lossy()
                .ends_with("_manifest.json")
        });
    let manifest_path = manifests.next().expect("one published manifest").path();
    assert!(
        manifests.next().is_none(),
        "expected only one published manifest"
    );
    let mut manifest: Value =
        serde_json::from_slice(&std::fs::read(&manifest_path).unwrap()).unwrap();
    assert!(
        manifest["v3"]
            .as_object_mut()
            .unwrap()
            .remove("session_update_modes_for")
            .is_some()
    );
    std::fs::write(manifest_path, serde_json::to_vec(&manifest).unwrap()).unwrap();

    let preserving = Arc::new(StatsigOptions {
        preserve_dcs_session_update_mode: Some(true),
        disable_all_logging: Some(true),
        ..(*options).clone()
    });
    assert!(!Statsig::new_from_mmap(KEY, Some(preserving.clone())).is_config_spec_ready());
    MmapSpecs::preload_keys(&[KEY], &[]).unwrap();
    let ordinary = Statsig::new(KEY, Some(options));
    assert!(ordinary.is_config_spec_ready());
    let worker = Statsig::new(KEY, Some(preserving));
    assert!(!worker.is_config_spec_ready());
    assert_eq!(
        worker.initialize_with_details().await.unwrap().source,
        SpecsSource::Network
    );
    assert_eq!(
        worker
            .specs_snapshot()
            .feature_gates
            .get(&statsig_rust::interned_string::InternedString::from_str_ref("warm_gate"))
            .unwrap()
            .session_update_mode(),
        Some("live")
    );
    worker.shutdown().await.unwrap();
}
