use std::collections::{HashMap, HashSet};

use statsig_rust::evaluation::evaluator_context::IdListResolution;
use statsig_rust::{IdListManifest, IdListMetadata};

// Compile the migration example as a downstream crate. IdList is reached through
// the public resolver even though its defining module is private.
fn materialize_memberships(resolver: &IdListResolution<'_>) -> Vec<HashSet<String>> {
    match resolver {
        IdListResolution::MapLookup(lists) => lists
            .values()
            .map(|list| {
                let _member = list.ids.contains("AbCd1234");
                let _count = list.ids.len();
                list.ids.iter().map(str::to_owned).collect()
            })
            .collect(),
        IdListResolution::Callback(_) => Vec::new(),
    }
}

#[test]
fn inferred_id_list_storage_supports_the_migration_example() {
    let lists = HashMap::new();
    let resolver = IdListResolution::MapLookup(&lists);
    assert!(materialize_memberships(&resolver).is_empty());
}

#[test]
fn public_manifest_type_uses_the_sdk_wire_schema() {
    let row = r#"{"key":"embedded","url":"https://example.test/list","size":12,"creationTime":-1,"ts":"optional"}"#;
    let body = format!(r#"{{"canonical":{row}}}"#);
    let manifest: IdListManifest = serde_json::from_str(&body).unwrap();
    let metadata: &IdListMetadata = &manifest["canonical"].metadata;
    assert_eq!(metadata.name, "embedded");
    assert_eq!(metadata.file_id, None);
    assert_eq!(metadata.creation_time, -1);

    let duplicate_size = body.replace(r#""size":12"#, r#""size":0,"size":12"#);
    assert!(serde_json::from_str::<IdListManifest>(&duplicate_size).is_err());
    let malformed_row = format!(r#"{{"canonical":{row},"malformed":null}}"#);
    assert!(serde_json::from_str::<IdListManifest>(&malformed_row).is_err());
}

#[test]
fn portable_snapshot_supports_a_short_circuiting_rank_visitor() {
    use statsig_rust::portable_id_list_ef::{encode_prefix_v1, validate_v1};

    let (_, bytes) = encode_prefix_v1(b"+AAAAAAAC\n+AAAAAAAA\n", 10)
        .unwrap()
        .unwrap();
    let snapshot = validate_v1(&bytes).unwrap();
    let mut ranks = Vec::new();
    let completed = snapshot.walk(&bytes, |rank| {
        ranks.push(rank);
        false
    });
    assert!(!completed.unwrap());
    assert_eq!(ranks, [0]);
}

#[test]
fn portable_packers_write_the_count_at_the_start_with_an_offset_directory() {
    use statsig_rust::portable_id_list_ef::packed::Ef;

    let ef = Ef::layout(1, 16).unwrap();
    let mut bulk = vec![0; ef.end];
    let mut streamed = bulk.clone();

    ef.pack(&[7u64.to_ne_bytes()], &mut bulk);
    let mut stream = ef.stream(&mut streamed);
    assert!(stream.push(7));
    assert!(stream.finish());

    assert_eq!(&bulk[..8], &1u64.to_le_bytes());
    assert_eq!(&bulk[8..16], &[0; 8]);
    assert_eq!(bulk, streamed);
    assert!(ef.contains(&streamed, 7));
}
