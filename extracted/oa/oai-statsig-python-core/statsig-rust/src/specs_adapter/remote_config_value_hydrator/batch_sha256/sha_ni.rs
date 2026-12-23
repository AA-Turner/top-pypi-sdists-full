//! Interleave four independent SHA-256 streams up to the shortest body's
//! last full block. tape-sha256 0.2.2 serializes SHA-NI batches when the
//! padded block counts differ, which is common for remote values.
use std::arch::x86_64::*;

use sha2::{
    block_api::compress256,
    digest::{block_buffer::EagerBuffer, consts::U64},
};

#[derive(Clone, Copy)]
pub(super) struct ShaNi(());

impl ShaNi {
    pub(super) fn detect() -> Option<Self> {
        (is_x86_feature_detected!("sha")
            && is_x86_feature_detected!("ssse3")
            && is_x86_feature_detected!("sse4.1"))
        .then_some(Self(()))
    }

    pub(super) fn hash(self, inputs: [&[u8]; 4]) -> [[u8; 32]; 4] {
        let blocks = inputs.map(|input| input.as_chunks::<64>().0);
        let common = blocks.iter().map(|b| b.len()).min().unwrap();
        // SAFETY: Only detect() constructs ShaNi, after checking every target feature.
        let states = unsafe { compress_four(blocks, common) };
        std::array::from_fn(|i| {
            let mut state = states[i];
            let (tail, rest) = inputs[i][common * 64..].as_chunks::<64>();
            compress256(&mut state, tail);
            // SHA-256 padding encodes the length of the entire original message.
            EagerBuffer::<U64>::new(rest).len64_padding_be(inputs[i].len() as u64 * 8, |block| {
                compress256(&mut state, &[block.0])
            });
            state
                .map(u32::to_be_bytes)
                .as_flattened()
                .try_into()
                .unwrap()
        })
    }
}

// Initial state and round constants from FIPS 180-4, sections 5.3.3 and 4.2.2.
const IV: [u32; 8] = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
];
const K: [[u32; 4]; 16] = [
    [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5],
    [0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5],
    [0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3],
    [0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174],
    [0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc],
    [0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da],
    [0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7],
    [0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967],
    [0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13],
    [0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85],
    [0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3],
    [0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070],
    [0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5],
    [0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3],
    [0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208],
    [0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2],
];

#[target_feature(enable = "sha,ssse3,sse4.1")]
fn compress_four(blocks: [&[[u8; 64]]; 4], common: usize) -> [[u32; 8]; 4] {
    // SHA256RNDS2 stores the working words as ABEF and CDGH, high to low.
    let [a, b, c, d, e, f, g, h] = IV.map(|v| v as i32);
    let mut abef = [_mm_set_epi32(a, b, e, f); 4];
    let mut cdgh = [_mm_set_epi32(c, d, g, h); 4];
    for block in 0..common {
        let saved = (abef, cdgh);
        let mut schedule = [[_mm_setzero_si128(); 4]; 4];
        for (stream, words) in blocks.iter().zip(&mut schedule) {
            let bytes = stream[block].as_chunks::<4>().0;
            for (dst, chunk) in words.iter_mut().zip(bytes.as_chunks::<4>().0) {
                let [a, b, c, d] = chunk.map(i32::from_be_bytes);
                *dst = _mm_setr_epi32(a, b, c, d);
            }
        }
        // Interleave four rounds at a time across independent streams.
        let mut rounds = |round: usize| {
            let [a, b, c, d] = K[round].map(|v| v as i32);
            let k = _mm_setr_epi32(a, b, c, d);
            for lane in 0..4 {
                // Advance each message's 16-word schedule by four words.
                let [w0, w1, w2, w3] = schedule[lane];
                let wk = _mm_add_epi32(w0, k);
                cdgh[lane] = _mm_sha256rnds2_epu32(cdgh[lane], abef[lane], wk);
                if round < 12 {
                    let next =
                        _mm_add_epi32(_mm_sha256msg1_epu32(w0, w1), _mm_alignr_epi8::<4>(w3, w2));
                    schedule[lane] = [w1, w2, w3, _mm_sha256msg2_epu32(next, w3)];
                } else {
                    schedule[lane] = [w1, w2, w3, w0];
                }
                abef[lane] =
                    _mm_sha256rnds2_epu32(abef[lane], cdgh[lane], _mm_shuffle_epi32::<0x0e>(wk));
            }
        };
        // Keep schedule indices constant so LLVM can overlap SHA instructions.
        rounds(0);
        rounds(1);
        rounds(2);
        rounds(3);
        rounds(4);
        rounds(5);
        rounds(6);
        rounds(7);
        rounds(8);
        rounds(9);
        rounds(10);
        rounds(11);
        rounds(12);
        rounds(13);
        rounds(14);
        rounds(15);
        for lane in 0..4 {
            abef[lane] = _mm_add_epi32(abef[lane], saved.0[lane]);
            cdgh[lane] = _mm_add_epi32(cdgh[lane], saved.1[lane]);
        }
    }
    std::array::from_fn(|i| {
        let (x, y) = (abef[i], cdgh[i]);
        [
            _mm_extract_epi32::<3>(x),
            _mm_extract_epi32::<2>(x),
            _mm_extract_epi32::<3>(y),
            _mm_extract_epi32::<2>(y),
            _mm_extract_epi32::<1>(x),
            _mm_extract_epi32::<0>(x),
            _mm_extract_epi32::<1>(y),
            _mm_extract_epi32::<0>(y),
        ]
        .map(|word| word as u32)
    })
}
