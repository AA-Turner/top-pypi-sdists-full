use super::download::{lowercase_hex, verify_body};
use super::tests::{DeadlineProvider, remote_spec};
use super::*;
use sha2::{Digest, Sha256};
use std::sync::atomic::Ordering;

#[tokio::test]
async fn repeated_reference_keeps_its_proof_and_only_sidecar_needs_original_bytes() {
    let body = br#" {"large": 1.0000} "#;
    for discard in [false, true] {
        let provider = DeadlineProvider::new(String::new(), body);
        let mut hydrator = provider.hydrator();
        hydrator.response_budget = Arc::new(ResponseHydrationBudget::new(1024));
        let mut session =
            hydrator.begin_protobuf_hydration("http://localhost/v2/download_config_specs/key.json");
        session.discard_parsed_bodies = discard;
        let (mut spec, sha) = remote_spec(body);
        let mut duplicate = spec.clone();
        assert!(!session.register_spec_references(&spec).unwrap());
        let bytes = Arc::new(body.to_vec());
        let weak = Arc::downgrade(&bytes);
        assert!(session.seed_verified_values(HashMap::from([(sha.clone(), bytes)])));
        let first = session.take_resolved_spec_values(&mut spec).unwrap();
        assert_eq!(weak.upgrade().is_none(), discard);
        assert_eq!(
            hydrator.response_budget.bytes.available_permits(),
            1024 - body.len()
        );
        assert!(session.register_spec_references(&duplicate).unwrap());
        // Each occurrence counts against the response budget even on a proof hit.
        session.download_registered_references().await.unwrap();
        assert_eq!(provider.starts.load(Ordering::Relaxed), 0);
        assert_eq!(
            hydrator.response_budget.bytes.available_permits(),
            1024 - 2 * body.len()
        );
        if !discard {
            assert_eq!(
                session.data_store_values(&duplicate).unwrap()[&sha].as_slice(),
                body
            );
        }
        let second = session.take_resolved_spec_values(&mut duplicate).unwrap();
        assert!(Arc::ptr_eq(
            &first.provenance[&sha],
            &second.provenance[&sha]
        ));
        drop(session);
        assert!(weak.upgrade().is_none());
        assert_eq!(hydrator.response_budget.bytes.available_permits(), 1024);
    }
}

#[test]
fn verification_checks_digest_before_json_and_rejects_invalid_utf8() {
    for body in [b"{} true".as_slice(), b"\"\xff\"", b"{"] {
        let digest = lowercase_hex(&Sha256::digest(body));
        for (sha, reason) in [
            (digest, HydrationFailureReason::InvalidJson),
            ("0".repeat(64), HydrationFailureReason::ChecksumMismatch),
        ] {
            let meta = super::tests::valid_metadata(sha, body.len() as u64);
            let err = verify_body(body, &meta, "application/json").unwrap_err();
            assert_eq!(HydrationFailureReason::from_error(&err), Some(reason));
        }
    }
}

#[test]
fn reuse_matches_typed_decode_in_both_parse_scopes() {
    use super::download::VerifiedBody;
    use crate::specs_response::parse_options::with_parse_options;

    for raw in [
        "true",
        "false",
        "null",
        r#"{"z":1.000,"b":-0,"a":[1e+20,18446744073709551616,"☃"],"b":42}"#,
        r#"{"x":{"$serde_json::private::Number":"1.23456789012345678901"}}"#,
        r#"{"x":1e999,"x":2}"#,
        r#"{"x":1e999}"#,
        r#"{"x":"\uD800"}"#,
        r#"{"x":"a\"b\\3"}"#,
        "[]",
        "1",
        r#""text""#,
    ] {
        let wire = format!(" \t\r\n{raw}\n\r\t ");
        let metadata = super::tests::valid_metadata(
            lowercase_hex(&Sha256::digest(wire.as_bytes())),
            wire.len() as u64,
        );
        let body = VerifiedBody::for_test(wire.as_bytes(), &metadata);
        for options in [
            SpecsResponseParseOptions::default(),
            SpecsResponseParseOptions::for_full_snapshot(),
        ] {
            with_parse_options(options, || {
                let expected = serde_json::from_slice::<crate::DynamicReturnable>(wire.as_bytes());
                let decoded = VerifiedRemoteValue::from_verified_json_body(metadata.clone(), &body);
                match (expected, decoded) {
                    (Ok(original), Ok(reused)) => {
                        assert_eq!(original, reused.value, "{raw}");
                        assert_eq!(original.get_stable_hash(), reused.value.get_stable_hash());
                        assert_eq!(original.hash, reused.value.hash);
                    }
                    (Err(original), Err(reused)) => {
                        let expected = super::errors::hydration_error(
                            HydrationFailureReason::InvalidJson,
                            &original.to_string(),
                        );
                        assert_eq!(expected.to_string(), reused.to_string(), "{raw}");
                        assert_eq!(
                            HydrationFailureReason::from_error(&reused),
                            Some(HydrationFailureReason::InvalidJson)
                        );
                    }
                    pair => panic!("decode changed for {raw}: {pair:?}"),
                }
            });
        }
        assert_eq!(body.bytes().as_slice(), wire.as_bytes());
    }
}
