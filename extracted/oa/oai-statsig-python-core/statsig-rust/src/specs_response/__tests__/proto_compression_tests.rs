use super::{ProtoCompression, ProtobufBody, is_protobuf_response};
use crate::networking::ResponseData;

#[test]
fn recognizes_private_codings_only_on_binary_responses() {
    const BINARY: &str = "application/octet-stream";
    for (mime, coding, delta, expected) in [
        (BINARY, "statsig-br", None, Some(ProtoCompression::Brotli)),
        (BINARY, "statsig-zstd", None, Some(ProtoCompression::Zstd)),
        (
            BINARY,
            " STATSIG-ZSTD ",
            Some("true"),
            Some(ProtoCompression::Zstd),
        ),
        (BINARY, "statsig-zstd, gzip", Some("true"), None),
        (BINARY, "zstd", Some("true"), None),
        ("application/json", "statsig-zstd", Some("true"), None),
    ] {
        let mut data = ResponseData::from_bytes(Vec::new());
        data.append_header("content-type".into(), mime.into());
        data.append_header("content-encoding".into(), coding.into());
        if let Some(value) = delta {
            data.append_header("x-deltas-used".into(), value.into());
        }
        assert_eq!(
            ProtobufBody::from_response(&data).map(ProtobufBody::storage_codec),
            expected,
            "{mime}, {coding}, delta={delta:?}"
        );
    }
}

#[test]
fn classifies_only_unambiguous_dcs_headers() {
    use super::classify_dcs_response;
    for (mime, extra, expected) in [
        ("application/octet-stream", vec![], true),
        (
            "Application/X-Protobuf; version=1",
            vec![("x-deltas-used", "true")],
            true,
        ),
        (
            "application/x-protobuf",
            vec![
                ("content-encoding", "statsig-br"),
                ("Content-Encoding", "statsig-zstd"),
            ],
            false,
        ),
        ("application/json", vec![], false),
        (
            "application/x-protobuf",
            vec![("content-encoding", "zstd, gzip")],
            false,
        ),
        ("text/plain; note=application/octet-stream", vec![], false),
        (
            "application/octet-stream",
            vec![("content-type", "application/json")],
            false,
        ),
        (
            "application/octet-stream",
            vec![("content-encoding", "unknown")],
            false,
        ),
        (
            "application/octet-stream",
            vec![("x-deltas-used", "false")],
            false,
        ),
        (
            "application/octet-stream",
            vec![("x-deltas-used", "true"), ("x-deltas-used", "true")],
            false,
        ),
    ] {
        let mut data = ResponseData::from_bytes(Vec::new());
        data.append_header("content-type".into(), mime.into());
        for (name, value) in extra {
            data.append_header(name.into(), value.into());
        }
        assert!(!is_protobuf_response(&data), "non-DCS caller with {mime}");
        classify_dcs_response(&mut data, false).unwrap();
        assert_eq!(is_protobuf_response(&data), expected, "{mime}");
    }
}

#[test]
fn a_protobuf_frame_can_start_with_the_ascii_open_brace() {
    use crate::specs_response::statsig_config_specs::{SpecsEnvelope, SpecsEnvelopeKind};
    use prost::Message;

    let envelope = SpecsEnvelope {
        kind: SpecsEnvelopeKind::TopLevel as i32,
        data: Some(vec![0; 119]),
        ..Default::default()
    };
    let bytes = envelope.encode_length_delimited_to_vec();
    assert_eq!(bytes[0], b'{');
    let mut response = ResponseData::from_bytes(bytes.clone());
    response.append_header("content-type".into(), "application/octet-stream".into());
    super::classify_dcs_response(&mut response, false).unwrap();
    assert!(is_protobuf_response(&response));
    let mut replayed = Vec::new();
    response
        .get_stream_mut()
        .read_to_end(&mut replayed)
        .unwrap();
    assert_eq!(replayed, bytes);
}

#[test]
fn valid_json_survives_a_decimal_split_at_the_probe_limit() {
    let mut bytes = vec![b' '; 247];
    bytes.extend_from_slice(br#"{"a":123.42e-120}"#);
    let mut response = ResponseData::from_bytes(bytes);
    response.append_header("content-type".into(), "application/octet-stream".into());
    super::classify_dcs_response(&mut response, false).unwrap();
    assert!(!is_protobuf_response(&response));
}

#[test]
fn raw_standard_zstd_from_a_custom_provider_uses_the_zstd_decoder() {
    let mut response = ResponseData::from_bytes(zstd::encode_all(&[1u8, 42][..], 1).unwrap());
    response.append_header("content-type".into(), "application/octet-stream".into());
    response.append_header("content-encoding".into(), "ZSTD".into());
    super::classify_dcs_response(&mut response, true).unwrap();
    let mut reader =
        crate::specs_response::proto_stream_reader::ProtoStreamReader::new_for_response(
            &mut response,
        )
        .unwrap();
    assert_eq!(
        reader.read_next_delimited_proto().unwrap().as_ref(),
        &[1, 42]
    );
}

#[test]
fn legacy_private_zstd_responses_obey_the_storage_policy() {
    let mut data = ResponseData::from_bytes(vec![]);
    data.append_header("content-type".into(), "application/octet-stream".into());
    data.append_header("content-encoding".into(), "statsig-zstd".into());
    data.append_header("x-deltas-used".into(), "false".into());
    super::classify_dcs_response(&mut data, false).unwrap();
    assert_eq!(
        ProtobufBody::from_response(&data).unwrap().storage_codec(),
        ProtoCompression::Brotli
    );
}
