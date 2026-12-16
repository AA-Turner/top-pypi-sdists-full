use super::*;
use crate::specs_response::statsig_config_specs::SpecsTopLevel;

// Only the prefix consumed by the cursor reader.
fn delta_frame() -> ConfigSpecResponse {
    let mut bytes = SpecsEnvelope {
        kind: SpecsEnvelopeKind::CopyPrev as i32,
        ..Default::default()
    }
    .encode_length_delimited_to_vec();
    SpecsEnvelope {
        kind: SpecsEnvelopeKind::TopLevel as i32,
        data: Some(
            SpecsTopLevel {
                has_updates: true,
                time: 42,
                checksum: "next".into(),
                ..Default::default()
            }
            .encode_to_vec(),
        ),
        ..Default::default()
    }
    .encode_length_delimited(&mut bytes)
    .unwrap();
    ConfigSpecResponse {
        last_updated: 42,
        spec_bytes: Some(zstd::bulk::compress(&bytes, 1).unwrap()),
        ..Default::default()
    }
}

#[test]
fn stream_reads_the_delta_cursor_and_rewinds_for_the_store() {
    let frame = delta_frame();
    let bytes = frame.spec_bytes.clone().unwrap();
    let DeltaFrame::Delta { mut data, target } = decode_frame(frame).unwrap() else {
        panic!("expected delta")
    };
    assert_eq!(target.lcut, 42);
    assert_eq!(target.checksum, "next");
    assert_eq!(data.get_header_ref("x-deltas-used").unwrap(), "true");
    let mut original = Vec::new();
    data.get_stream_mut().read_to_end(&mut original).unwrap();
    assert_eq!(original, bytes);
}

#[test]
fn stream_rejects_malformed_copy_prev() {
    // The store skips malformed envelopes before entering delta mode.
    let mut frame = delta_frame();
    let raw = zstd::stream::decode_all(frame.spec_bytes.as_deref().unwrap()).unwrap();
    let mut rest = raw.as_slice();
    let mut copy = SpecsEnvelope::decode_length_delimited(&mut rest).unwrap();
    copy.name = "x".into();
    let mut prefix = copy.encode_length_delimited_to_vec();
    *prefix.last_mut().unwrap() = 0xff; // Invalid UTF-8 in the name.
    prefix.extend_from_slice(rest);
    frame.spec_bytes = Some(zstd::bulk::compress(&prefix, 1).unwrap());
    assert!(decode_frame(frame).is_err());
}

#[test]
fn stream_rejects_corrupt_zstd_and_mismatched_lcut() {
    let mut truncated = delta_frame();
    truncated.spec_bytes.as_mut().unwrap().pop();
    assert!(decode_frame(truncated).is_err());

    let mut trailing = delta_frame();
    trailing.spec_bytes.as_mut().unwrap().push(0xff);
    assert!(decode_frame(trailing).is_err());

    let mut mismatched = delta_frame();
    mismatched.last_updated += 1;
    assert!(decode_frame(mismatched).is_err());
}

#[test]
fn no_update_returns_the_stream_lcut() {
    let unchanged = r#"{"has_updates":false}"#;
    let frame = ConfigSpecResponse {
        last_updated: 42,
        spec: unchanged.into(),
        ..Default::default()
    };
    assert!(matches!(decode_frame(frame), Ok(DeltaFrame::NoUpdate(42))));
}
