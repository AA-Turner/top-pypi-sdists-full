use super::*;
use crate::{
    evaluation::evaluation_data::SpecView,
    interned_string::InternedString,
    interned_values::{
        interned_store::mmap_manifest::stage_mmap_manifest, mmap_data_v3::ArchivedDirectReturnable,
    },
    specs_response::{spec_types::Spec, specs_hash_map::SpecPointer},
};

fn publish(key: &str, time: u64, payload_bytes: usize) -> Result<(), StatsigErr> {
    publish_configs(key, time, payload_bytes, 1)
}

fn publish_configs(
    key: &str,
    time: u64,
    payload_bytes: usize,
    count: usize,
) -> Result<(), StatsigErr> {
    let spec = |entity| -> Spec {
        serde_json::from_value(json!({
            "type": entity, "entity": entity, "salt": "s", "idType": "userID",
            "defaultValue": {"generation": time}, "enabled": true, "rules": []
        }))
        .unwrap()
    };
    let mut config = spec("dynamic_config");
    let mut layer = spec("layer");
    layer.default_value = config.default_value.clone();
    // Separate zero-filled allocations stay cheap on Linux. from_specs retains their Arcs.
    const FIELD_COUNT: u8 = 128;
    let chunk_bytes = payload_bytes / usize::from(FIELD_COUNT);
    let fields = || {
        (0..FIELD_COUNT).map(|i| {
            let mut bytes = vec![0; chunk_bytes];
            bytes[0] = i;
            InternedString::from_string_uninterned(String::from_utf8(bytes).unwrap())
        })
    };
    config.fields_used = Some(fields().collect());
    let mut specs = SpecsResponseFull {
        time,
        has_updates: true,
        ..Default::default()
    };
    let name = InternedString::from_str_ref("shared");
    specs
        .dynamic_configs
        .insert(name.clone(), SpecPointer::from_spec(config));
    specs
        .layer_configs
        .insert(name, SpecPointer::from_spec(layer));

    for n in 1..count {
        let mut config = spec("dynamic_config");
        config.fields_used = Some(fields().collect());
        specs.dynamic_configs.insert(
            InternedString::from_str_ref(&format!("extra{n}")),
            SpecPointer::from_spec(config),
        );
    }
    let path = mmap_manifest_path_for_sdk_key(key);
    let project = MmapProjectId::for_sdk_key(key);
    let archive = StagedArchive::new(&specs, &Default::default(), key, None)?;
    let previous_slot = read_manifest(&path)?.map(|manifest| manifest.v3.slot());
    stage_mmap_manifest(
        &path,
        None,
        project,
        Some(archive),
        previous_slot,
        Some(time),
    )?
    .commit(&path)
}

fn check_values(key: &str, generation: u64, payload_bytes: usize) {
    let specs = read(key).unwrap().unwrap().specs;
    assert_eq!(specs.time, generation);
    let backing = |p: &SpecPointer| {
        let view = p.view();
        assert_eq!(
            view.default_value().json_value().unwrap()["generation"],
            generation
        );
        let SpecView::Direct(spec, _) = view else {
            panic!("expected a direct evaluator spec")
        };
        let ArchivedDirectReturnable::Json { value, .. } = &spec.default_value else {
            panic!("expected an archived JSON returnable")
        };
        value
    };
    let name = InternedString::from_str_ref("shared");
    let early = backing(&specs.dynamic_configs.0[&name]);
    let late = backing(&specs.layer_configs.0[&name]);
    assert!(std::ptr::eq(early.get(), late.get()));
    // ArchivedRc is transparent over its RelPtr. Measure the layer's pointer to
    // the shared returnable serialized before the dynamic config's fields_used.
    let from = std::ptr::from_ref(late).addr();
    let to = std::ptr::from_ref(late.get()).addr();
    let distance = from.checked_sub(to).unwrap();
    assert!(
        distance > payload_bytes,
        "relative reference spans {distance} bytes"
    );
}

fn publication_paths(key: &str) -> [tempfile::TempPath; 3] {
    let path = mmap_manifest_path_for_sdk_key(key);
    [archive_path(&path, false), archive_path(&path, true), path]
        .map(|p| tempfile::TempPath::try_from_path(p).unwrap())
}

#[test]
fn shared_returnable_across_evaluator_tables() {
    let key = &format!("offsets-{}", uuid::Uuid::new_v4());
    let _paths = publication_paths(key);
    publish(key, 1, 16 << 10).unwrap();
    check_values(key, 1, 16 << 10);
}

#[test]
#[ignore = "stages up to 1 GiB; run with a disk-backed TMPDIR"]
fn oversized_archive_preserves_last_publication() {
    let key = &format!("offsets-{}", uuid::Uuid::new_v4());
    let [_first, _second, manifest] = publication_paths(key);
    publish(key, 1, 1024).unwrap();
    let previous = std::fs::read(&manifest).unwrap();
    let result = publish(key, 2, MAX_ARCHIVE_BYTES as usize);
    assert!(
        matches!(result, Err(StatsigErr::SerializationError(ref msg)) if msg.contains("archive size limit")),
        "{result:?}"
    );
    assert_eq!(std::fs::read(&manifest).unwrap(), previous);
    check_values(key, 1, 1024);
}

#[test]
#[ignore = "writes and maps over 1 GiB; run with a disk-backed TMPDIR"]
fn split_above_one_gib() {
    let key = &format!("split-{}", uuid::Uuid::new_v4());
    let path = mmap_manifest_path_for_sdk_key(key);
    publish_configs(key, 7, 1 << 29, 2).unwrap();
    let meta = read_manifest(&path).unwrap().unwrap().v3;
    assert!(meta.metadata.len > (1 << 30));
    assert_eq!(meta.files.len(), 3);
    assert!(meta.files.iter().all(|f| f.len < (1 << 30)));
    let snapshot = read(key).unwrap().unwrap();
    assert_eq!(snapshot.specs.dynamic_configs.0.len(), 2);
    for spec in snapshot
        .specs
        .dynamic_configs
        .0
        .values()
        .chain(snapshot.specs.layer_configs.0.values())
    {
        assert!(spec.is_mmap());
        assert_eq!(
            spec.view().default_value().json_value().unwrap()["generation"],
            7
        );
    }
    retire_unused(&path, None, None);
    std::fs::remove_file(path).unwrap();
}
