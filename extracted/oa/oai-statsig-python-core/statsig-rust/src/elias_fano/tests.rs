use crate::elias_fano::{
    BuildError, Builder, COUNT_BYTES,
    buckets::{Buckets, Partitioned},
    packed, sort,
};
use crate::hashing::IdListFingerprintWidth as Width;

fn validate_section(image: &[u8]) -> std::io::Result<packed::Ef> {
    Ok(packed::EfView::validate(image)?.layout)
}
#[test]
fn block_validation_matches_walk_for_single_bit_changes() {
    // Both counts use 128 buckets. The first run crosses the 36-bit
    // split, and the longer second run crosses a 48-bit chunk boundary.
    for (count, first_run) in [(65, 37), (112, 50)] {
        let words: Vec<_> = (0..first_run)
            .map(|i| (31 << 41) | i)
            .chain((0..count - first_run).map(|i| (32 << 41) | i))
            .map(u64::to_ne_bytes)
            .collect();
        let ef = packed::Ef::for_sorted_ranks(&words).unwrap().unwrap();
        let mut image = vec![0; ef.end];
        ef.pack(&words, &mut image);
        validate_section(&image).unwrap();

        // Keep the layout fixed. Include the restart directory, both
        // bit streams and their padding in the mutations.
        for bit in COUNT_BYTES * 8..image.len() * 8 {
            image[bit / 8] ^= 1 << (bit % 8);
            assert_eq!(
                validate_section(&image).is_ok(),
                ef.walk(&image, |_| true).is_ok(),
                "count {count}, bit {bit}"
            );
            image[bit / 8] ^= 1 << (bit % 8);
        }
    }
}

#[test]
fn partitioned_sort_matches_numeric_sort_with_skew_and_duplicates() {
    // Exercise one and two passes. Half the keys share a high digit,
    // while the others are spread across small bins.
    for count in [2048, 65_536] {
        let mut expected: Vec<_> = (0..count)
            .map(|i| {
                let hash = (i % 50_000u64) * 0x9e37_79b9_7f4b;
                hash & if i % 2 == 0 {
                    (1 << 38) - 1
                } else {
                    (1 << 48) - 1
                }
            })
            .collect();
        let mut words: Vec<_> = expected.iter().map(|r| r.to_ne_bytes()).collect();
        sort::sort_unique(&mut words, 32 << 20);
        expected.sort_unstable();
        expected.dedup();
        assert!(words.into_iter().map(u64::from_ne_bytes).eq(expected));
    }
}

#[test]
fn bulk_packing_matches_stream_across_empty_and_full_blocks() {
    // 497 ranks use 39 low bits. Leave gaps before, between and after
    // the occupied blocks. Set the top low bits to exercise byte carries.
    let mut ranks: Vec<u64> = (0..17).map(|i| (33 << 39) - 17 + i).collect();
    ranks.extend((0..480).map(|i| (257 << 39) - 481 + i));
    let mut words: Vec<_> = ranks.iter().map(|r| r.to_ne_bytes()).collect();
    let ef = packed::Ef::for_sorted_ranks(&words).unwrap().unwrap();
    let mut bulk = vec![0; ef.end];
    ef.pack(&words, &mut bulk);
    let mut streamed = vec![0; ef.end];
    // The width-parameterized writer also emits the same bytes at a nonzero offset.
    let as_keys = || {
        ranks.iter().map(|r| {
            let mut key = [0; 18];
            key[..6].copy_from_slice(&r.to_be_bytes()[2..]);
            key
        })
    };
    let (generic, bytes) = packed::Ef::from_sorted(Width::Bits48, ranks.len(), as_keys()).unwrap();
    assert_eq!(generic.encoded_section(&bytes).unwrap(), bulk);
    assert!(generic.keys(&bytes).eq(as_keys()));

    let mut writer = ef.stream(&mut streamed);
    for rank in ranks {
        assert!(writer.push(rank));
    }
    assert!(writer.finish());
    assert_eq!(bulk, streamed);

    // The dense block straddles the first density check. Its 481st
    // member would exceed 512 bits including the 32 separators.
    words.push(((257u64 << 39) - 1).to_ne_bytes());
    assert!(packed::Ef::for_sorted_ranks(&words).unwrap().is_none());
}

#[test]
fn walk_crosses_unaligned_restarts_dense_runs_and_empty_blocks() {
    // 100 members use 41 low bits. The second block starts at bit 33
    // and ends with 98 members in bucket 63. The third block is empty.
    let mut ranks = vec![0u64];
    ranks.extend((0..98).map(|low| (63 << 41) | low));
    ranks.push((1 << 48) - 1);
    let words: Vec<_> = ranks.iter().map(|rank| rank.to_ne_bytes()).collect();
    let ef = packed::Ef::for_sorted_ranks(&words).unwrap().unwrap();
    let mut image = vec![0; ef.end];
    ef.pack(&words, &mut image);
    // 128 separators + 100 members use four bits in the last byte.
    image[ef.end - 9] |= 0xf0;
    image[ef.end - 8..].fill(0xff);
    let mut seen = Vec::new();
    let completed = ef
        .walk(&image, |rank| {
            seen.push(rank);
            true
        })
        .unwrap();
    assert!(completed);
    assert_eq!(seen, ranks);
    assert!(packed::EfView::validate(&image).unwrap().ranks().eq(ranks));
}

