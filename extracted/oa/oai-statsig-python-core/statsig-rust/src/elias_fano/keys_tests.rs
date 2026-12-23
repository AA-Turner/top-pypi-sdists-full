use super::{BOUNDS_BYTES, Ef, PREFIX_BYTES, Width, prefix};

impl Ef {
    fn contains_key(self, image: &[u8], key: &[u8]) -> bool {
        self.contains_parts(image, prefix(key), &key[PREFIX_BYTES..])
    }
}

#[test]
fn dense_ties_preserve_each_width_through_lookup_and_compaction() {
    assert!(Width::ALL.iter().map(|w| w.bytes()).eq([6, 8, 16, 18]));
    for &width in Width::ALL {
        let bytes = width.bytes();
        // Long runs of tied prefixes separated by long runs of empty buckets.
        let keys: Vec<_> = [0, 0x80, 0xff]
            .into_iter()
            .flat_map(|byte| {
                (0..2048u16).map(move |i| {
                    let mut key = [0; 18];
                    key[..bytes - 2].fill(byte);
                    key[bytes - 2..bytes].copy_from_slice(&(2 * i).to_be_bytes());
                    key
                })
            })
            .collect();
        let (ef, image) = Ef::from_sorted(width, keys.len(), keys.iter().copied()).unwrap();
        assert_eq!(ef.key_bytes(), width.bytes());
        assert!(ef.encoded_section(&image).is_none());
        assert_eq!(ef.count, keys.len());
        assert!(ef.end < bytes * keys.len());
        assert!(ef.keys(&image).eq(keys.iter().copied()));
        assert!(
            ef.keys(&image)
                .step_by(97)
                .eq(keys.iter().copied().step_by(97))
        );
        for mut key in keys {
            assert!(ef.contains_key(&image, &key[..bytes]));
            key[bytes - 1] |= 1;
            assert!(!ef.contains_key(&image, &key[..bytes]));
        }
        assert!(!ef.contains_key(&image, &[0x40; 18][..bytes]));
    }
}

#[test]
fn exact_members_can_differ_in_any_single_bit() {
    let mut keys = vec![[0; 18], [255; 18]];
    for bit in 0..144 {
        let mut key = [0; 18];
        key[bit / 8] |= 1 << (bit % 8);
        keys.push(key);
    }
    keys.sort_unstable();
    let (ef, image) = Ef::from_sorted(Width::Bits144, keys.len(), keys.iter().copied()).unwrap();
    assert!(ef.keys(&image).eq(keys.iter().copied()));
    for key in keys {
        assert!(ef.contains_key(&image, &key));
    }
    for bit in 0..144 {
        let mut miss = [255; 18];
        miss[bit / 8] ^= 1 << (bit % 8);
        assert!(!ef.contains_key(&image, &miss));
    }
}

#[test]
fn empty_and_singleton_sets_and_invalid_inputs() {
    let (empty, image) = Ef::from_sorted(Width::Bits144, 0, []).unwrap();
    assert_eq!(empty.count, 0);
    assert_eq!(empty.keys(&image).next(), None);
    assert!(!empty.contains_key(&image, &[0; 18]));

    let key = [255; 18];
    let (ef, image) = Ef::from_sorted(Width::Bits128, 1, [key]).unwrap();
    assert!(ef.contains_key(&image, &key[..16]));
    let mut padded = key;
    padded[16..].fill(0);
    assert!(ef.keys(&image).eq([padded]));
    assert!(Ef::from_sorted(Width::Bits128, 2, [padded, key]).is_err());
    assert!(Ef::from_sorted(Width::Bits144, 2, [key, padded]).is_err());
    assert!(Ef::from_sorted(Width::Bits128, usize::MAX, []).is_err());
    let uncounted = || {
        std::iter::from_fn({
            let mut one = Some(key);
            move || one.take()
        })
    };
    for count in [0, 2] {
        assert!(Ef::from_sorted(Width::Bits144, count, uncounted()).is_err());
    }
}

#[test]
fn adjacent_blocks_switch_at_the_legacy_scan_bound() {
    // 1,922 members use 2,048 buckets. Alternate ordinary and dense blocks.
    let mut keys = Vec::new();
    for block in 0..4u16 {
        for i in 0..480 + block % 2 {
            let mut key = [0; 18];
            let bucket = block * 32 + i / 16;
            key[..2].copy_from_slice(&(bucket << 5).to_be_bytes());
            key[17] = (i % 16) as u8;
            keys.push(key);
        }
    }
    let (ef, image) = Ef::from_sorted(Width::Bits144, keys.len(), keys.iter().copied()).unwrap();
    assert_eq!(ef.end - ef.tail_start() - 12 * ef.count, 2 * BOUNDS_BYTES);
    for mut key in keys {
        assert!(ef.contains_key(&image, &key));
        key[17] = 16;
        assert!(!ef.contains_key(&image, &key));
    }
}
