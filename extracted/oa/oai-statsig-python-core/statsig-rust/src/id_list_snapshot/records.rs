//! Canonical ID-list keys and addition records.
use super::RECORD_BYTES;
const ABC: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
const INVALID_DIGIT: u32 = 1 << 31;

// Pre-shift each Base64 digit for its position in a 24-bit half of the key.
static DIGITS: [[u32; 256]; 4] = {
    let mut table = [[INVALID_DIGIT; 256]; 4];
    let mut pos = 0;
    while pos < table.len() {
        let mut digit = 0;
        while digit < ABC.len() {
            table[pos][ABC[digit] as usize] = (digit as u32) << (18 - 6 * pos);
            digit += 1;
        }
        pos += 1;
    }
    table
};

#[inline]
pub fn decode(raw: &[u8; 8]) -> Option<u64> {
    let half = |offset: usize| {
        DIGITS[0][raw[offset] as usize]
            | DIGITS[1][raw[offset + 1] as usize]
            | DIGITS[2][raw[offset + 2] as usize]
            | DIGITS[3][raw[offset + 3] as usize]
    };
    let high = half(0);
    let low = half(4);
    ((high | low) & INVALID_DIGIT == 0).then_some(((high as u64) << 24) | low as u64)
}

pub fn encode(value: u64) -> [u8; 8] {
    std::array::from_fn(|c| ABC[((value >> (42 - 6 * c)) & 63) as usize])
}

pub(crate) fn additions(raw: &[u8]) -> impl Iterator<Item = u64> + Clone + '_ {
    raw.chunks_exact(RECORD_BYTES)
        .map_while(|record| {
            let [b'+', key @ .., b'\n'] = record else {
                return None;
            };
            decode(key.try_into().unwrap())
        })
        .fuse()
}
