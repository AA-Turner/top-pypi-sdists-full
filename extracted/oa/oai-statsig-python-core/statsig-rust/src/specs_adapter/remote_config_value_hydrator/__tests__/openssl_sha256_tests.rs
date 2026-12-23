use super::*;

#[test]
fn only_selects_avx2_bmi_without_sha_extensions() {
    assert!(eligible_cpu(false, true, true, true));
    assert!(!eligible_cpu(true, true, true, true));
    assert!(!eligible_cpu(false, false, true, true));
    assert!(!eligible_cpu(false, true, false, true));
    assert!(!eligible_cpu(false, true, true, false));
}

#[test]
fn openssl_matches_sha2_across_padding_boundaries() {
    for len in [0, 1, 55, 56, 63, 64, 65, 1024 * 1024] {
        let bytes = vec![0xa5; len];
        let expected = Sha256::digest(&bytes);
        let evp = hash(MessageDigest::sha256(), &bytes).unwrap();
        assert_eq!(evp.as_ref(), &expected[..]);
        assert_eq!(digest(&bytes), expected[..]);
    }
}

#[test]
fn failed_or_wrong_length_digest_falls_back_to_sha2() {
    let bytes = b"remote value";
    let expected = Sha256::digest(bytes);
    assert_eq!(digest_or_fallback(bytes, None), expected[..]);
    let wrong_length = hash(MessageDigest::sha512(), bytes).unwrap();
    assert_eq!(digest_or_fallback(bytes, Some(wrong_length)), expected[..]);
}
