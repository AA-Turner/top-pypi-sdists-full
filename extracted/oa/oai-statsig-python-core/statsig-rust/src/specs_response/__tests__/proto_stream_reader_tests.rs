use std::io::Write;

use crate::{
    StatsigErr,
    networking::ResponseData,
    specs_response::proto_stream_reader::{self, ProtoStreamReader},
    specs_response::statsig_config_specs::{SpecsEnvelope, SpecsEnvelopeKind},
};
use brotli::enc::BrotliEncoderParams;
use prost::Message;

#[test]
fn test_reading_empty_data() {
    let mut data = ResponseData::from_bytes(b"".to_vec());
    let mut reader = ProtoStreamReader::new(&mut data);

    let result = reader.read_next_delimited_proto();
    assert!(result.is_err());
}

#[test]
fn test_reading_json_data() {
    let mut data =
        ResponseData::from_bytes(r#"{"has_updates":true}"#.to_string().as_bytes().to_vec());
    let mut reader = ProtoStreamReader::new(&mut data);

    let result = reader.read_next_delimited_proto();
    assert!(result.is_err());
}

// ------------------------------------------------------------ [ Proto Specs Bytes ]

const PROTO_SPECS_BYTES: &[u8] = include_bytes!("../../../tests/data/eval_proj_dcs.pb.br");

fn read_through_done(bytes: &[u8]) -> Result<(), StatsigErr> {
    let mut data = ResponseData::from_bytes(bytes.to_vec());
    let mut reader = ProtoStreamReader::new(&mut data);
    loop {
        let frame = reader.read_next_delimited_proto()?;
        let envelope = SpecsEnvelope::decode_length_delimited(frame).unwrap();
        if envelope.kind() == SpecsEnvelopeKind::Done {
            assert!(reader.read_next_delimited_proto().is_err());
            return Ok(());
        }
    }
}

#[test]
fn test_proto_data_reads_until_done() {
    read_through_done(PROTO_SPECS_BYTES).unwrap();
}

#[test]
fn test_proto_missing_data() {
    let truncated = &PROTO_SPECS_BYTES[..PROTO_SPECS_BYTES.len() - 100];
    let err = read_through_done(truncated).unwrap_err();
    assert!(matches!(err, StatsigErr::ProtobufParseError(..)), "{err:?}");
}

// ------------------------------------------------------------ [ Dummy Protos ]

#[derive(Clone, prost::Message)]
struct TestMessage {
    #[prost(string, tag = "1")]
    pub content: String,
}

fn create_test_proto_data(messages: Vec<&str>) -> Vec<u8> {
    let mut encoded = Vec::new();

    // Encode each message as length-delimited
    for msg_content in messages {
        let msg = TestMessage {
            content: msg_content.to_string(),
        };
        let msg_bytes = msg.encode_to_vec();

        // Add length delimiter
        prost::encode_length_delimiter(msg_bytes.len(), &mut encoded).unwrap();
        encoded.extend_from_slice(&msg_bytes);
    }

    // Compress with brotli
    let mut compressed = Vec::new();
    let params = BrotliEncoderParams::default();
    {
        let mut writer = brotli::CompressorWriter::with_params(
            &mut compressed,
            proto_stream_reader::BUFFER_SIZE,
            &params,
        );

        writer.write_all(&encoded).unwrap();
        writer.flush().unwrap();
    }

    compressed
}

fn create_zstd_test_proto_data(messages: Vec<&str>) -> Vec<u8> {
    let mut encoded = Vec::new();
    for msg_content in messages {
        let msg = TestMessage {
            content: msg_content.to_string(),
        };
        let msg_bytes = msg.encode_to_vec();
        prost::encode_length_delimiter(msg_bytes.len(), &mut encoded).unwrap();
        encoded.extend_from_slice(&msg_bytes);
    }

    zstd::stream::encode_all(encoded.as_slice(), 3).unwrap()
}

#[test]
fn test_reading_statsig_zstd_delta_data() {
    let headers = std::collections::HashMap::from([
        (
            "content-type".to_string(),
            "application/octet-stream".to_string(),
        ),
        ("content-encoding".to_string(), "statsig-zstd".to_string()),
        ("x-deltas-used".to_string(), "true".to_string()),
    ]);
    let test_data = create_zstd_test_proto_data(vec!["msg1", "msg2"]);
    let mut data = ResponseData::from_bytes_with_headers(test_data, Some(headers));
    let mut reader = ProtoStreamReader::new_for_response(&mut data).unwrap();

    let msg1 = reader.read_next_delimited_proto().unwrap();
    let msg2 = reader.read_next_delimited_proto().unwrap();
    let decoded1 = TestMessage::decode_length_delimited(msg1.as_ref()).unwrap();
    let decoded2 = TestMessage::decode_length_delimited(msg2.as_ref()).unwrap();

    assert_eq!(decoded1.content, "msg1");
    assert_eq!(decoded2.content, "msg2");
}

#[test]
fn eof_validation_rejects_bytes_after_the_brotli_stream() {
    let mut bytes = create_test_proto_data(vec!["done"]);
    bytes.push(0xff);
    let mut data = ResponseData::from_bytes(bytes);
    let mut reader = ProtoStreamReader::new(&mut data);
    reader.read_next_delimited_proto().unwrap();
    assert!(reader.validate_eof().is_err());
}

#[test]
fn test_multiple_consecutive_messages() {
    let test_data = create_test_proto_data(vec!["msg1", "msg2", "msg3"]);
    let mut data = ResponseData::from_bytes(test_data);
    let mut reader = ProtoStreamReader::new(&mut data);

    let msg1 = reader.read_next_delimited_proto().unwrap();
    let msg2 = reader.read_next_delimited_proto().unwrap();
    let msg3 = reader.read_next_delimited_proto().unwrap();

    let decoded1 = TestMessage::decode_length_delimited(msg1.as_ref()).unwrap();
    let decoded2 = TestMessage::decode_length_delimited(msg2.as_ref()).unwrap();
    let decoded3 = TestMessage::decode_length_delimited(msg3.as_ref()).unwrap();

    assert_eq!(decoded1.content, "msg1");
    assert_eq!(decoded2.content, "msg2");
    assert_eq!(decoded3.content, "msg3");
}

#[test]
fn test_reads_prepared_uncompressed_stream_without_replacing_original_bytes() {
    let original = create_test_proto_data(vec!["original"]);
    let mut prepared = Vec::new();
    for content in ["hydrated-1", "hydrated-2"] {
        let message = TestMessage {
            content: content.to_string(),
        };
        message.encode_length_delimited(&mut prepared).unwrap();
    }

    let mut data = ResponseData::from_bytes(original.clone());
    data.set_prepared_protobuf_stream(prepared);

    {
        let mut reader = ProtoStreamReader::new(&mut data);
        let first = reader.read_next_delimited_proto().unwrap();
        let second = reader.read_next_delimited_proto().unwrap();
        assert_eq!(
            TestMessage::decode_length_delimited(first.as_ref())
                .unwrap()
                .content,
            "hydrated-1"
        );
        assert_eq!(
            TestMessage::decode_length_delimited(second.as_ref())
                .unwrap()
                .content,
            "hydrated-2"
        );
    }

    assert_eq!(data.read_to_bytes().unwrap(), original);
}

#[test]
fn test_zero_length_message() {
    let test_data = create_test_proto_data(vec![""]);

    let mut data = ResponseData::from_bytes(test_data);
    let mut reader = ProtoStreamReader::new(&mut data);

    let result = reader.read_next_delimited_proto().unwrap();
    let decoded = TestMessage::decode_length_delimited(result.as_ref()).unwrap();
    assert_eq!(decoded.content, "");
}

#[test]
fn test_message_at_buffer_boundary() {
    // Create messages that skirt the buffer boundary

    let less_than_buffer_size = "x".repeat(proto_stream_reader::BUFFER_SIZE - 1);
    let exact_size = "x".repeat(proto_stream_reader::BUFFER_SIZE);
    let more_than_buffer_size = "x".repeat(proto_stream_reader::BUFFER_SIZE + 1);
    let test_data = create_test_proto_data(vec![
        &less_than_buffer_size,
        &exact_size,
        &more_than_buffer_size,
    ]);
    let mut data = ResponseData::from_bytes(test_data);
    let mut reader = ProtoStreamReader::new(&mut data);

    for i in 0..2 {
        let result = reader.read_next_delimited_proto().unwrap();
        let decoded = TestMessage::decode_length_delimited(result.as_ref()).unwrap();

        match i {
            0 => assert_eq!(decoded.content.len(), proto_stream_reader::BUFFER_SIZE - 1),
            1 => assert_eq!(decoded.content.len(), proto_stream_reader::BUFFER_SIZE),
            2 => assert_eq!(decoded.content.len(), proto_stream_reader::BUFFER_SIZE + 1),
            _ => panic!("Invalid index"),
        }
    }
}

#[test]
fn test_calling_after_exhaustion() {
    let test_data = create_test_proto_data(vec!["single"]);
    let mut data = ResponseData::from_bytes(test_data);
    let mut reader = ProtoStreamReader::new(&mut data);

    // Read the one message
    let msg1 = reader.read_next_delimited_proto().unwrap();
    assert_eq!(
        TestMessage::decode_length_delimited(msg1.as_ref())
            .unwrap()
            .content,
        "single"
    );

    // Try to read again - should error
    let result = reader.read_next_delimited_proto();
    assert!(result.is_err());
}

#[test]
fn test_mixed_size_messages() {
    let test_data =
        create_test_proto_data(vec!["small", &"x".repeat(2000), "medium", &"y".repeat(100)]);
    let mut data = ResponseData::from_bytes(test_data);
    let mut reader = ProtoStreamReader::new(&mut data);

    let msg1 = reader.read_next_delimited_proto().unwrap();
    assert_eq!(
        TestMessage::decode_length_delimited(msg1.as_ref())
            .unwrap()
            .content,
        "small"
    );

    let msg2 = reader.read_next_delimited_proto().unwrap();
    assert_eq!(
        TestMessage::decode_length_delimited(msg2.as_ref())
            .unwrap()
            .content
            .len(),
        2000
    );

    let msg3 = reader.read_next_delimited_proto().unwrap();
    assert_eq!(
        TestMessage::decode_length_delimited(msg3.as_ref())
            .unwrap()
            .content,
        "medium"
    );

    let msg4 = reader.read_next_delimited_proto().unwrap();
    assert_eq!(
        TestMessage::decode_length_delimited(msg4.as_ref())
            .unwrap()
            .content
            .len(),
        100
    );
}

#[test]
fn decoded_dcs_rejects_an_oversized_frame_before_reading_its_body() {
    // No body follows: reporting the limit rather than EOF proves we checked
    // the prefix before trying to consume or accumulate the declared length.
    let mut prefix = Vec::new();
    prost::encode_length_delimiter(65 * 1024 * 1024, &mut prefix).unwrap();
    let mut data = ResponseData::from_bytes(prefix);
    data.dcs_protobuf =
        Some(crate::specs_response::proto_compression::ProtobufBody::Decoded { delta: false });
    let mut reader = ProtoStreamReader::new_for_response(&mut data).unwrap();
    let err = reader.read_next_delimited_proto().unwrap_err();
    assert!(err.to_string().contains("exceeds 64 MiB"), "{err}");
}
