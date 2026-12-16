//! Persisted SDK keys use the stable-Rust ahash 0.8.12 format. Keep target
//! selection at compile time. Readers and writers must use matching profiles.
use std::hash::{Hash, Hasher};

#[cfg_attr(
    all(
        any(target_arch = "x86", target_arch = "x86_64"),
        target_feature = "aes",
        not(miri)
    ),
    path = "fixed/aes.rs"
)]
mod backend;
use backend::FixedHasher;

// RandomState::with_seeds(420, 42, 24, 4) xors the seeds with these digits of pi.
const KEYS: [u64; 4] = [
    0x4528_21e6_38d0_1377 ^ 420,
    0xbe54_66cf_34e9_0c6c ^ 42,
    0xc0ac_29b7_c97c_50dd ^ 24,
    0x3f84_d5b5_b547_0917 ^ 4,
];

/// Fixed, non-cryptographic hash shared by the mmap reader and writer.
#[inline]
pub fn hash_one<T: Hash>(value: T) -> u64 {
    let mut h = FixedHasher::new();
    value.hash(&mut h);
    h.finish()
}

// The two native-endian words can overlap. Zero extension happens before mixing.
#[inline]
fn short(data: &[u8]) -> [u64; 2] {
    match data.len() {
        9.. => [
            u64::from_ne_bytes(*data.first_chunk().unwrap()),
            u64::from_ne_bytes(*data.last_chunk().unwrap()),
        ],
        4..=8 => [
            u32::from_ne_bytes(*data.first_chunk().unwrap()) as u64,
            u32::from_ne_bytes(*data.last_chunk().unwrap()) as u64,
        ],
        2..=3 => [
            u16::from_ne_bytes(*data.first_chunk().unwrap()) as u64,
            data[data.len() - 1] as u64,
        ],
        1 => [data[0] as u64; 2],
        0 => [0; 2],
    }
}

impl Hasher for FixedHasher {
    #[inline]
    fn write(&mut self, data: &[u8]) {
        self.bytes(data)
    }
    #[inline]
    fn write_u8(&mut self, x: u8) {
        self.word(x.into())
    }
    #[inline]
    fn write_u16(&mut self, x: u16) {
        self.word(x.into())
    }
    #[inline]
    fn write_u32(&mut self, x: u32) {
        self.word(x.into())
    }
    #[inline]
    fn write_u64(&mut self, x: u64) {
        self.word(x)
    }
    #[inline]
    fn write_usize(&mut self, x: usize) {
        self.length(x)
    }
    #[inline]
    fn write_u128(&mut self, x: u128) {
        self.wide(x)
    }
    #[inline]
    fn finish(&self) -> u64 {
        self.finalize()
    }
}
