use super::*;
use crate::interned_values::interned_store::mmap_manifest::stage_mmap_manifest;

const LIMIT: u64 = 5400;

fn specs(time: u64) -> SpecsResponseFull {
    let mut body = complete_response();
    body["time"] = json!(time);
    for name in ["e", "c", "d", "a", "b"] {
        body["dynamic_configs"][name] = json!({
            "type": "dynamic_config", "entity": "dynamic_config", "salt": "s", "idType": "userID",
            "defaultValue": {"generation": time, "text": name.repeat(2000)}, "enabled": true, "rules": []
        });
    }
    serde_json::from_value(body).unwrap()
}

fn stage(
    key: &str,
    specs: &SpecsResponseFull,
    verified: &VerifiedRemoteConfigValues,
    limit: u64,
) -> Result<super::super::super::StagedManifest, StatsigErr> {
    let path = mmap_manifest_path_for_sdk_key(key);
    let previous = conditional_fetch(key, None, WriteFormats::V3, None)?;
    let archive = StagedArchive::with_limit(specs, verified, key, None, limit)?;
    stage_mmap_manifest(
        &path,
        None,
        MmapProjectId::for_sdk_key(key),
        Some(archive),
        previous.previous_v3,
        Some(specs.time),
    )
}

#[test]
fn split_only_above_exact_file_limit() {
    let key = &format!("split-{}", uuid::Uuid::new_v4());
    // Measure one pair. Other pairs can have different serialized sizes.
    let mut specs = specs(1);
    specs
        .dynamic_configs
        .0
        .retain(|name, _| matches!(name.as_str(), "a" | "b"));
    let files = |limit| {
        StagedArchive::with_limit(&specs, &Default::default(), key, None, limit)
            .unwrap()
            .files
    };
    let size = files(MAX_ARCHIVE_BYTES)[0].len;
    assert_eq!(files(size).len(), 1);
    let staged = files(size - 1);
    assert_eq!(staged.len(), 2); // main, [a,b]
    let pair_size = staged[1].len;
    assert_eq!(files(pair_size).len(), 2);
    assert_eq!(files(pair_size - 1).len(), 3);
}

#[test]
fn publish_split_snapshot_and_repair_before_reusing_cursor() {
    let key = &format!("split-{}", uuid::Uuid::new_v4());
    let path = mmap_manifest_path_for_sdk_key(key);
    let publish = |time, limit| stage(key, &specs(time), &Default::default(), limit)?.commit(&path);
    publish(1, MAX_ARCHIVE_BYTES).unwrap();
    let single = std::fs::read(&path).unwrap();
    let mut legacy: serde_json::Value = serde_json::from_slice(&single).unwrap();
    let files = legacy["v3"]
        .as_object_mut()
        .unwrap()
        .remove("files")
        .unwrap();
    assert_eq!(files.as_array().unwrap().len(), 1);
    let reference = parse_manifest(&serde_json::to_vec(&legacy).unwrap())
        .unwrap()
        .unwrap()
        .v3;
    assert!(reference.is_compatible());
    assert_eq!(
        reference.members(&path).unwrap()[0].0,
        archive_path(&path, false)
    );
    drop(stage(key, &specs(2), &Default::default(), LIMIT).unwrap());
    assert_eq!(single, std::fs::read(&path).unwrap());
    assert!(archive_path(&path, false).exists());
    publish(2, LIMIT).unwrap();
    let previous = std::fs::read(&path).unwrap();
    let wire: serde_json::Value = serde_json::from_slice(&previous).unwrap();
    assert!(wire.get("v3").is_none());
    assert_eq!(wire["v3_split"]["files"].as_array().unwrap().len(), 4);
    assert!(!archive_path(&path, false).exists());
    let meta = read_manifest(&path).unwrap().unwrap().v3;
    assert!(meta.is_compatible());
    let members = meta.members(&path).unwrap();
    // Fail partway through installing the next generation.
    let blocked = part_path(&path, !meta.metadata.alternate, 2);
    std::fs::create_dir(&blocked).unwrap();
    assert!(publish(3, LIMIT).is_err());
    std::fs::remove_dir(&blocked).unwrap();
    for (file, len, digest) in &members {
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let permissions = std::fs::metadata(file).unwrap().permissions();
            assert_eq!(permissions.mode() & 0o777, 0o644);
        }
        let data = std::fs::read(file).unwrap();
        assert_eq!(data.len() as u64, *len);
        assert!(*len <= LIMIT);
        assert_eq!(&Sha256::digest(data)[..], digest);
    }
    for (limit, subject) in [(1, "Shared data"), (1000, "Individual dynamic config")] {
        let err = publish(3, limit).unwrap_err();
        assert!(format!("{err:?}").contains(subject), "{err:?}");
    }
    assert_eq!(previous, std::fs::read(&path).unwrap());
    let cursor = MmapSyncCursor {
        lcut: 1,
        checksum: None,
    };
    let plan = || conditional_fetch(key, None, WriteFormats::V3, Some(&cursor)).unwrap();
    assert_eq!(plan().cursor.unwrap().lcut, 2);
    std::fs::remove_file(&members[1].0).unwrap();
    assert!(plan().cursor.is_none());
    publish(3, MAX_ARCHIVE_BYTES).unwrap();
    assert!(!read_manifest(&path).unwrap().unwrap().v3.split());
    assert!(members.iter().all(|(p, _, _)| !p.exists()));
    retire_unused(&path, None, None);
    std::fs::remove_file(path).unwrap();
}

