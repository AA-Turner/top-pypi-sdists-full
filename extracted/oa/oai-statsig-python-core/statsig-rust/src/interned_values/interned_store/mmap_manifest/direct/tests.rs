#[cfg(all(unix, target_pointer_width = "64"))]
mod offset_boundary;
mod split;

use super::super::new_mmap_temp_file;
use super::*;
use crate::StatsigOptions;
use crate::interned_values::interned_store::{
    mmap_v2_path_for_sdk_key,
    mmap_writer::{self, WriteFormats},
};
use crate::interned_values::{InternedStore, MmapFormat, MmapSyncCursor, MmapWriteOutcome};
use rusty_fork::rusty_fork_test;
use serde_json::json;
use wiremock::{Mock, MockServer, ResponseTemplate, matchers::method};

#[test]
fn only_explicit_age_limits_consult_the_publication_time() {
    let mut publication = MmapPublication {
        project: MmapProjectId::for_sdk_key("age-test"),
        published_at_ms: 1,
        preserves_session_update_mode: true,
        max_age: None,
    };
    let hour = Some(Duration::from_secs(3600));
    assert!(!publication.expired(None));
    assert!(publication.expired(hour));

    // A clock correction can put a valid publication in the future.
    publication.published_at_ms = u64::MAX;
    assert!(!publication.expired(None));
    assert!(publication.expired(hour));
}

fn read(key: &str) -> Result<Option<DirectMmapSnapshot>, StatsigErr> {
    super::read(key, None, false)
}

fn complete_response() -> serde_json::Value {
    json!({
        "time": 123, "checksum": "cursor", "has_updates": true, "response_format": "dcs-v2",
        "feature_gates": {}, "dynamic_configs": {}, "condition_map": {},
        "layer_configs": {}, "experiment_to_layer": {}, "default_environment": "staging"
    })
}

async fn serve_json(server: &MockServer, body: &serde_json::Value) {
    Mock::given(method("GET"))
        .respond_with(ResponseTemplate::new(200).set_body_json(body))
        .mount(server)
        .await;
}

async fn write_for_test(
    key: &str,
    url: &str,
    formats: WriteFormats,
) -> Result<MmapWriteOutcome, StatsigErr> {
    let options = StatsigOptions {
        specs_url: Some(url.to_owned()),
        ..Default::default()
    };
    mmap_writer::fetch_and_write_mmap(key, Some(&options), None, formats).await
}

