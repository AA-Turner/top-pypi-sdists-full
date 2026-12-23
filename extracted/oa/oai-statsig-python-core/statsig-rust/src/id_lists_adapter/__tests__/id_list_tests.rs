use super::*;
use crate::IdListKeyFormat;
use crate::hashing::IdListFingerprintWidth as Width;

fn metadata() -> IdListMetadata {
    IdListMetadata {
        name: "employees".to_string(),
        url: "https://example.com/employees".to_string(),
        file_id: Some("file-1".to_string()),
        size: 0,
        creation_time: 1,
    }
}

#[test]
fn cloned_hash_list_shares_ids_until_an_edit_changes_membership() {
    let update = |body: &str| IdListUpdate {
        raw_changeset: Some(body.to_owned()),
        new_metadata: metadata(),
    };
    let mut original = IdList::new(metadata());
    original.apply_update(update("+alice\n"));

    let mut updated = original.clone();
    let no_changes = "+alice\n-missing\n";
    updated.apply_update(update(no_changes));
    assert!(Arc::ptr_eq(&original.ids, &updated.ids));
    assert_eq!(
        updated.metadata.size,
        original.metadata.size + no_changes.len() as u64
    );

    updated.apply_update(update("+alice\n+bob\n-alice\n+alice\n+carol\n"));

    assert!(!Arc::ptr_eq(&original.ids, &updated.ids));
    assert!(original.ids.contains("alice"));
    assert!(!original.ids.contains("bob"));
    assert!(updated.ids.contains("alice"));
    assert!(updated.ids.contains("bob"));
    assert!(updated.ids.contains("carol"));
}

#[test]
fn encodings_preserve_id_whitespace_and_consume_ignored_lines() {
    let body = "+  member  \r\n+member\n-member\n+\t\n-\u{2003}\n +ignored\nλignored\n+é \n";
    for encoding in [IdListEncoding::Hash, IdListEncoding::EliasFano] {
        let mut list = IdList::new(metadata());
        list.apply_update_with_encoding(
            encoding,
            IdListUpdate {
                raw_changeset: Some(body.into()),
                new_metadata: metadata(),
            },
        );
        assert_eq!(list.metadata.size, body.len() as u64);
        assert_eq!(list.ids.len(), 2);
        assert!(list.ids.contains("  member  "));
        assert!(list.ids.contains("é "));
    }
}

#[test]
fn resident_membership_uses_sdk_storage_for_uniform_and_dense_lists() {
    use crate::portable_id_list_ef::packed;

    let key = |rank| String::from_utf8(packed::encode(rank).to_vec()).unwrap();
    for (stride, expect_ef) in [(1 << 36, true), (1, false)] {
        let body: String = (0..1200)
            .map(|i| format!("+{}\n", key(i * stride)))
            .collect();
        let mut resident = IdListMembership::default();
        let mut local = IdList::new(metadata());
        let name = local.metadata.name.clone();
        let last = key(1199 * stride);
        let replacement = key((1 << 48) - 1);
        for changes in [&body, &format!("-{last}\r\n\n+{replacement}")] {
            resident.apply(&name, changes.as_bytes()).unwrap();
            local.apply_update_with_encoding(
                IdListEncoding::EliasFano,
                IdListUpdate {
                    raw_changeset: Some(changes.to_owned()),
                    new_metadata: local.metadata.clone(),
                },
            );
            local
                .ids
                .assert_packed_width(expect_ef.then_some(Width::Bits48));
            resident
                .ids
                .assert_packed_width(expect_ef.then_some(Width::Bits48));
            assert_eq!(*resident.ids, *local.ids);
        }
        assert!(!resident.contains(&last));
        assert!(resident.contains(&replacement));
    }
}

#[test]
fn resident_membership_applies_mixed_edits_and_rejects_invalid_utf8_atomically() {
    use crate::hashing::{HashUtil, IdListFingerprintWidth::Bits48};

    let key = HashUtil::new().id_list_key("alice", Bits48);
    assert_eq!(key, "K9gGyX8O");
    let mut original = IdListMembership::default();
    original
        .apply("employees", format!("+{key}").into_bytes())
        .unwrap();

    let edits = format!("-{key}\n?ignored\n+side-hash-key\n");
    for input in [
        Cow::Borrowed(edits.as_bytes()),
        Cow::Owned(edits.clone().into_bytes()),
    ] {
        let mut list = original.clone();
        list.apply("employees", input).unwrap();
        assert!(!list.contains(&key));
        assert!(list.contains("side-hash-key"));
        assert!(!list.contains("ignored"));
    }
    assert!(original.contains(&key));
    assert!(!original.contains("side-hash-key"));

    let mut invalid = edits.into_bytes();
    invalid.push(0xff);
    for input in [
        Cow::Borrowed(invalid.as_slice()),
        Cow::Owned(invalid.clone()),
    ] {
        let mut list = original.clone();
        assert_eq!(
            list.apply("employees", input).unwrap_err().kind(),
            io::ErrorKind::InvalidData
        );
        assert!(Arc::ptr_eq(&list.ids, &original.ids));
    }
}

