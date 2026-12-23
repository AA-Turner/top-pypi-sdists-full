use openssl::hash::{DigestBytes, MessageDigest, hash};
use sha2::{Digest, Sha256};

pub(super) fn cpu_supported() -> bool {
    eligible_cpu(
        is_x86_feature_detected!("sha"),
        is_x86_feature_detected!("avx2"),
        is_x86_feature_detected!("bmi1"),
        is_x86_feature_detected!("bmi2"),
    )
}

fn eligible_cpu(sha: bool, avx2: bool, bmi1: bool, bmi2: bool) -> bool {
    !sha && avx2 && bmi1 && bmi2
}

pub(super) fn digest(bytes: &[u8]) -> [u8; 32] {
    digest_or_fallback(bytes, hash(MessageDigest::sha256(), bytes).ok())
}

fn digest_or_fallback(bytes: &[u8], result: Option<DigestBytes>) -> [u8; 32] {
    result
        .and_then(|digest| digest.as_ref().try_into().ok())
        .unwrap_or_else(|| Sha256::digest(bytes).into())
}

#[cfg(test)]
#[path = "__tests__/openssl_sha256_tests.rs"]
mod tests;