#[cfg(any(unix, windows))]
#[test]
fn batch_validates_all_parts_before_pinning_and_indexes_one_generation() {
    use crate::interned_string::InternedString;
    let batch = MmapPreloadBatch::lock();
    let key = &format!("split-{}", uuid::Uuid::new_v4());
    let path = mmap_manifest_path_for_sdk_key(key);
    let publish = |time| {
        stage(key, &specs(time), &Default::default(), LIMIT)
            .unwrap()
            .commit(&path)
            .unwrap()
    };
    publish(1);
    let last = part_path(&path, false, 3);
    let old = std::fs::read(last).unwrap();
    publish(2);
    let last = part_path(&path, true, 3);
    let bytes = std::fs::read(&last).unwrap();
    assert_eq!(old.len(), bytes.len());
    let before = free_mappings();
    let preload = || batch.preload(&[key], &[], PreloadMode::Bootstrap(None));
    std::fs::remove_file(&last).unwrap();
    assert!(preload().is_err());
    let (_, report) = batch
        .preload(&[], &[key], PreloadMode::Bootstrap(None))
        .unwrap();
    assert_eq!(report.loaded, 0);
    assert_eq!(report.skipped_optional.len(), 1);
    std::fs::write(&last, &old).unwrap();
    assert!(preload().is_err());
    std::fs::write(&last, &bytes[..bytes.len() - 1]).unwrap();
    assert!(preload().is_err());
    let raw = std::fs::read(&path).unwrap();
    let mut wire: serde_json::Value = serde_json::from_slice(&raw).unwrap();
    let mut reference = read_manifest(&path).unwrap().unwrap().v3;
    // Correct checksums alone cannot establish structural validity or unique config names.
    for invalid in [
        vec![0; bytes.len()],
        std::fs::read(part_path(&path, true, 1)).unwrap(),
    ] {
        std::fs::write(&last, &invalid).unwrap();
        let meta = &mut reference.metadata;
        reference.files[3].len = invalid.len() as u64;
        reference.files[3].sha256 = Sha256::digest(invalid).into();
        meta.len = reference.files.iter().map(|f| f.len).sum();
        meta.sha256 = parts::generation(&reference.files);
        reference.metadata_sha256 = metadata_hash(meta, None).unwrap();
        wire["v3_split"] = serde_json::to_value(&reference).unwrap();
        std::fs::write(&path, serde_json::to_vec(&wire).unwrap()).unwrap();
        assert!(preload().is_err());
    }
    std::fs::write(&path, raw).unwrap();
    std::fs::write(&last, &bytes).unwrap();
    assert!(prepare(key, false, None, 3, None).unwrap().is_none());
    assert_eq!(free_mappings(), before);
    let (snapshots, report) = preload().unwrap();
    assert_eq!(report.loaded, 1);
    assert_eq!(free_mappings(), before - 4);
    let snapshot = &snapshots[0];
    publish(3);
    assert!(preload().is_err());
    assert_eq!(snapshot.specs.time, 2);
    assert_eq!(snapshot.specs.checksum.as_deref(), Some("cursor"));
    assert_eq!(
        snapshot.specs.default_environment.as_deref(),
        Some("staging")
    );
    assert_eq!(snapshot.specs.dynamic_configs.0.len(), 5);
    for name in ["a", "b", "c", "d", "e"] {
        let spec = &snapshot.specs.dynamic_configs.0[&InternedString::from_str_ref(name)];
        assert!(spec.is_mmap());
        assert_eq!(
            spec.view().default_value().json_value().unwrap()["generation"],
            2
        );
    }
    retire_unused(&path, None, None);
    std::fs::remove_file(path).unwrap();
}

pub(super) fn round_trip_remote(source: DirectMmapSnapshot, sha: &str) {
    use crate::interned_string::InternedString;
    let key = &format!("split-remote-{}", uuid::Uuid::new_v4());
    let path = mmap_manifest_path_for_sdk_key(key);
    let mut combined = specs(1);
    combined
        .dynamic_configs
        .0
        .extend(source.specs.dynamic_configs.0);
    stage(key, &combined, &source.verified_remote_values, LIMIT)
        .unwrap()
        .commit(&path)
        .unwrap();
    let name = InternedString::from_str_ref("large_config");
    let mut proof = source.verified_remote_values[&name][sha]
        .mmap_proof()
        .unwrap();
    let metadata = proof.metadata().unwrap();
    let owned = {
        let archive = WriterArchive::open(key).unwrap().unwrap();
        let index = archive.index().unwrap();
        proof.byte_length += 1;
        assert!(
            index
                .copy_value(&proof.metadata().unwrap())
                .unwrap()
                .is_none()
        );
        index.copy_value(&metadata).unwrap().unwrap()
    };
    assert!(owned.value.get_json_archived_ref().is_none());

    // A damaged part invalidates the entire set, even when the proof is in another part.
    let reference = read_manifest(&path).unwrap().unwrap().v3;
    let part = &reference.members(&path).unwrap()[1].0;
    let mut bytes = std::fs::read(part).unwrap();
    bytes[0] ^= 1;
    std::fs::write(part, &bytes).unwrap();
    assert!(WriterArchive::open(key).unwrap().is_none());
    bytes[0] ^= 1;
    std::fs::write(part, bytes).unwrap();

    let loaded = read(key).unwrap().unwrap();
    assert!(!loaded.mapping.configs.is_empty());
    let value = &loaded.specs.dynamic_configs.0[&name]
        .as_spec_ref()
        .default_value;
    assert!(loaded.verified_remote_values[&name][sha].matches_backing_value(value));
    retire_unused(&path, None, None);
    std::fs::remove_file(path).unwrap();
}