#[test]
fn ef_compaction_preserves_packed_and_pinned_readers() {
    use base64::{Engine, prelude::BASE64_STANDARD_NO_PAD};

    for &width in Width::ALL {
        let mut ids = Arc::new(IdListIds::with_key_width(width));
        let keys: Vec<_> = (0..=16)
            .map(|i| BASE64_STANDARD_NO_PAD.encode(vec![i; width.bytes()]))
            .collect();
        let apply = |ids: &mut Arc<IdListIds>, op, slice: &[String]| {
            let mut body = String::new();
            for key in slice {
                body.push(op);
                body.push_str(key);
                body.push('\n');
            }
            ids.apply_private_elias_fano_changes("members", body.into());
        };
        apply(&mut ids, '+', &keys[..16]);
        apply(&mut ids, '+', &keys[16..]);
        assert_eq!(ids.delta_len_for_test(), 1);
        let pinned = Arc::clone(&ids);
        apply(&mut ids, '-', &keys[..15]);
        assert_eq!(ids.delta_len_for_test(), 0);

        for (snapshot, expected) in [(pinned, &keys[..]), (ids, &keys[15..])] {
            assert_eq!(*snapshot, expected.iter().cloned().collect());
            snapshot.assert_packed_width(Some(width));
            assert_eq!(snapshot.iter().count(), expected.len());
        }
    }
}

#[test]
fn resident_replays_wide_writer_logs_and_rejects_incompatible_prefixes() {
    let fixture: serde_json::Value =
        serde_json::from_str(include_str!("../../../tests/data/id_list_files.json")).unwrap();
    let users = ["member", "collision"].map(|name| fixture[name].as_str().unwrap());
    let name = "qa";
    for (file_id, header) in [
        ("legacy", ""),
        (
            "idlist-v2.sha256-48.fixture",
            "!statsig-id-list-v2 sha256-48\n",
        ),
    ] {
        let body = format!("{header}{}", fixture["legacy"]["base"].as_str().unwrap());
        let members = IdListFileVersion {
            file_id: Some(file_id),
            creation_time: 1,
            size: body.len() as u64,
        }
        .update_from(None)
        .unwrap()
        .apply_to_membership(name, None, body.as_bytes())
        .unwrap();
        assert_eq!(users.map(|id| members.contains_id(id)), [true, true]);
    }
    for vector in fixture["vectors"].as_array().unwrap() {
        let token = vector["encoding"].as_str().unwrap();
        let format = IdListKeyFormat::parse(token).unwrap();
        assert_eq!(format.token(), token);
        let file = format!("idlist-v2.{token}.fixture");
        let [base, delta] = ["base", "delta"].map(|part| vector[part].as_str().unwrap());
        let encoding = KeyEncoding::for_file(Some(&file));
        let body = format!("{base}{delta}");
        let version = |size: usize| IdListFileVersion {
            file_id: Some(&file),
            creation_time: 1,
            size: size as u64,
        };
        let full = version(base.len()).update_from(None).unwrap();
        let bytes = body.as_bytes();
        let mut original = full.apply_to_membership(name, None, bytes).unwrap();
        // Both 144-bit encodings pack the same rank width. The base and any
        // appended records must still use the encoding of this generation.
        let other = |size| IdListFileVersion {
            file_id: Some(if format.is_exact() {
                "idlist-v2.sha256-144.fixture"
            } else {
                "idlist-v2.user-id-144.fixture"
            }),
            ..version(size)
        };
        let wrong = other(base.len());
        for (update, prior) in [
            (wrong.update_from(None), None),
            (other(body.len()).update_from(Some(wrong)), Some(&original)),
        ] {
            assert!(
                update
                    .unwrap()
                    .apply_to_membership(name, prior, bytes)
                    .is_err()
            );
        }
        for invalid in [delta.trim_end(), "+HTgQ5uKs\n", "+HTgQ5uKsFq9\n"] {
            // Missing LF, legacy width, and (for 64-bit keys) nonzero padding bits.
            assert!(
                original.apply(name, invalid.as_bytes()).is_err(),
                "{invalid:?}"
            );
        }
        let append = version(body.len())
            .update_from(Some(version(base.len())))
            .unwrap();
        let mut corrupt_header = bytes.to_vec();
        corrupt_header[0] = b'?';
        assert!(
            append
                .apply_to_membership(name, Some(&original), &corrupt_header)
                .is_err()
        );
        let apply = |old: &IdListMembership| append.apply_to_membership(name, Some(old), bytes);
        let updated = apply(&original).unwrap();
        for (image, present) in [(&original, [true, false]), (&updated, [false, true])] {
            assert_eq!(image.ids.encoding(), encoding);
            image.ids.assert_packed_width(encoding.key_width());
            let actual = users.map(|id| image.contains_id(id));
            assert_eq!(actual, present, "{file}");
        }
        assert!(apply(&IdListMembership::default()).is_err());
        assert!(apply(&updated).is_err());
    }
}

