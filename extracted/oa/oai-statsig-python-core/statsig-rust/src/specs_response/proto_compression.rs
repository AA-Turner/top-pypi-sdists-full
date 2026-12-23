use crate::{StatsigErr, networking::ResponseData};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum ProtoCompression {
    Brotli,
    Zstd,
}

impl ProtoCompression {
    fn from_legacy_headers(data: &ResponseData) -> Option<Self> {
        let content_type = data.get_header_ref("content-type")?;
        if !content_type.contains("application/octet-stream") {
            return None;
        }

        let content_encoding = data.get_header_ref("content-encoding")?;
        if content_encoding.contains("statsig-br") {
            return Some(Self::Brotli);
        }

        if content_encoding.trim().eq_ignore_ascii_case("statsig-zstd") {
            return Some(Self::Zstd);
        }

        None
    }

    pub(crate) const fn content_encoding(self) -> &'static str {
        match self {
            Self::Brotli => "statsig-br",
            Self::Zstd => "statsig-zstd",
        }
    }
}

#[derive(Clone, Copy)]
pub(crate) enum ProtobufBody {
    Compressed {
        wire: ProtoCompression,
        storage: ProtoCompression,
    },
    Decoded {
        delta: bool,
    },
}

impl ProtobufBody {
    pub(crate) fn from_response(data: &ResponseData) -> Option<Self> {
        data.dcs_protobuf.or_else(|| {
            ProtoCompression::from_legacy_headers(data).map(|wire| Self::Compressed {
                wire,
                storage: wire,
            })
        })
    }

    pub(crate) fn storage_codec(self) -> ProtoCompression {
        match self {
            Self::Compressed { storage, .. } => storage,
            Self::Decoded { .. } => ProtoCompression::Brotli,
        }
    }
}

pub(crate) async fn prepare_data_store_bytes(
    mut data: ResponseData,
) -> Result<Vec<u8>, StatsigErr> {
    if let Some(bytes) = data.take_data_store_protobuf_bytes() {
        return Ok(bytes);
    }
    let decode_zstd = match data.dcs_protobuf {
        Some(ProtobufBody::Decoded { .. }) => false,
        Some(ProtobufBody::Compressed {
            wire: ProtoCompression::Zstd,
            storage: ProtoCompression::Brotli,
        }) => true,
        _ => return data.read_to_bytes(),
    };

    // Compress straight from the rewindable response. Only the compressed bytes
    // are collected for set_bytes; there is no second full-sized decoded buffer.
    tokio::task::spawn_blocking(move || {
        data.rewind()?;
        let mut decoder;
        let source: &mut dyn std::io::Read = if decode_zstd {
            decoder = zstd::stream::read::Decoder::new(data.get_stream_mut())
                .map_err(|error| StatsigErr::SerializationError(error.to_string()))?;
            &mut decoder
        } else {
            data.get_stream_mut()
        };
        let mut compressed = Vec::new();
        std::io::copy(
            &mut brotli::CompressorReader::new(source, 32 * 1024, 2, 22),
            &mut compressed,
        )
        .map_err(|error| StatsigErr::SerializationError(error.to_string()))?;
        Ok(compressed)
    })
    .await
    .map_err(|error| StatsigErr::SerializationError(error.to_string()))?
}

/// Only DCS requests offering the explicit protobuf media type opt into these formats.
pub(crate) fn classify_dcs_response(
    data: &mut ResponseData,
    allow_zstd_passthrough: bool,
) -> Result<(), StatsigErr> {
    let compressed = |wire| ProtobufBody::Compressed {
        wire,
        storage: if allow_zstd_passthrough {
            wire
        } else {
            ProtoCompression::Brotli
        },
    };
    // Preserve private octet-stream header rules and apply the same storage policy.
    if let Some(wire) = ProtoCompression::from_legacy_headers(data) {
        data.dcs_protobuf = Some(compressed(wire));
        return Ok(());
    }
    let first_two = |name| {
        let mut values = data.header_values(name);
        (values.next(), values.next())
    };
    let (Some(content_type), None) = first_two("content-type") else {
        return Ok(());
    };
    let mime = content_type.split(';').next().unwrap_or_default().trim();
    let explicit_proto = mime.eq_ignore_ascii_case("application/x-protobuf");
    if !explicit_proto && !mime.eq_ignore_ascii_case("application/octet-stream") {
        return Ok(());
    }
    let delta = match first_two("x-deltas-used") {
        (None, None) => false,
        (Some("true"), None) => true,
        _ => return Ok(()),
    };
    match first_two("content-encoding") {
        // HTTP decoders strip Content-Encoding. Only the generic MIME needs a JSON probe.
        (None, None) => {
            if explicit_proto || !could_be_json_object(data)? {
                data.dcs_protobuf = Some(ProtobufBody::Decoded { delta });
            }
        }
        // A custom HTTP provider may leave standard zstd on the wire.
        (Some(coding), None) => {
            let coding = coding.trim();
            let wire = if coding.eq_ignore_ascii_case("zstd")
                || coding.eq_ignore_ascii_case("statsig-zstd")
            {
                ProtoCompression::Zstd
            } else if coding.eq_ignore_ascii_case("statsig-br") {
                ProtoCompression::Brotli
            } else {
                return Ok(());
            };
            data.dcs_protobuf = Some(compressed(wire));
        }
        _ => {}
    }
    Ok(())
}

// A generic binary MIME can also label JSON from an existing custom endpoint.
// Ask the JSON parser whether a bounded prefix could be an *object*, not just
// whether a protobuf length delimiter looks like an ASCII digit or brace.
fn could_be_json_object(data: &mut ResponseData) -> Result<bool, StatsigErr> {
    use serde::de::{Deserializer, IgnoredAny};
    use std::io::Read;

    let mut prefix = data.get_stream_mut().take(256);
    let result = serde_json::Deserializer::from_reader(&mut prefix).deserialize_map(IgnoredAny);
    let hit_limit = prefix.limit() == 0;
    data.rewind()?;
    match result {
        Ok(_) => Ok(true),
        Err(error) if error.is_io() => Err(StatsigErr::SerializationError(error.to_string())),
        // A number cut off at the decimal point is a syntax error, not EOF.
        // If we consumed the entire budget, let the normal JSON reader decide.
        Err(_) => Ok(hit_limit),
    }
}

pub(crate) fn is_protobuf_response(data: &ResponseData) -> bool {
    ProtobufBody::from_response(data).is_some()
}

#[cfg(test)]
#[path = "__tests__/proto_compression_tests.rs"]
mod tests;
