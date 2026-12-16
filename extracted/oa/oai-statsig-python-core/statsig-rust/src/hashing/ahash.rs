use ahash::RandomState;
pub use fixed::hash_one;

mod fixed;

lazy_static::lazy_static! {
    /// Upstream builder for callers that need a RandomState. Its output can
    /// change with the dependency version. Use [hash_one] for persisted keys.
    pub static ref HASHER: RandomState = RandomState::with_seeds(420, 42, 24, 4);
}

const INLINE_U64_HASH_CAPACITY: usize = 16;

/// Hashes the string including Rust's string terminator.
#[must_use]
#[inline]
pub fn ahash_str(input: &str) -> u64 {
    hash_one(input)
}

#[inline]
pub fn hash_u64_slice(values: &[u64]) -> u64 {
    hash_one(values)
}

pub fn hash_unordered(mut values: Vec<u64>) -> u64 {
    values.sort_unstable();
    hash_u64_slice(&values)
}

pub struct U64HashBuilder {
    inline: [u64; INLINE_U64_HASH_CAPACITY],
    len: usize,
    overflow: Option<Vec<u64>>,
}

impl Default for U64HashBuilder {
    fn default() -> Self {
        Self::new()
    }
}

impl U64HashBuilder {
    pub fn new() -> Self {
        Self::with_capacity(INLINE_U64_HASH_CAPACITY)
    }

    pub fn with_capacity(capacity: usize) -> Self {
        let overflow = if capacity > INLINE_U64_HASH_CAPACITY {
            Some(Vec::with_capacity(capacity))
        } else {
            None
        };

        Self {
            inline: [0; INLINE_U64_HASH_CAPACITY],
            len: 0,
            overflow,
        }
    }

    pub fn push(&mut self, value: u64) {
        if let Some(values) = &mut self.overflow {
            values.push(value);
            return;
        }

        if self.len < INLINE_U64_HASH_CAPACITY {
            self.inline[self.len] = value;
            self.len += 1;
            return;
        }

        let mut values = Vec::with_capacity(self.len + 1);
        values.extend_from_slice(&self.inline[..self.len]);
        values.push(value);
        self.overflow = Some(values);
    }

    pub fn finish(self) -> u64 {
        match self.overflow {
            Some(values) => hash_u64_slice(&values),
            None => hash_u64_slice(&self.inline[..self.len]),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Freeze the old writer's output for every block boundary, including
    // overlapping tails, tagged evaluator keys and the final native u64 slice.
    #[cfg(target_endian = "little")]
    #[test]
    fn matches_ahash_0_8_12() {
        let text = "statsig-exact-case-target-v1/0123456789".repeat(4);
        let mut hashes = vec![hash_one((1_u8, 2_u16, -3_i32, 4_u64, -5_i128))];
        for end in 0..=text.len() {
            let key = &text[..end];
            hashes.extend([
                hash_one(key.as_bytes()),
                ahash_str(key),
                hash_one(("statsig-exact-case-target-v1", key.as_bytes())),
            ]);
        }
        let expected = if cfg!(all(
            any(target_arch = "x86", target_arch = "x86_64"),
            target_feature = "aes",
            not(miri)
        )) {
            if cfg!(target_feature = "ssse3") {
                0x00b6_23e3_7bb9_6caa
            } else {
                0x0ea6_703f_5719_d407
            }
        } else if cfg!(any(
            target_arch = "x86_64",
            target_arch = "aarch64",
            target_arch = "mips64",
            target_arch = "powerpc64"
        )) {
            0xca60_1aba_53bf_e709
        } else {
            0xfb8e_bbed_2fc0_7c3b
        };
        assert_eq!(hash_u64_slice(&hashes), expected);
    }

    #[test]
    fn u64_hash_builder_matches_vec_hash() {
        for len in [
            0,
            1,
            3,
            INLINE_U64_HASH_CAPACITY,
            INLINE_U64_HASH_CAPACITY + 1,
        ] {
            let values = (0..len).map(|value| value as u64 * 17).collect::<Vec<_>>();
            let expected = hash_one(&values);
            for mut builder in [U64HashBuilder::new(), U64HashBuilder::with_capacity(len)] {
                for &value in &values {
                    builder.push(value);
                }
                assert_eq!(builder.finish(), expected);
            }
        }
    }

    #[test]
    fn hash_unordered_ignores_input_order() {
        assert_eq!(hash_unordered(vec![1, 2, 3]), hash_unordered(vec![3, 1, 2]));
        assert_ne!(hash_unordered(vec![1, 2, 3]), hash_unordered(vec![1, 2, 4]));
    }
}