#[test]
fn walk_checks_order_across_words_and_allows_stopping_before_corruption() {
    let mut words: Vec<_> = (0..64u64).map(u64::to_ne_bytes).collect();
    words.push(63u64.to_ne_bytes());
    let ef = packed::Ef::layout(words.len(), COUNT_BYTES).unwrap();
    let mut image = vec![0; ef.end];
    ef.pack(&words, &mut image);
    assert!(validate_section(&image).is_err());
    assert!(!ef.walk(&image, |rank| rank < 63).unwrap());
}

#[test]
fn lookup_matches_sorted_ranks_across_word_and_bucket_boundaries() {
    // The first separator is at bit 63. The next restart is unaligned,
    // and its first bucket spans several words. Leave the final bucket empty.
    let mut ranks = Vec::new();
    for (bucket, count) in [(0, 63), (1, 1), (3, 2), (32, 130), (35, 7), (63, 8)] {
        ranks.extend((0..count).map(|i| (bucket << 40) | (2 * i + bucket)));
    }
    let words: Vec<_> = ranks.iter().copied().map(u64::to_ne_bytes).collect();
    let ef = packed::Ef::for_sorted_ranks(&words).unwrap().unwrap();
    let mut image = vec![0; ef.end];
    ef.pack(&words, &mut image);
    for bucket in 0..256 {
        for low in 0..300 {
            let rank = (bucket << 40) | low;
            assert_eq!(
                ef.contains(&image, rank),
                ranks.binary_search(&rank).is_ok()
            );
        }
    }
}

#[test]
fn lookup_reads_two_unaligned_28_bit_lows_from_one_word() {
    let count = (1 << 19) + 1;
    let ef = packed::Ef::layout(count, COUNT_BYTES).unwrap();
    let mut image = vec![0; ef.end];
    let mut writer = ef.stream(&mut image);
    for bucket in 0..(count - 4) as u64 {
        assert!(writer.push(bucket << 28));
    }
    let last = (1 << 48) - 1;
    // Four members make this a 36-bit block, so validation also tests
    // the full-width comparison of the two unaligned lows.
    assert!(writer.push(last - (2 << 28)));
    assert!(writer.push(last - (1 << 28)));
    assert!(writer.push(last - 2));
    assert!(writer.push(last));
    assert!(writer.finish());
    let ef = validate_section(&image).unwrap();
    assert!(ef.contains(&image, last - 2));
    assert!(!ef.contains(&image, last - 1));
    assert!(ef.contains(&image, last));
}

#[test]
fn scratch_includes_narrow_offsets_and_duplicates() {
    let count = 200_000;
    let ranks = (0..count).map(|i| ((i % 1000) as u64) << 38);
    let budget = count * 4 + Buckets::INDEX_BYTES;
    assert!(matches!(
        Builder::new(budget - 1).prepare(ranks.clone(), count),
        Err(BuildError::ScratchBudgetExceeded)
    ));
    let mut expected = None;
    for limit in [budget, 16 * count] {
        let set = Builder::new(limit).prepare(ranks.clone(), count).unwrap();
        assert_eq!(set.input_count, count);
        let mut dst = vec![0; set.encoded_len()];
        set.encode_into_zeroed(&mut dst).unwrap();
        let view = packed::EfView::validate(&dst).unwrap();
        assert!(view.ranks().eq((0..1000).map(|i| i << 38)));
        if let Some(prev) = expected {
            assert_eq!(dst, prev);
        }
        expected = Some(dst);
    }
    let dense = Builder::new(budget)
        .prepare((0..count).map(|i| (i % 481) as u64), count)
        .unwrap();
    let mut dst = vec![0; dense.encoded_len()];
    assert_eq!(
        dense.encode_into_zeroed(&mut dst),
        Err(BuildError::TooDense)
    );
}

#[test]
fn partition_scratch_includes_the_directory_and_both_sort_buffers() {
    // Two distinct ranks per bin, each repeated 1,025 times.
    let count = 2048 * 1025;
    let ranks = (0..2048u64).rev().map(|i| i << 37).cycle().take(count);
    let storage = 5 * count + 1025 * size_of::<usize>();
    let buffer = (count / 1024) * size_of::<u64>();
    let prepare = |budget| Partitioned::prepare(ranks.clone(), count, budget, count).unwrap();

    assert!(prepare(storage + buffer).is_none());
    let (_, bins) = prepare(storage + 2 * buffer).unwrap();
    assert!(bins.unique().eq((0..2048u64).map(|i| i << 37)));
}
