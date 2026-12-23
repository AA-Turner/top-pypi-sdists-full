pub use ahash::*;
pub use djb2::*;
pub use hash_util::*;
pub use id_list_fingerprint_width::IdListFingerprintWidth;

pub mod ahash;
mod djb2;
mod hash_util;
mod id_list_fingerprint_width;
mod memo_sha_256;

pub(crate) fn lowercase_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut result = String::with_capacity(bytes.len() * 2);
    for byte in bytes {
        result.push(HEX[(byte >> 4) as usize] as char);
        result.push(HEX[(byte & 0x0f) as usize] as char);
    }
    result
}
