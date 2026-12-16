//! x86 AES format. All intrinsics below are gated by this module's target
//! features. All bit casts are by value between equally sized types for which
//! every bit pattern is valid.
use super::{KEYS, short};
#[cfg(target_arch = "x86")]
use std::arch::x86::*;
#[cfg(target_arch = "x86_64")]
use std::arch::x86_64::*;
use std::mem::transmute;

type Block = __m128i;

const fn pair(lo: u64, hi: u64) -> Block {
    unsafe { transmute([lo, hi]) }
}

const KEY: Block = pair(KEYS[0] ^ KEYS[2], KEYS[1] ^ KEYS[3]);

#[inline]
fn add_shuffled(sum: Block, input: Block) -> Block {
    #[cfg(target_feature = "ssse3")]
    let permuted = unsafe {
        _mm_shuffle_epi8(
            sum,
            transmute::<u128, Block>(0x020a0700_0c01030e_050f0d08_06090b04),
        )
    };
    #[cfg(not(target_feature = "ssse3"))]
    let permuted = unsafe {
        // Reverse all 16 bytes by swapping bytes in each word, then reversing the words.
        let swapped = _mm_or_si128(_mm_slli_epi16::<8>(sum), _mm_srli_epi16::<8>(sum));
        let mut words: [u16; 8] = transmute(swapped);
        words.reverse();
        transmute::<[u16; 8], Block>(words)
    };
    unsafe { _mm_add_epi64(permuted, input) }
}

pub(super) struct FixedHasher {
    state: Block,
    sum: Block,
}

impl FixedHasher {
    #[inline]
    pub(super) fn new() -> Self {
        Self {
            state: pair(KEYS[0], KEYS[1]),
            sum: pair(KEYS[2], KEYS[3]),
        }
    }

    #[inline]
    fn mix(&mut self, input: Block) {
        self.state = unsafe { _mm_aesdec_si128(self.state, input) };
        self.sum = add_shuffled(self.sum, input);
    }

    #[inline]
    pub(super) fn length(&mut self, n: usize) {
        self.word(n as u64);
    }

    #[inline]
    pub(super) fn word(&mut self, value: u64) {
        self.mix(pair(value, 0));
    }

    #[inline]
    pub(super) fn wide(&mut self, value: u128) {
        self.mix(unsafe { transmute::<u128, Block>(value) });
    }

    #[inline]
    pub(super) fn bytes(&mut self, data: &[u8]) {
        let len = data.len();
        self.state = unsafe { _mm_add_epi64(self.state, pair(len as u64, 0)) };
        match len {
            0..=16 => {
                let [lo, hi] = short(data);
                self.mix(pair(lo, hi));
            }
            17..=32 => self.ends::<16>(data),
            33..=64 => self.ends::<32>(data),
            _ => self.bulk(data),
        }
    }

    #[inline]
    fn ends<const N: usize>(&mut self, data: &[u8]) {
        for part in [
            data.first_chunk::<N>().unwrap(),
            data.last_chunk::<N>().unwrap(),
        ] {
            for block in part.as_chunks::<16>().0 {
                self.mix(unsafe { transmute::<[u8; 16], Block>(*block) });
            }
        }
    }

    // Seed four AES lanes and two alternating sums from the last 64 bytes.
    // A prefix block is included whenever its end precedes the end of data.
    #[inline]
    fn bulk(&mut self, data: &[u8]) {
        let tail: [Block; 4] = unsafe { transmute(*data.last_chunk::<64>().unwrap()) };
        let (mut lanes, mut sums) = unsafe {
            let inv_key = _mm_xor_si128(KEY, _mm_set1_epi32(-1));
            (
                [
                    _mm_aesenc_si128(KEY, tail[0]),
                    _mm_aesdec_si128(KEY, tail[1]),
                    _mm_aesenc_si128(KEY, tail[2]),
                    _mm_aesdec_si128(KEY, tail[3]),
                ],
                [
                    add_shuffled(_mm_add_epi64(KEY, tail[0]), tail[2]),
                    add_shuffled(_mm_add_epi64(inv_key, tail[1]), tail[3]),
                ],
            )
        };
        for chunk in data[..data.len() - 1].as_chunks::<64>().0 {
            let inputs: [Block; 4] = unsafe { transmute(*chunk) };
            for i in 0..4 {
                lanes[i] = unsafe { _mm_aesdec_si128(lanes[i], inputs[i]) };
                sums[i % 2] = add_shuffled(sums[i % 2], inputs[i]);
            }
        }
        for block in lanes {
            self.mix(block);
        }
        for block in sums {
            self.mix(block);
        }
    }

    #[inline]
    pub(super) fn finalize(&self) -> u64 {
        unsafe {
            let combined = _mm_aesenc_si128(self.sum, self.state);
            let hash = _mm_aesdec_si128(_mm_aesdec_si128(combined, KEY), combined);
            transmute::<Block, [u64; 2]>(hash)[0]
        }
    }
}