#[test]
fn ordinary_file_updates_share_membership_until_an_append_or_replacement_is_valid() {
    let first = IdListFileVersion {
        file_id: Some("F"),
        creation_time: 1,
        size: 10,
    };
    let first_body = b"+AAAAAAAB\n";
    let full = first.update_from(None).unwrap();
    let original = full.apply_to_membership("ids", None, first_body).unwrap();
    assert!(original.contains("AAAAAAAB"));
    assert!(first.update_from(Some(first)).is_none());

    let larger = IdListFileVersion { size: 20, ..first };
    let append = larger.update_from(Some(first)).unwrap();
    // Ignore both the previously installed prefix and bytes beyond the manifest.
    let body = b"ignored123+AAAAAAAC\n+AAAAAAAD\n";
    let updated = append
        .apply_to_membership("ids", Some(&original), body)
        .unwrap();
    assert!(updated.contains("AAAAAAAB"));
    assert!(updated.contains("AAAAAAAC"));
    assert!(!updated.contains("AAAAAAAD"));
    assert!(!original.contains("AAAAAAAC"));
    assert!(first.update_from(Some(larger)).is_none());

    assert!(append.apply_to_membership("ids", None, body).is_err());
    assert!(
        append
            .apply_to_membership("ids", Some(&original), first_body)
            .is_err()
    );
    for replacement in [
        IdListFileVersion {
            file_id: Some("G"),
            size: 0,
            ..larger
        },
        IdListFileVersion {
            creation_time: 2,
            size: 0,
            ..larger
        },
    ] {
        let empty = replacement
            .update_from(Some(larger))
            .unwrap()
            .apply_to_membership("ids", Some(&updated), &[])
            .unwrap();
        assert!(!empty.contains("AAAAAAAB"));
        assert!(!empty.contains("AAAAAAAC"));
    }

    let stale = IdListFileVersion {
        creation_time: 0,
        file_id: Some("older"),
        ..larger
    };
    assert!(stale.update_from(Some(first)).is_none());
}

#[test]
fn ordinary_file_updates_match_sdk_edits_and_byte_cursor() {
    let mut sdk = IdList::new(metadata());
    let mut body = Vec::new();
    let mut previous = None;
    let mut resident = None;
    for changes in [
        "+AAAAAAAB\n",
        "-AAAAAAAB\n?ignored\n+AAAAAAAC\n+side-hash-key\n",
        "-side-hash-key\n+AAAAAAAD\n",
    ] {
        body.extend_from_slice(changes.as_bytes());
        let version = IdListFileVersion {
            file_id: Some("file-1"),
            creation_time: 1,
            size: body.len() as u64,
        };
        let updated = version
            .update_from(previous)
            .unwrap()
            .apply_to_membership("employees", resident.as_ref(), &body)
            .unwrap();
        sdk.apply_update_with_encoding(
            IdListEncoding::EliasFano,
            IdListUpdate {
                raw_changeset: Some(changes.into()),
                new_metadata: metadata(),
            },
        );
        assert_eq!(sdk.metadata.size, version.size);
        assert_eq!(*updated.ids, *sdk.ids);
        previous = Some(version);
        resident = Some(updated);
    }

    body.extend_from_slice(b"-AAAAAAAD\n\xff");
    let version = IdListFileVersion {
        size: body.len() as u64,
        ..previous.unwrap()
    };
    let result = version.update_from(previous).unwrap().apply_to_membership(
        "employees",
        resident.as_ref(),
        &body,
    );
    assert_eq!(result.err().unwrap().kind(), io::ErrorKind::InvalidData);
    assert!(resident.unwrap().contains("AAAAAAAD"));
}

