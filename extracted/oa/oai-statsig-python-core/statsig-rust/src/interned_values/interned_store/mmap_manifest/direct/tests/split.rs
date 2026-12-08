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
    let specs = specs(1);
    let files = |limit| {
        StagedArchive::with_limit(&specs, &Default::default(), key, None, limit)
            .unwrap()
            .files
    };
    let size = files(MAX_ARCHIVE_BYTES)[0].len;
    assert_eq!(files(size).len(), 1);
    assert!(files(size - 1).len() > 1);
    let staged = files(LIMIT);
    assert_eq!(staged.len(), 4); // main, [a,b], [c,d], [e]
    let pair_size = staged[1].len;
    assert_eq!(files(pair_size).len(), 4);
    assert_eq!(files(pair_size - 1).len(), 6);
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
