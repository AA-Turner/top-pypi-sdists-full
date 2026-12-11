//! A fast, deterministic hasher (FNV-1a) for the crate's internal maps that key
//! on short strings or chars: the tokenizer operator/escape tables, the parser
//! binding-power table, and the variable-environment [`crate::frame::Frame`].
//!
//! The std default hasher (SipHash) is keyed and DoS-resistant, which is wasted
//! cost on these tiny, fixed-or-near-fixed keys. FNV is a drop-in `BuildHasher`,
//! so map *semantics* are unchanged — only the hash function differs. Iteration
//! order of these maps is never observable in JSONata output (JSON objects use
//! the order-preserving `IndexMap` in `value`/`json`, not these maps).

use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hasher};

const FNV_OFFSET: u64 = 0xcbf2_9ce4_8422_2325;
const FNV_PRIME: u64 = 0x0000_0100_0000_01B3;

/// FNV-1a 64-bit hasher.
pub struct FnvHasher(u64);

impl Default for FnvHasher {
    #[inline]
    fn default() -> Self {
        FnvHasher(FNV_OFFSET)
    }
}

impl Hasher for FnvHasher {
    #[inline]
    fn finish(&self) -> u64 {
        self.0
    }

    #[inline]
    fn write(&mut self, bytes: &[u8]) {
        let mut h = self.0;
        for &b in bytes {
            h ^= b as u64;
            h = h.wrapping_mul(FNV_PRIME);
        }
        self.0 = h;
    }
}

pub type FnvBuildHasher = BuildHasherDefault<FnvHasher>;

/// A `HashMap` using the FNV hasher. Same API and semantics as `std`'s
/// `HashMap`; construct with `FastMap::default()`.
pub type FastMap<K, V> = HashMap<K, V, FnvBuildHasher>;