#[test]
fn replay_matches_line_splitting_and_ordered_set_edits() {
    let body = concat!(
        "+abcdefgh\n-abcdefgh\n+short\n+abcdefgh\n",
        "+aébcdef\n+🍋🍋\n+ padded \n+abcdefg\r\n",
        "+ab\n+abcd\n+        \n?invalid!\n",
        "-abcdefgh\n-short\n+short\n+final\r",
    );
    let expected: Vec<_> = body.lines().filter_map(parse_edit).collect();
    assert_eq!(edits(body).collect::<Vec<_>>(), expected);
    let mut replayed = Arc::new(IdListIds::new());
    replayed.apply_edits(body, CompactionPolicy::Immediate);
    let expected = [
        "aébcdef", "🍋🍋", " padded ", "abcdefg", "ab", "abcd", "short", "final\r",
    ];
    assert_eq!(replayed.len(), expected.len());
    for id in expected {
        assert!(replayed.contains(id), "missing {id:?}");
    }
}

#[test]
fn initial_mixed_replay_owns_the_image_and_preserves_empty_snapshots() {
    let empty = Arc::new(IdListIds::new());
    let mut ids = Arc::clone(&empty);
    ids.apply_private_elias_fano_changes("members", "-missing\n+removed\n-removed\n".into());
    assert!(Arc::ptr_eq(&ids, &empty));

    Arc::make_mut(&mut ids).insert_str("removed");
    Arc::make_mut(&mut ids).remove("removed");
    ids.apply_private_elias_fano_changes("members", "-missing\n".into());
    assert_eq!(ids.owned_capacities_for_test(), Some((0, 0)));

    let body =
        String::from("+abcdefgh\n+variable-key\n-abcdefgh\n+🍋🍋\n-variable-key\n+variable-key");
    ids.apply_private_elias_fano_changes("members", body.into());
    assert!(empty.is_empty());
    assert!(ids.owned_capacities_for_test().is_none());
    assert_eq!(ids.partition_counts(), (1, 1));
    assert!(ids.contains("🍋🍋"));
    assert!(ids.contains("variable-key"));
}

#[test]
fn initial_wide_replay_applies_edits_in_file_order() {
    use base64::{Engine, prelude::BASE64_STANDARD_NO_PAD};

    for width in [Width::Bits64, Width::Bits128, Width::Bits144] {
        let mut rank = vec![0; width.bytes()];
        let restored = BASE64_STANDARD_NO_PAD.encode(&rank);
        rank[width.bytes() - 1] = 1;
        let removed = BASE64_STANDARD_NO_PAD.encode(&rank);

        let empty = Arc::new(IdListIds::with_key_width(width));
        let mut ids = Arc::clone(&empty);
        let body =
            format!("-{restored}\n+{restored}\n+{removed}\n+{removed}\n-{restored}\n-{removed}\n");
        ids.apply_private_elias_fano_changes("members", body.as_str().into());
        assert!(Arc::ptr_eq(&ids, &empty));

        ids.apply_private_elias_fano_changes("members", format!("{body}+{restored}").into());
        assert_eq!(ids.len(), 1);
        assert!(ids.contains(&restored));
        assert!(!ids.contains(&removed));
        ids.assert_packed_width(Some(width));
    }
}

#[test]
fn initial_wide_replay_keeps_keys_that_cannot_be_packed() {
    const KEPT: &str = "AAAAAAAAAAA";
    const REMOVED: &str = "AAAAAAAAAAE";
    for unencodable in ["short", "!!!!!!!!!!!"] {
        let mut ids = Arc::new(IdListIds::with_key_width(Width::Bits64));
        let body = format!("+{KEPT}\n+{REMOVED}\n-{REMOVED}\n+{unencodable}");
        ids.apply_private_elias_fano_changes("members", body.into());
        assert_eq!(ids.len(), 2);
        assert!(ids.contains(KEPT));
        assert!(ids.contains(unencodable));
        assert!(!ids.contains(REMOVED));
    }
}

#[test]
fn repeated_image_edits_change_counts_once_and_reversals_clear_the_delta() {
    let mut ids = Arc::new(IdListIds::new());
    ids.apply_private_elias_fano_changes("members", "+abcdefgh\n+variable-key\n".into());
    let base = Arc::clone(&ids);
    ids.apply_private_elias_fano_changes("members", "+abcdefgh\n-missing\n".into());
    assert!(Arc::ptr_eq(&ids, &base));

    ids.apply_private_elias_fano_changes("members", "-abcdefgh\n-abcdefgh\n+new\n+new\n".into());
    assert_eq!(ids.partition_counts(), (0, 2));
    assert_eq!(ids.delta_len_for_test(), 2);
    assert!(!ids.contains("abcdefgh"));
    assert!(ids.contains("new"));

    ids.apply_private_elias_fano_changes("members", "+abcdefgh\n+abcdefgh\n-new\n-new\n".into());
    assert!(ids.pending().is_none());
    assert_eq!(ids, base);
}
