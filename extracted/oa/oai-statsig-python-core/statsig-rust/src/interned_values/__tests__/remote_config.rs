use crate::specs_response::statsig_config_specs::{self as pb, return_value};
use prost::Message;
use std::io::Write;
use wiremock::MockServer;

pub(crate) fn remote_protobuf_config_response(
    server: &MockServer,
    download_path: &str,
    sha: &str,
    byte_length: usize,
) -> Vec<u8> {
    let placeholder = serde_json::to_vec(&format!("{}{download_path}", server.uri())).unwrap();
    let top_level = pb::SpecsTopLevel {
        has_updates: true,
        time: 1,
        company_id: "company".to_string(),
        response_format: "dcs-v2".to_string(),
        checksum: "remote-mmap-checksum".to_string(),
        rest: br#"{"experiment_to_layer":{},"condition_map":{}}"#.to_vec(),
        may_have_remote_config_metadata: Some(true),
    };
    let dynamic_config = pb::Spec {
        session_update_mode: Some("live".into()),
        salt: "salt".to_string(),
        enabled: true,
        entity: pb::EntityType::EntityDynamicConfig as i32,
        default_value: Some(pb::ReturnValue {
            value: Some(return_value::Value::RawValue(placeholder)),
        }),
        remote_config_metadata: Some(pb::RemoteConfigValueMetadata {
            sha256: sha.to_string(),
            byte_length: byte_length as u64,
            content_type: "application/json".to_string(),
            compression: "none".to_string(),
        }),
        ..Default::default()
    };
    let envelopes = [
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::TopLevel as i32,
            data: Some(top_level.encode_to_vec()),
            ..Default::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::DynamicConfig as i32,
            name: "large_config".to_string(),
            checksum: "remote-config-checksum".to_string(),
            data: Some(dynamic_config.encode_to_vec()),
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Done as i32,
            ..Default::default()
        },
    ];
    let mut uncompressed = Vec::new();
    for envelope in envelopes {
        envelope.encode_length_delimited(&mut uncompressed).unwrap();
    }

    let mut compressed = Vec::new();
    {
        let mut writer = brotli::CompressorWriter::new(&mut compressed, 4096, 5, 22);
        writer.write_all(&uncompressed).unwrap();
    }
    compressed
}

pub(crate) fn lowercase_hex(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut result = String::with_capacity(bytes.len() * 2);
    for byte in bytes {
        result.push(HEX[(byte >> 4) as usize] as char);
        result.push(HEX[(byte & 0x0f) as usize] as char);
    }
    result
}
