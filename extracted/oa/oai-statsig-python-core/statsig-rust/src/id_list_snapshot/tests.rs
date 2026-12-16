use super::*;
use crate::portable_id_list_ef::{encode_prefix_v1, packed, validate_v1};
#[test]
fn snapshot_sorts_triples_and_counts_duplicate_additions_before_removal() {
    let mut raw = Vec::new();
    let mut expected = Vec::new();
    for bin in 0..256u64 {
        // Put the smallest member last. Every other bin repeats its
        // largest member, including the final pair held by the sorter.
        let first = bin << 38;
        for offset in [2, 1 + bin % 2, 0] {
            raw.push(b'+');
            raw.extend(packed::encode(first + offset));
            raw.push(b'\n');
        }
        expected.push(first);
        if bin % 2 == 0 {
            expected.push(first + 1);
        }
        expected.push(first + 2);
    }
    let cursor = raw.len();
    raw.extend_from_slice(b"-AAAAAAAA\n");
    let (end, image) = encode_prefix_v1(&raw, 0).unwrap().unwrap();
    assert_eq!(end, cursor);
    let ef = validate_v1(&image).unwrap();
    assert_eq!(ef.count, expected.len());
    assert!(expected.into_iter().all(|rank| ef.contains(&image, rank)));
}

#[test]
fn decode_checks_every_byte_in_each_position() {
    let alphabet = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    for pos in 0..8 {
        for byte in 0..=u8::MAX {
            let mut key = *b"AAAAAAAA";
            key[pos] = byte;
            let expected = alphabet
                .iter()
                .position(|&c| c == byte)
                .map(|digit| (digit as u64) << (6 * (7 - pos)));
            assert_eq!(packed::decode(&key), expected, "{key:?}");
        }
    }
}

#[test]
fn snapshot_stops_at_the_first_noncanonical_record() {
    let prefix = b"+AAAAAAAA\n+////////\n+AAAAAAAA\n";
    let limits = SnapshotLimits::PORTABLE;
    let image = prepare_v1(prefix, 0, limits).unwrap().encode().unwrap();
    for tail in [
        &b"-AAAAAAAA\n+BBBBBBBB\n"[..],
        b"+AAAA!AAA\n+BBBBBBBB\n",
        b"+AAAAAAAA\r\n",
        b"+partial",
    ] {
        let raw = [prefix.as_slice(), tail].concat();
        let plan = prepare_v1(&raw, prefix.len(), limits).unwrap();
        assert_eq!(plan.raw_end(), prefix.len(), "{tail:?}");
        assert_eq!(plan.encode().unwrap(), image, "{tail:?}");
    }
    assert!(encode_prefix_v1(b"-AAAAAAAA\n", 0).unwrap().is_none());
}

#[test]
fn snapshot_rejects_truncation_and_invalid_restarts() {
    let mut image = prepare_v1(b"+AAAAAAAA\n+////////\n", 0, SnapshotLimits::PORTABLE)
        .unwrap()
        .encode()
        .unwrap();
    for cut in 0..image.len() {
        assert!(decode_v1(&image[..cut], 20).is_err());
    }
    image[V1_COUNT_BYTES] = 1;
    assert!(decode_v1(&image, 20).is_err());
}

#[test]
fn record_limit_counts_duplicate_additions() {
    let raw = b"+AAAAAAAA\n+AAAAAAAA\n+BBBBBBBB\n";
    let plan = prepare_v1(
        raw,
        0,
        SnapshotLimits {
            max_records: 2,
            ..SnapshotLimits::PORTABLE
        },
    )
    .unwrap();
    assert_eq!(&raw[plan.raw_end()..], b"+BBBBBBBB\n");
    let image = plan.encode().unwrap();
    assert!(decode_v1(&image, 20).unwrap().keys().eq([*b"AAAAAAAA"]));
}

#[test]
fn cursor_and_members_are_independent() {
    let raw = b"+////////\n+AAAAAAAA\n+AAAAAAAA\n-BBBBBBBB\n";
    let limits = SnapshotLimits {
        max_records: usize::MAX,
        max_scratch_bytes: 24,
    };
    let plan = prepare_v1(raw, 30, limits).unwrap();
    assert_eq!(plan.raw_end(), 30);
    let len = plan.encoded_len();
    let image = plan.encode().unwrap();
    assert_eq!(len, image.len());
    for end in [0, 10, 29, 31] {
        assert!(matches!(
            decode_v1(&image, end),
            Err(SnapshotError::InvalidImage)
        ));
    }
    let view = decode_v1(&image, 30).unwrap();
    assert_eq!(view.member_count(), 2);
    assert!(view.contains(b"////////"));
    assert!(!view.contains(b"=AAAAAAA"));
    assert!(!view.contains(b"AAAAAAAB"));
    assert!(view.keys().eq([*b"AAAAAAAA", *b"////////"]));
    assert!(matches!(
        prepare_v1(raw, 31, limits),
        Err(SnapshotError::NoUsablePrefix)
    ));
    assert!(matches!(
        prepare_v1(
            raw,
            0,
            SnapshotLimits {
                max_scratch_bytes: 23,
                ..limits
            }
        ),
        Err(SnapshotError::ScratchBudgetExceeded)
    ));
}
