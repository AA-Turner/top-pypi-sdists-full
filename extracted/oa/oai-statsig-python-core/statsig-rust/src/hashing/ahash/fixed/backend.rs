use super::{KEYS, short};

const MULTIPLIER: u64 = 6_364_136_223_846_793_005;

// Match 0.8.12's build script. Its "riscv64gc" check never matched Rust's "riscv64".
const FOLDED: bool = cfg!(any(
    target_arch = "x86_64",
    target_arch = "aarch64",
    target_arch = "mips64",
    target_arch = "powerpc64",
    target_arch = "s390x",
));

#[inline]
const fn fold(a: u64, b: u64) -> u64 {
    if FOLDED {
        let p = (a as u128) * (b as u128);
        p as u64 ^ (p >> 64) as u64
    } else {
        a.wrapping_mul(b.swap_bytes()) ^ a.swap_bytes().wrapping_mul(!b).swap_bytes()
    }
}

pub(super) struct FixedHasher(u64);

// Rust hashes slices by writing the element count first. Precompute that
// transition for short keys so the payload needn't wait on a wide multiply.
const PREFIX: [u64; 64] = {
    let mut table = [0; 64];
    let mut i = 0;
    while i < table.len() {
        table[i] = fold(KEYS[1] ^ i as u64, MULTIPLIER);
        i += 1;
    }
    table
};

impl FixedHasher {
    #[inline]
    pub(super) fn new() -> Self {
        Self(KEYS[1])
    }

    #[inline]
    pub(super) fn length(&mut self, n: usize) {
        if self.0 == KEYS[1] && n < PREFIX.len() {
            self.0 = PREFIX[n];
        } else {
            self.word(n as u64);
        }
    }

    #[inline]
    pub(super) fn word(&mut self, x: u64) {
        self.0 = fold(self.0 ^ x, MULTIPLIER);
    }

    #[inline]
    fn mix(&mut self, [a, b]: [u64; 2]) {
        let block = fold(a ^ KEYS[2], b ^ KEYS[3]);
        self.0 = (self.0.wrapping_add(KEYS[0]) ^ block).rotate_left(23);
    }

    #[inline]
    pub(super) fn wide(&mut self, x: u128) {
        self.mix(short(&x.to_ne_bytes()));
    }

    #[inline]
    pub(super) fn bytes(&mut self, data: &[u8]) {
        self.0 = self
            .0
            .wrapping_add(data.len() as u64)
            .wrapping_mul(MULTIPLIER);
        if data.len() <= 16 {
            return self.mix(short(data));
        }

        // Mix the tail first, then every full block ending strictly before
        // the end of the input. A 17–32 byte key needs just the head and tail.
        self.mix(short(data.last_chunk::<16>().unwrap()));
        if data.len() <= 32 {
            self.mix(short(data.first_chunk::<16>().unwrap()));
        } else {
            for block in data[..data.len() - 1].chunks_exact(16) {
                self.mix(short(block));
            }
        }
    }

    #[inline]
    pub(super) fn finalize(&self) -> u64 {
        fold(self.0, KEYS[0]).rotate_left(self.0 as u32)
    }
}