#[tokio::test]
async fn conditional_writer_uses_the_committed_cursor_after_another_publisher_writes() {
    let key = format!("committed-cursor-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let url = server.uri();
    let options = StatsigOptions {
        specs_url: Some(url.clone()),
        ..Default::default()
    };
    let write = |previous| {
        mmap_writer::fetch_and_write_mmap(&key, Some(&options), previous, WriteFormats::V3)
    };
    let first = MmapSyncCursor {
        lcut: 123,
        checksum: None,
    };
    let second = MmapSyncCursor {
        lcut: 123,
        checksum: Some("second".into()),
    };
    let mut first_body = complete_response();
    first_body.as_object_mut().unwrap().remove("checksum");
    serve_json(&server, &first_body).await;
    assert_eq!(
        write(None).await.unwrap(),
        MmapWriteOutcome::Published(first.clone())
    );
    assert_eq!(
        write(Some(&first)).await.unwrap(),
        MmapWriteOutcome::NoUpdate
    );
    let mut second_body = first_body.clone();
    second_body["checksum"] = json!("second");
    server.reset().await;
    serve_json(&server, &second_body).await;
    assert_eq!(
        write(Some(&first)).await.unwrap(),
        MmapWriteOutcome::Published(second)
    );
    let path = mmap_manifest_path_for_sdk_key(&key);
    let second_wire: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();

    // The first publisher still holds its original cursor when the source returns to it.
    server.reset().await;
    serve_json(&server, &first_body).await;
    assert_eq!(
        write(Some(&first)).await.unwrap(),
        MmapWriteOutcome::Published(first.clone())
    );
    assert!(
        server.received_requests().await.unwrap()[0]
            .url
            .query_pairs()
            .any(|(k, v)| k == "checksum" && v == "second")
    );
    let newer_caller = MmapSyncCursor {
        lcut: 124,
        checksum: Some("newer".into()),
    };
    let plan = conditional_fetch(&key, Some(&url), WriteFormats::V3, Some(&newer_caller)).unwrap();
    assert_eq!(plan.cursor, Some(first.clone()));
    assert_eq!(plan.floor, 124);
    let rerouted = conditional_fetch(
        &key,
        Some("https://alias.test"),
        WriteFormats::V3,
        Some(&first),
    )
    .unwrap();
    assert!(rerouted.cursor.is_none());

    // An older manifest, a malformed record, or one copied from another publication
    // needs a full response. The selected archive still protects its generation.
    let wire: serde_json::Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    for bad in [
        None,
        Some(json!(false)),
        Some(second_wire["v3"]["cursor"].clone()),
    ] {
        let mut old = wire.clone();
        let reference = old["v3"].as_object_mut().unwrap();
        reference.remove("cursor");
        if let Some(bad) = bad {
            reference.insert("cursor".into(), bad);
        }
        std::fs::write(&path, serde_json::to_vec(&old).unwrap()).unwrap();
        let plan = conditional_fetch(&key, Some(&url), WriteFormats::V3, Some(&first)).unwrap();
        assert_eq!(plan.cursor, None);
        assert_eq!(plan.floor, first.lcut);
        assert!(!plan.previous_v3.unwrap().alternate);
    }
}

#[tokio::test]
async fn writer_repairs_unproven_session_modes_at_the_same_generation() {
    let server = MockServer::start().await;
    serve_json(&server, &complete_response()).await;
    let url = server.uri();
    let options = StatsigOptions {
        specs_url: Some(url.clone()),
        ..Default::default()
    };
    for formats in [WriteFormats::V3, WriteFormats::Dual] {
        let key = format!("session-mode-repair-{}", uuid::Uuid::new_v4());
        let path = mmap_manifest_path_for_sdk_key(&key);
        let write =
            |cursor| mmap_writer::fetch_and_write_mmap(&key, Some(&options), cursor, formats);
        let MmapWriteOutcome::Published(cursor) = write(None).await.unwrap() else {
            panic!("expected an initial publication");
        };
        let first = read_manifest(&path).unwrap().unwrap().v3;
        assert!(first.preserves_session_update_mode()); // No entities are live.
        for marker in [None, Some(json!(first.metadata_sha256)), Some(json!(true))] {
            let mut wire: serde_json::Value =
                serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
            let reference = wire["v3"].as_object_mut().unwrap();
            if let Some(marker) = marker {
                reference.insert("session_update_modes_for".into(), marker);
            } else {
                reference.remove("session_update_modes_for");
            }
            std::fs::write(&path, serde_json::to_vec(&wire).unwrap()).unwrap();

            let selected = read_manifest(&path).unwrap().unwrap().v3;
            assert!(!selected.preserves_session_update_mode());
            let plan = conditional_fetch(&key, Some(&url), formats, Some(&cursor)).unwrap();
            assert!(plan.cursor.is_none());
            assert_eq!(plan.floor, cursor.lcut);
            assert_eq!(plan.previous_v3, Some(selected.slot()));
            assert_eq!(
                write(Some(&cursor)).await.unwrap(),
                MmapWriteOutcome::Published(cursor.clone())
            );
            let repaired = read_manifest(&path).unwrap().unwrap().v3;
            assert!(repaired.preserves_session_update_mode());
            assert_ne!(repaired.metadata.alternate, selected.metadata.alternate);
            assert_eq!(
                write(Some(&cursor)).await.unwrap(),
                MmapWriteOutcome::NoUpdate
            );
        }
    }
}

// Isolate the seeded collision from other publishers that drain the process-wide interner.
rusty_fork_test! {
    #[test]
    fn v3_republication_checks_verified_json_and_protobuf_values() {
        tokio::runtime::Builder::new_current_thread()
            .enable_all()
            .build()
            .unwrap()
            .block_on(check_v3_republication());
    }
}

async fn check_v3_republication() {
    use crate::interned_values::__tests__::remote_config::{
        lowercase_hex, remote_protobuf_config_response,
    };
    use wiremock::matchers::path;

    let body = br#"{"large":"hydrated"}"#;
    let sha = lowercase_hex(&Sha256::digest(body));
    let blob_path = format!("/v1/dynamic_config_value/{sha}");
    for protobuf in [false, true] {
        let server = MockServer::start().await;
        Mock::given(path(blob_path.as_str()))
            .respond_with(
                ResponseTemplate::new(200).set_body_raw(body.as_slice(), "application/json"),
            )
            .expect(1)
            .mount(&server)
            .await;
        let response = if protobuf {
            ResponseTemplate::new(200)
                .insert_header("content-encoding", "statsig-br")
                .set_body_raw(
                    remote_protobuf_config_response(&server, &blob_path, &sha, body.len()),
                    "application/octet-stream",
                )
        } else {
            let mut wire = complete_response();
            wire["dynamic_configs"] = json!({"large_config": {
                "type": "dynamic_config", "entity": "dynamic_config", "enabled": true,
                "salt": "test", "idType": "userID", "rules": [], "sessionUpdateMode": "live",
                "defaultValue": {"value": blob_path},
                "remoteConfigMetadata": {
                    "sha256": sha, "byteLength": body.len(), "contentType": "application/json",
                    "compression": "none"
                }
            }});
            // Only one of the two verified values is needed by the next snapshot.
            let removed = br#"{"removed":true}"#;
            let removed_sha = lowercase_hex(&Sha256::digest(removed));
            let removed_path = format!("/v1/dynamic_config_value/{removed_sha}");
            Mock::given(path(removed_path.as_str()))
                .respond_with(
                    ResponseTemplate::new(200).set_body_raw(removed.as_slice(), "application/json"),
                )
                .expect(1)
                .mount(&server)
                .await;
            let mut first = wire.clone();
            let mut config = wire["dynamic_configs"]["large_config"].clone();
            config["defaultValue"]["value"] = json!(removed_path);
            config["remoteConfigMetadata"]["sha256"] = json!(removed_sha);
            config["remoteConfigMetadata"]["byteLength"] = json!(removed.len());
            first["dynamic_configs"]["removed"] = config;
            Mock::given(path("/v2/download_config_specs"))
                .respond_with(ResponseTemplate::new(200).set_body_json(first))
                .up_to_n_times(1)
                .mount(&server)
                .await;
            wire["dynamic_configs"]["shared"] = wire["dynamic_configs"]["large_config"].clone();
            ResponseTemplate::new(200).set_body_json(wire)
        };
        Mock::given(path("/v2/download_config_specs"))
            .respond_with(response)
            .mount(&server)
            .await;
        let key = format!("live-hydration-{}", uuid::Uuid::new_v4());
        let url = format!("{}/v2/download_config_specs", server.uri());
        write_for_test(&key, &url, WriteFormats::V3).await.unwrap();
        // A different endpoint serving the same verified value needs no second blob GET.
        let url = format!("{url}?route=backup");
        write_for_test(&key, &url, WriteFormats::Dual)
            .await
            .unwrap();
        let manifest = mmap_manifest_path_for_sdk_key(&key);
        let (_, proofs, _) = super::super::select_publication(
            &manifest,
            &mmap_v2_path_for_sdk_key(&key),
            &key,
            Some(MmapProjectId::for_sdk_key(&key)),
            |_| Ok(()),
        )
        .unwrap();
        let proofs = proofs.unwrap();
        assert_eq!(proofs.values.len(), 1);
        assert_eq!(proofs.values[0].sha256, sha);

        let committed = std::fs::read(&manifest).unwrap();
        let conflict = crate::interned_values::interned_store::intern_owned_returnable(
            proofs.values[0].returnable_hash,
            Default::default(),
        );
        let result = write_for_test(&key, &url, WriteFormats::Dual).await;
        assert!(
            matches!(result, Err(StatsigErr::SerializationError(ref msg)) if msg.contains("collision")),
            "{result:?}"
        );
        assert_eq!(std::fs::read(&manifest).unwrap(), committed);
        drop(conflict);

        let reference = read_manifest(&manifest).unwrap().unwrap().v3;
        assert!(reference.preserves_session_update_mode());
        let file = File::open(archive_path(&manifest, reference.metadata.alternate)).unwrap();
        let mmap = unsafe { Mmap::map(&file) }.unwrap();
        let archived = rkyv::access::<ArchivedMmapDataV3, rkyv::rancor::Error>(&mmap).unwrap();
        assert_eq!(
            archived.dynamic_config_session_mode_for_test("large_config"),
            Some("live")
        );
        split::round_trip_remote(read(&key).unwrap().unwrap(), &sha);
        server.verify().await;
    }
}

#[tokio::test]
async fn publish_requires_a_complete_response_and_commits_v2_and_v3_together() {
    let key = &format!("direct-v3-publication-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let url = server.uri();
    let mut seed = complete_response();
    serve_json(&server, &seed).await;
    write_for_test(key, &url, WriteFormats::Dual).await.unwrap();
    let path = mmap_manifest_path_for_sdk_key(key);
    #[cfg(any(unix, windows))]
    assert!(
        crate::interned_values::interned_store::open_committed_mmap_v2_for_test(
            &path,
            &crate::interned_values::interned_store::mmap_v2_path_for_sdk_key(key),
        )
        .unwrap()
        .is_some()
    );
    let committed = std::fs::read(&path).unwrap();
    let manifest: serde_json::Value = serde_json::from_slice(&committed).unwrap();
    assert!(manifest.get("format_version").is_none());
    let file = File::open(path.with_extension("v3.mmap")).unwrap();

    assert_eq!(
        manifest["v3"]["metadata"]["len"],
        file.metadata().unwrap().len()
    );
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        assert_eq!(file.metadata().unwrap().permissions().mode() & 0o777, 0o644);
    }
    assert!(manifest.get("prepared").is_none());
    let mmap = unsafe { Mmap::map(&file) }.unwrap();
    let archived = rkyv::access::<ArchivedMmapDataV3, rkyv::rancor::Error>(&mmap).unwrap();
    assert_eq!(archived.magic, MmapDataV3::MAGIC);
    assert_eq!(archived.time.to_native(), 123);
    assert_eq!(archived.checksum.as_ref().unwrap().as_str(), "cursor");

    let mut malformed_config = seed.clone();
    malformed_config["dynamic_configs"] = json!({"broken": {"rules": "invalid"}});
    let mut malformed_target = seed.clone();
    let too_deep = (0..129).fold(json!(0), |value, _| serde_json::Value::Array(vec![value]));
    malformed_target["condition_map"] = json!({"broken": {
        "type": "user_field", "field": "id", "operator": "any",
        "idType": "userID", "targetValue": too_deep
    }});
    for malformed in [malformed_config, malformed_target] {
        server.reset().await;
        serve_json(&server, &malformed).await;
        assert!(write_for_test(key, &url, WriteFormats::Dual).await.is_err());
        assert_eq!(std::fs::read(&path).unwrap(), committed);
    }

    seed["response_format"] = json!("v2");
    server.reset().await;
    seed["time"] = json!(124);
    serve_json(&server, &seed).await;
    write_for_test(key, &url, WriteFormats::Dual).await.unwrap();
    #[cfg(any(unix, windows))]
    {
        assert!(read_manifest(&path).unwrap().unwrap().v3.metadata.alternate);
        assert_eq!(read(key).unwrap().unwrap().specs.time, 124);
    }
    write_for_test(key, &url, WriteFormats::V2).await.unwrap();
    let replaced: serde_json::Value =
        serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
    assert!(replaced.get("v2").is_some() && replaced.get("v3").is_none());
}

#[cfg(any(unix, windows))]
#[tokio::test]
async fn incompatible_evaluator_layout_or_hash_falls_back_without_pinning() {
    let key = &format!("direct-v3-hash-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let url = server.uri();
    Mock::given(method("GET"))
        .respond_with(ResponseTemplate::new(200).set_body_json(complete_response()))
        .mount(&server)
        .await;
    write_for_test(key, &url, WriteFormats::Dual).await.unwrap();
    let path = mmap_manifest_path_for_sdk_key(key);
    let committed = std::fs::read(&path).unwrap();
    let mut manifest: serde_json::Value = serde_json::from_slice(&committed).unwrap();
    let mut reference = read_manifest(&path).unwrap().unwrap();
    let sdk_key_hash = reference.v3.metadata.sdk_key_hash;
    let is_pinned = || {
        MAPPINGS
            .iter()
            .filter_map(OnceLock::get)
            .any(|p| p.key == sdk_key_hash)
    };

    assert!(
        manifest["v3"]
            .as_object_mut()
            .unwrap()
            .remove("session_update_modes_for")
            .is_some()
    );
    std::fs::write(&path, serde_json::to_vec(&manifest).unwrap()).unwrap();
    assert!(super::read(key, None, true).unwrap().is_none());
    assert!(!is_pinned());

    let current = reference.v3.metadata.version;
    assert_eq!(current, 7);
    let valid_hash = reference.v3.metadata.hash_fingerprint.unwrap();
    let mut wrong = valid_hash;
    wrong[0] ^= 1;
    for (layout, fingerprint) in [
        (3, Some(valid_hash)),
        (6, Some(valid_hash)),
        (current, None),
        (current, Some(wrong)),
    ] {
        reference.v3.metadata.version = layout;
        reference.v3.metadata.hash_fingerprint = fingerprint;
        reference.v3.metadata_sha256 =
            metadata_hash(&reference.v3.metadata, reference.v2.as_ref()).unwrap();
        manifest["v3"] = serde_json::to_value(&reference.v3).unwrap();
        std::fs::write(&path, serde_json::to_vec(&manifest).unwrap()).unwrap();
        assert!(read_manifest(&path).unwrap().is_some());
        assert!(read(key).unwrap().is_none());
        assert!(!is_pinned());
    }
    std::fs::write(path, committed).unwrap();
    assert_eq!(read(key).unwrap().unwrap().specs.time, 123);
}

#[cfg(any(unix, windows))]
#[test]
fn expired_staged_required_archive_preserves_all_mapping_slots() {
    use super::super::stage_mmap_manifest;

    let batch = MmapPreloadBatch::lock();
    let specs = SpecsResponseFull {
        has_updates: true,
        time: 1,
        ..Default::default()
    };
    let mut staged = Vec::new();
    let mut files = Vec::new();
    for _ in 0..2 {
        let key = format!("staged-expiry-{}", uuid::Uuid::new_v4());
        let path = mmap_manifest_path_for_sdk_key(&key);
        let project = MmapProjectId::for_sdk_key(&key);
        let archive = StagedArchive::new(&specs, &Default::default(), &key, None).unwrap();
        stage_mmap_manifest(&path, None, project, Some(archive), None, None)
            .unwrap()
            .commit(&path)
            .unwrap();
        staged.push(
            prepare(&key, false, Some(Duration::from_secs(3600)), 1, None)
                .unwrap()
                .unwrap(),
        );
        files.push(tempfile::TempPath::try_from_path(archive_path(&path, false)).unwrap());
        files.push(tempfile::TempPath::try_from_path(path).unwrap());
    }
    // The later entry expires after staging, while the first can still be pinned.
    staged[1].publication.published_at_ms = 0;
    let slots_used = || MAPPINGS.iter().filter(|slot| slot.get().is_some()).count();
    let before = slots_used();
    assert!(
        before + staged.len() <= MAPPINGS.len(),
        "test needs two free slots"
    );
    let result = batch.materialize_required(staged);
    assert_eq!(slots_used(), before);
    assert!(result.is_err());
}

#[cfg(any(unix, windows))]
#[tokio::test]
async fn failed_materialization_allows_a_replacement_generation() {
    let key = format!("direct-v3-replacement-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let url = server.uri();
    let mut response = complete_response();
    // A JSON number has an archived string representation. Invalid digits pass
    // the structural checks and fail when the reader restores the SDK controls.
    const NUMBER: &[u8] = b"1234567890123456789";
    response["sdk_configs"] = json!({"number": 1234567890123456789_i64});
    serve_json(&server, &response).await;
    write_for_test(&key, &url, WriteFormats::V3).await.unwrap();
    let path = mmap_manifest_path_for_sdk_key(&key);
    let mut manifest: serde_json::Value =
        serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    let mut reference = read_manifest(&path).unwrap().unwrap();
    let meta = &mut reference.v3.metadata;
    let file = archive_path(&path, meta.alternate);
    let mut bytes = std::fs::read(&file).unwrap();
    let offset = bytes
        .windows(NUMBER.len())
        .position(|n| n == NUMBER)
        .unwrap();
    bytes[offset] = b'x';
    meta.sha256 = Sha256::digest(&bytes).into();
    reference.v3.files[0].sha256 = meta.sha256;
    reference.v3.metadata_sha256 = metadata_hash(meta, reference.v2.as_ref()).unwrap();
    manifest["v3"] = serde_json::to_value(&reference.v3).unwrap();
    std::fs::write(file, bytes).unwrap();
    std::fs::write(&path, serde_json::to_vec(&manifest).unwrap()).unwrap();
    for _ in 0..2 {
        assert!(matches!(read(&key), Err(StatsigErr::SerializationError(_))));
    }

    server.reset().await;
    response["time"] = json!(124);
    serve_json(&server, &response).await;
    write_for_test(&key, &url, WriteFormats::V3).await.unwrap();
    assert_eq!(read(&key).unwrap().unwrap().specs.time, 124);
    let key_hash = MmapProjectId::for_sdk_key(&key).sdk_key_hash;
    assert_eq!(
        MAPPINGS
            .iter()
            .filter_map(OnceLock::get)
            .filter(|p| p.key == key_hash)
            .count(),
        2
    );

    server.reset().await;
    response["time"] = json!(125);
    serve_json(&server, &response).await;
    write_for_test(&key, &url, WriteFormats::V3).await.unwrap();
    assert!(read(&key).unwrap().is_none());
}

rusty_fork_test! {
    #[test]
    fn writer_rejects_a_preloaded_v2_before_downloading() {
        use crate::interned_values::interned_store::{preload_mmap_v2_for_test, write_mmap_v2_for_test};
        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().join("v2.mmap");
        let full = complete_response();
        write_mmap_v2_for_test(&serde_json::to_vec(&full).unwrap(), &path).unwrap();
        preload_mmap_v2_for_test(&path).unwrap();
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
        for formats in [WriteFormats::Dual, WriteFormats::V3] {
            let result = runtime.block_on(mmap_writer::fetch_and_write_mmap("preloaded-writer", None, None, formats));
            assert!(matches!(result, Err(StatsigErr::InvalidOperation(message)) if message.contains("without an interned preload")));
        }
    }
}

#[cfg(any(unix, windows))]
#[tokio::test]
async fn v3_rename_failure_preserves_the_committed_v2() {
    use crate::interned_values::interned_store::{
        mmap_v2_path_for_sdk_key, open_committed_mmap_v2_for_test,
    };

    let key = &format!("direct-v3-rename-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let url = server.uri();
    serve_json(&server, &complete_response()).await;

    write_for_test(key, &url, WriteFormats::V2).await.unwrap();
    let path = mmap_manifest_path_for_sdk_key(key);
    let v2 = mmap_v2_path_for_sdk_key(key);
    let committed = std::fs::read(&path).unwrap();
    assert!(
        open_committed_mmap_v2_for_test(&path, &v2)
            .unwrap()
            .is_some()
    );

    let v3 = path.with_extension("v3.mmap");
    std::fs::create_dir(&v3).unwrap();
    assert!(matches!(
        write_for_test(key, &url, WriteFormats::Dual).await,
        Err(StatsigErr::FileError(_))
    ));

    assert_eq!(std::fs::read(&path).unwrap(), committed);
    assert!(
        open_committed_mmap_v2_for_test(&path, &v2)
            .unwrap()
            .is_some()
    );
    std::fs::remove_dir(v3).unwrap();
}

#[cfg(any(unix, windows))]
#[tokio::test]
async fn v2_rename_failure_keeps_the_previous_v3_until_the_manifest_commits() {
    let key = &format!("direct-v3-retain-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let url = server.uri();
    let mut response = complete_response();
    serve_json(&server, &response).await;
    write_for_test(key, &url, WriteFormats::Dual).await.unwrap();

    server.reset().await;
    response["time"] = json!(124);
    serve_json(&server, &response).await;

    // Force the V2 rename to fail after the new evaluator archive is in place.
    let path = mmap_manifest_path_for_sdk_key(key);
    let committed = std::fs::read(&path).unwrap();
    let v2 = mmap_v2_path_for_sdk_key(key);
    std::fs::remove_file(&v2).unwrap();
    std::fs::create_dir(&v2).unwrap();
    assert!(matches!(
        write_for_test(key, &url, WriteFormats::Dual).await,
        Err(StatsigErr::FileError(_))
    ));
    assert!(archive_path(&path, true).is_file());
    assert_eq!(std::fs::read(&path).unwrap(), committed);
    let previous = read(key).unwrap().unwrap();
    assert_eq!(previous.specs.time, 123);

    std::fs::remove_dir(v2).unwrap();
    write_for_test(key, &url, WriteFormats::Dual).await.unwrap();
    let current = read_manifest(&path).unwrap().unwrap().v3.metadata;
    assert!(current.alternate);
    let bytes = std::fs::read(archive_path(&path, current.alternate)).unwrap();
    assert_eq!(Sha256::digest(bytes)[..], current.sha256);
    #[cfg(unix)]
    assert!(!archive_path(&path, false).exists());
}

const V3_WRITE: &str = "STATSIG_ENABLE_MMAP_V3_WRITE";
const NO_V2_WRITE: &str = "STATSIG_DISABLE_MMAP_V2_WRITE";

#[tokio::test]
#[ignore = "invoked in a child process with isolated writer environment"]
async fn writer_flag_child() {
    let key = std::env::var("TEST_MMAP_KEY").unwrap();
    let url = std::env::var("TEST_MMAP_URL").unwrap();
    let expected = std::env::var("TEST_MMAP_OUTCOME").unwrap();
    let cursor = MmapSyncCursor {
        lcut: 123,
        checksum: Some("cursor".into()),
    };
    let result = if std::env::var_os("TEST_EXPLICIT_V3").is_some() {
        match InternedStore::prepare_mmap_write(&key, Some(&url), Some(MmapFormat::V3)) {
            Ok(write) => write
                .await
                .map(|_| MmapWriteOutcome::Published(cursor.clone())),
            Err(err) => Err(err),
        }
    } else {
        let previous = std::env::var_os("TEST_PRIOR_CURSOR").map(|_| &cursor);
        InternedStore::fetch_and_write_mmap_with_specs_url_if_changed(&key, &url, previous).await
    };
    match expected.as_str() {
        "published" => {
            assert_eq!(result.unwrap(), MmapWriteOutcome::Published(cursor));
            let required_v2 =
                InternedStore::prepare_mmap_write(&key, Some(&url), Some(MmapFormat::V2));
            let snapshot = InternedStore::inspect_mmap_artifact(&key).unwrap();
            assert_eq!(required_v2.is_ok(), snapshot.v2_bytes.is_some());
        }
        "unchanged" => assert_eq!(result.unwrap(), MmapWriteOutcome::NoUpdate),
        "error" => assert!(result.is_err(), "{result:?}"),
        message => assert!(
            matches!(result, Err(StatsigErr::InvalidOperation(ref error)) if error.contains(message)),
            "{result:?}"
        ),
    }
}

#[cfg(any(unix, windows))]
#[tokio::test]
async fn writer_flags_apply_to_existing_publishers_and_reconcile_unchanged_generations() {
    use crate::interned_values::interned_store::{
        mmap_lock_path_for_sdk_key, open_committed_mmap_v2_for_test,
    };
    use wiremock::Request;
    let key = format!("format-transition-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let url = server.uri();
    let manifest = mmap_manifest_path_for_sdk_key(&key);
    let v2 = mmap_v2_path_for_sdk_key(&key);
    let proof = super::super::remote_values_sidecar_path(&manifest);
    let write =
        |v3: Option<&str>, no_v2: Option<&str>, previous: bool, explicit: bool, outcome: &str| {
            let mut cmd = tokio::process::Command::new(std::env::current_exe().unwrap());
            cmd.arg("--exact")
                .arg(
                    concat!(module_path!(), "::writer_flag_child")
                        .split_once("::")
                        .unwrap()
                        .1,
                )
                .args(["--ignored", "--nocapture"])
                .env("TEST_MMAP_KEY", &key)
                .env("TEST_MMAP_URL", &url)
                .env("TEST_MMAP_OUTCOME", outcome)
                .env_remove(V3_WRITE)
                .env_remove(NO_V2_WRITE)
                .env_remove("TEST_PRIOR_CURSOR")
                .env_remove("TEST_EXPLICIT_V3");
            if let Some(value) = v3 {
                cmd.env(V3_WRITE, value);
            }
            if let Some(value) = no_v2 {
                cmd.env(NO_V2_WRITE, value);
            }
            if previous {
                cmd.env("TEST_PRIOR_CURSOR", "1");
            }
            if explicit {
                cmd.env("TEST_EXPLICIT_V3", "1");
            }
            async move {
                let output = cmd.output().await.unwrap();
                assert!(
                    output.status.success(),
                    "{}\n{}",
                    String::from_utf8_lossy(&output.stdout),
                    String::from_utf8_lossy(&output.stderr)
                );
                assert!(String::from_utf8_lossy(&output.stdout).contains("1 passed"));
            }
        };
    // Flag validation precedes creating the per-key lock and contacting DCS.
    write(None, Some("1"), false, false, NO_V2_WRITE).await;
    write(Some("true"), None, false, true, V3_WRITE).await;
    assert!(!mmap_lock_path_for_sdk_key(&key).exists());
    assert!(server.received_requests().await.unwrap().is_empty());

    Mock::given(method("GET"))
        .respond_with(|request: &Request| {
            let conditional = request.url.query_pairs().any(|(k, _)| k == "sinceTime");
            ResponseTemplate::new(200).set_body_json(if conditional {
                json!({"has_updates":false})
            } else {
                complete_response()
            })
        })
        .mount(&server)
        .await;

    write(None, None, false, false, "published").await;
    let read =
        || serde_json::from_slice::<serde_json::Value>(&std::fs::read(&manifest).unwrap()).unwrap();
    assert!(read().get("v3").is_none());
    assert!(!archive_path(&manifest, false).exists());
    write(Some("true"), Some("yes"), true, false, "unchanged").await;
    write(Some("1"), None, true, false, "published").await;
    let dual = std::fs::read(&manifest).unwrap();
    let snapshot = InternedStore::inspect_mmap_artifact(&key).unwrap();
    assert_eq!(snapshot.state.as_str(), "committed_v2");
    assert_eq!(
        snapshot.format_version,
        Some(crate::interned_values::INTERNED_MMAP_FORMAT_VERSION)
    );
    assert_eq!(snapshot.linked_file_count, 3);
    assert_eq!(
        snapshot.total_linked_bytes,
        snapshot.v3_bytes.unwrap() + snapshot.v2_bytes.unwrap() + dual.len() as u64
    );
    // Verify the wire digest against the original, required-V2 tuple.
    let parsed = parse_manifest(&dual).unwrap().unwrap();
    let bytes = serde_json::to_vec(&(&parsed.v3.metadata, parsed.v2.unwrap())).unwrap();
    assert_eq!(parsed.v3.metadata_sha256[..], Sha256::digest(bytes)[..]);
    assert!(
        open_committed_mmap_v2_for_test(&manifest, &v2)
            .unwrap()
            .is_some()
    );
    write(Some("1"), Some("0"), true, false, "unchanged").await;
    write(None, Some("1"), true, false, NO_V2_WRITE).await;
    assert_eq!(std::fs::read(&manifest).unwrap(), dual);

    let old_v2 = std::fs::read(&v2).unwrap();
    std::fs::write(&proof, b"retired proof table").unwrap();
    write(Some("1"), Some("1"), true, false, "published").await;
    let publication = std::fs::read(&manifest).unwrap();
    let mut wire: serde_json::Value = serde_json::from_slice(&publication).unwrap();
    assert!(wire.get("v2").is_none());
    assert!(wire.get("remote_values_file").is_none());
    assert!(!v2.exists() && !proof.exists());
    let snapshot = InternedStore::inspect_mmap_artifact(&key).unwrap();
    assert_eq!(snapshot.state.as_str(), "committed_v3");
    assert_eq!(snapshot.format_version, Some(MmapDataV3::FORMAT_VERSION));
    assert_eq!(snapshot.v2_bytes, None);
    assert_eq!(snapshot.linked_file_count, 2);
    assert_eq!(
        snapshot.total_linked_bytes,
        snapshot.v3_bytes.unwrap() + snapshot.manifest_bytes.unwrap()
    );

    let published = parse_manifest(&publication).unwrap().unwrap();
    let selected = archive_path(&manifest, published.v3.metadata.alternate);
    let bytes = std::fs::read(&selected).unwrap();
    assert_eq!(snapshot.v3_bytes, Some(bytes.len() as u64));
    wire["v3"]["metadata"]["published_at_ms"] = json!(0);
    std::fs::write(&manifest, serde_json::to_vec(&wire).unwrap()).unwrap();
    assert_eq!(
        InternedStore::inspect_mmap_artifact(&key)
            .unwrap()
            .state
            .as_str(),
        "invalid"
    );
    std::fs::write(&manifest, publication).unwrap();
    std::fs::remove_file(&selected).unwrap();
    let missing = InternedStore::inspect_mmap_artifact(&key).unwrap();
    assert_eq!(missing.state.as_str(), "invalid");
    assert_eq!(missing.v3_bytes, None);
    std::fs::write(&selected, &bytes[..1]).unwrap();
    let truncated = InternedStore::inspect_mmap_artifact(&key).unwrap();
    assert_eq!(truncated.state.as_str(), "invalid");
    assert_eq!(truncated.v3_bytes, Some(1));
    std::fs::write(&selected, bytes).unwrap();
    // A stale V2 restored by a filesystem or distributor is never admitted.
    std::fs::write(&v2, old_v2).unwrap();
    assert!(
        open_committed_mmap_v2_for_test(&manifest, &v2)
            .unwrap()
            .is_none()
    );
    write(Some("1"), Some("1"), true, false, "unchanged").await;
    write(Some("1"), None, true, false, "published").await;
    assert!(
        open_committed_mmap_v2_for_test(&manifest, &v2)
            .unwrap()
            .is_some()
    );
    write(Some("1"), Some("1"), false, true, "published").await;
    assert!(!v2.exists());
    let before_rollback = std::fs::read(&manifest).unwrap();
    let previous = parse_manifest(&before_rollback).unwrap().unwrap();
    let rollback_slot = archive_path(&manifest, previous.v3.metadata.alternate);
    let requests = server.received_requests().await.unwrap();
    assert_eq!(requests.len(), 8);
    server.reset().await;
    for response in [
        ResponseTemplate::new(204),
        ResponseTemplate::new(200).set_body_json(json!({"has_updates": false})),
    ] {
        Mock::given(method("GET"))
            .respond_with(response)
            .mount(&server)
            .await;
        write(None, None, true, false, "error").await;
        assert_eq!(std::fs::read(&manifest).unwrap(), before_rollback);
        server.reset().await;
    }
    let mut stale = complete_response();
    stale["time"] = json!(122);
    serve_json(&server, &stale).await;
    write(None, None, true, false, "older config generation").await;
    assert_eq!(std::fs::read(&manifest).unwrap(), before_rollback);
    assert!(rollback_slot.is_file());
    server.reset().await;
    serve_json(&server, &complete_response()).await;
    write(None, None, true, false, "published").await;
    assert!(read().get("v3").is_none());
    assert!(!rollback_slot.exists());
    assert!(
        open_committed_mmap_v2_for_test(&manifest, &v2)
            .unwrap()
            .is_some()
    );
}

#[tokio::test]
async fn colliding_key_cannot_replace_a_committed_v3_in_any_write_mode() {
    let prefix = uuid::Uuid::new_v4();
    let owner = format!("{prefix}Aa");
    let other = format!("{prefix}BB");
    let path = mmap_manifest_path_for_sdk_key(&owner);
    assert_eq!(path, mmap_manifest_path_for_sdk_key(&other));
    let server = MockServer::start().await;
    let url = server.uri();
    serve_json(&server, &complete_response()).await;
    write_for_test(&owner, &url, WriteFormats::Dual)
        .await
        .unwrap();
    let committed = std::fs::read(&path).unwrap();
    let v2 = mmap_v2_path_for_sdk_key(&owner);
    let v3 = archive_path(&path, false);
    let v2_bytes = std::fs::read(&v2).unwrap();
    let v3_bytes = std::fs::read(&v3).unwrap();

    for mode in [WriteFormats::V2, WriteFormats::Dual, WriteFormats::V3] {
        assert!(matches!(write_for_test(&other, &url, mode).await,
            Err(StatsigErr::InvalidOperation(error)) if error.contains("different SDK key")));
    }
    assert_eq!(server.received_requests().await.unwrap().len(), 1);
    assert_eq!(std::fs::read(&path).unwrap(), committed);
    assert_eq!(std::fs::read(v2).unwrap(), v2_bytes);
    assert_eq!(std::fs::read(v3).unwrap(), v3_bytes);

    // V3 readers can still open this publication with a damaged writer cursor.
    let mut wire: serde_json::Value = serde_json::from_slice(&committed).unwrap();
    wire["lcut"] = json!("bad");
    std::fs::write(&path, serde_json::to_vec(&wire).unwrap()).unwrap();
    assert!(
        matches!(write_for_test(&other, &url, WriteFormats::V2).await,
        Err(StatsigErr::InvalidOperation(error)) if error.contains("different SDK key"))
    );
    assert_eq!(server.received_requests().await.unwrap().len(), 1);
}

#[tokio::test]
async fn conditional_writers_cannot_replace_a_newer_committed_generation() {
    use std::sync::{
        Arc,
        atomic::{AtomicU64, Ordering},
    };
    let key = format!("stale-conditional-writer-{}", uuid::Uuid::new_v4());
    let server = MockServer::start().await;
    let generation = Arc::new(AtomicU64::new(101));
    let source = Arc::clone(&generation);
    Mock::given(method("GET"))
        .respond_with(move |_: &wiremock::Request| {
            let mut body = complete_response();
            body["time"] = json!(source.load(Ordering::SeqCst));
            ResponseTemplate::new(200).set_body_json(body)
        })
        .mount(&server)
        .await;
    let options = StatsigOptions {
        specs_url: Some(server.uri()),
        ..Default::default()
    };
    let write = |formats, previous| {
        mmap_writer::fetch_and_write_mmap(&key, Some(&options), previous, formats)
    };
    let old = MmapSyncCursor {
        lcut: 101,
        checksum: Some("cursor".into()),
    };
    let new = MmapSyncCursor {
        lcut: 103,
        ..old.clone()
    };
    assert_eq!(
        write(WriteFormats::Dual, None).await.unwrap(),
        MmapWriteOutcome::Published(old.clone())
    );
    generation.store(103, Ordering::SeqCst);
    assert_eq!(
        write(WriteFormats::Dual, Some(&old)).await.unwrap(),
        MmapWriteOutcome::Published(new.clone())
    );
    let path = mmap_manifest_path_for_sdk_key(&key);
    let v2 = mmap_v2_path_for_sdk_key(&key);
    // The manifest still selects a readable V3 after an interrupted dual write.
    for missing_v2 in [true, false] {
        let committed = std::fs::read(&path).unwrap();
        if missing_v2 {
            std::fs::remove_file(&v2).unwrap();
        } else {
            let replacement = new_mmap_temp_file(&path).unwrap();
            std::fs::copy(&v2, replacement.path()).unwrap();
            replacement.persist(&v2).unwrap();
        }
        generation.store(102, Ordering::SeqCst);
        assert!(
            matches!(write(WriteFormats::Dual, None).await, Err(StatsigErr::InvalidOperation(error)) if error.contains("older config generation"))
        );
        assert_eq!(std::fs::read(&path).unwrap(), committed);
        generation.store(103, Ordering::SeqCst);
        assert_eq!(
            write(WriteFormats::Dual, Some(&new)).await.unwrap(),
            MmapWriteOutcome::Published(new.clone())
        );
    }
    // A surviving V2 likewise protects its generation if the V3 file is lost.
    let selected = read_manifest(&path).unwrap().unwrap().v3.metadata.alternate;
    std::fs::remove_file(archive_path(&path, selected)).unwrap();
    let plan = conditional_fetch(&key, Some(&server.uri()), WriteFormats::Dual, None).unwrap();
    assert_eq!(plan.floor, 103);
    assert_eq!(
        write(WriteFormats::Dual, Some(&new)).await.unwrap(),
        MmapWriteOutcome::Published(new.clone())
    );
    // A damaged optional reference cannot erase the generation of a matching V2.
    for bad_digest in [true, false] {
        let mut manifest: serde_json::Value =
            serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
        if bad_digest {
            manifest["v3"]["metadata_sha256"] = json!(vec![0; 32]);
        } else {
            manifest["v3"] = json!("invalid");
        }
        let damaged = serde_json::to_vec(&manifest).unwrap();
        std::fs::write(&path, &damaged).unwrap();
        generation.store(102, Ordering::SeqCst);
        assert!(
            matches!(write(WriteFormats::Dual, None).await, Err(StatsigErr::InvalidOperation(error)) if error.contains("older config generation"))
        );
        assert_eq!(std::fs::read(&path).unwrap(), damaged);
        generation.store(103, Ordering::SeqCst);
        assert_eq!(
            write(WriteFormats::Dual, Some(&new)).await.unwrap(),
            MmapWriteOutcome::Published(new.clone())
        );
        let requests = server.received_requests().await.unwrap();
        assert!(
            !requests
                .last()
                .unwrap()
                .url
                .query_pairs()
                .any(|(name, _)| name == "sinceTime")
        );
    }
    // The lagging process retains cursor 101 throughout, even as other publishers
    // change the committed format. No conditional path may replace generation 103.
    for (current, next) in [
        (WriteFormats::Dual, WriteFormats::V3),
        (WriteFormats::V3, WriteFormats::V2),
        (WriteFormats::V2, WriteFormats::Dual),
    ] {
        let committed = std::fs::read(&path).unwrap();
        generation.store(102, Ordering::SeqCst);
        assert_eq!(
            write(current, Some(&old)).await.unwrap(),
            MmapWriteOutcome::NoUpdate
        );
        generation.store(101, Ordering::SeqCst);
        assert!(
            matches!(write(next, Some(&old)).await, Err(StatsigErr::InvalidOperation(error)) if error.contains("older config generation"))
        );
        assert_eq!(std::fs::read(&path).unwrap(), committed);
        // A restart has no in-memory cursor. Both the ordinary full fetch and
        // a format transition must still retain the newer committed snapshot.
        for formats in [current, next] {
            assert!(
                matches!(write(formats, None).await, Err(StatsigErr::InvalidOperation(error)) if error.contains("older config generation"))
            );
            let requests = server.received_requests().await.unwrap();
            let url = &requests.last().unwrap().url;
            assert!(
                !url.query_pairs()
                    .any(|(key, _)| key == "sinceTime" || key == "checksum")
            );
            assert_eq!(std::fs::read(&path).unwrap(), committed);
        }
        if current == WriteFormats::V3 {
            let mut manifest: serde_json::Value = serde_json::from_slice(&committed).unwrap();
            manifest["format_version"] = json!("invalid");
            std::fs::write(&path, serde_json::to_vec(&manifest).unwrap()).unwrap();
            let plan = conditional_fetch(&key, Some(&server.uri()), current, None).unwrap();
            assert_eq!((plan.floor, plan.cursor), (103, None));
        }
        generation.store(103, Ordering::SeqCst);
        assert_eq!(
            write(next, Some(&old)).await.unwrap(),
            MmapWriteOutcome::Published(new.clone())
        );
    }

    // A different reader build cannot use this archive, but its publication
    // still protects generation 103 from a restarted writer with no cursor.
    for (version, fingerprint) in [
        (MmapDataV3::FORMAT_VERSION, [0; 32]),
        (5, hash_fingerprint()),
    ] {
        let bytes = std::fs::read(&path).unwrap();
        let mut manifest = parse_manifest(&bytes).unwrap().unwrap();
        #[cfg(target_os = "linux")]
        if version == 5 {
            // The writer checks the committed file length without reading its contents.
            // A sparse file exercises the narrow build's size limit without allocating 1 GiB.
            let wide = new_mmap_temp_file(&path).unwrap();
            manifest.v3.metadata.len = (1 << 30) + 1;
            manifest.v3.files[0].len = manifest.v3.metadata.len;
            wide.as_file().set_len(manifest.v3.metadata.len).unwrap();
            wide.persist(archive_path(&path, manifest.v3.metadata.alternate))
                .unwrap();
        }
        manifest.v3.metadata.version = version;
        manifest.v3.metadata.hash_fingerprint = Some(fingerprint);
        manifest.v3.metadata_sha256 =
            metadata_hash(&manifest.v3.metadata, manifest.v2.as_ref()).unwrap();
        let mut wire: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
        wire["v3"] = serde_json::to_value(manifest.v3).unwrap();
        let foreign = serde_json::to_vec(&wire).unwrap();
        std::fs::write(&path, &foreign).unwrap();

        generation.store(101, Ordering::SeqCst);
        assert!(
            matches!(write(WriteFormats::V2, None).await, Err(StatsigErr::InvalidOperation(error)) if error.contains("older config generation"))
        );
        assert_eq!(std::fs::read(&path).unwrap(), foreign);

        generation.store(103, Ordering::SeqCst);
        assert_eq!(
            write(WriteFormats::Dual, Some(&new)).await.unwrap(),
            MmapWriteOutcome::Published(new.clone())
        );
    }

    // A compatible evaluator cannot make a foreign interned archive usable.
    // Fetch the full response, but keep the committed generation as the floor.
    let bytes = std::fs::read(&path).unwrap();
    let mut wire: serde_json::Value = serde_json::from_slice(&bytes).unwrap();
    wire["format_version"] = json!(4);
    std::fs::write(&path, serde_json::to_vec(&wire).unwrap()).unwrap();
    let plan =
        conditional_fetch(&key, Some(&server.uri()), WriteFormats::Dual, Some(&old)).unwrap();
    assert_eq!(plan.cursor, None);
    assert_eq!(plan.floor, 103);

    // A timestamp alone, without an archive reference, cannot block repair.
    std::fs::write(&path, br#"{"lcut":999}"#).unwrap();
    generation.store(102, Ordering::SeqCst);
    let repaired = MmapSyncCursor {
        lcut: 102,
        ..old.clone()
    };
    assert_eq!(
        write(WriteFormats::V2, Some(&old)).await.unwrap(),
        MmapWriteOutcome::Published(repaired)
    );
}

#[tokio::test]
async fn previous_interned_layout_keeps_its_floor_until_upgrade_or_retirement() {
    use crate::interned_values::interned_store::previous_mmap_path;

    let key = format!("previous-layout-{}", uuid::Uuid::new_v4());
    let manifest = mmap_manifest_path_for_sdk_key(&key);
    let current = mmap_v2_path_for_sdk_key(&key);
    let Some((version, previous)) = previous_mmap_path(&key, &current) else {
        return;
    };
    std::fs::create_dir_all(manifest.parent().unwrap()).unwrap();
    let fixture =
        Path::new(env!("CARGO_MANIFEST_DIR")).join(format!("tests/data/interned_v{version}.mmap"));
    std::fs::copy(fixture, &previous).unwrap();
    std::fs::write(&current, b"interrupted upgrade").unwrap();
    let identity = MmapArtifactIdentity::from_file(&File::open(&previous).unwrap()).unwrap();
    let publication = json!({"v2": identity, "lcut": 123});
    std::fs::write(&manifest, serde_json::to_vec(&publication).unwrap()).unwrap();

    let snapshot = InternedStore::inspect_mmap_artifact(&key).unwrap();
    assert_eq!(snapshot.format_version, Some(version));
    assert_eq!(snapshot.v2_bytes, Some(identity.len));
    let plan = conditional_fetch(&key, None, WriteFormats::V2, None).unwrap();
    assert_eq!(plan.floor, 123);

    let server = MockServer::start().await;
    serve_json(&server, &complete_response()).await;
    let cursor = MmapSyncCursor {
        lcut: 123,
        checksum: Some("cursor".into()),
    };
    let options = StatsigOptions {
        specs_url: Some(server.uri()),
        ..Default::default()
    };
    let outcome =
        mmap_writer::fetch_and_write_mmap(&key, Some(&options), Some(&cursor), WriteFormats::V2)
            .await
            .unwrap();
    assert_eq!(outcome, MmapWriteOutcome::Published(cursor));
    let snapshot = InternedStore::inspect_mmap_artifact(&key).unwrap();
    assert_eq!(
        snapshot.format_version,
        Some(crate::interned_values::INTERNED_MMAP_FORMAT_VERSION)
    );

    write_for_test(&key, &server.uri(), WriteFormats::V3)
        .await
        .unwrap();
    assert!(!current.exists());
    assert!(!previous.exists());
}
