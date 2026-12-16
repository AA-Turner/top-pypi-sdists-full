use crate::StatsigErr;
use crate::networking::ResponseData;
use crate::specs_response::proto_compression::ProtoCompression;
use crate::specs_response::proto_stream_reader::{ProtoStreamReader, ProtobufSnapshotCursor};
use crate::specs_response::spec_types::SpecsResponseNoUpdates;
use crate::specs_response::statsig_config_specs::{SpecsEnvelope, SpecsEnvelopeKind};
use oai_statsig_grpc::statsig_forward_proxy::ConfigSpecResponse;
use prost::Message;

pub(super) enum DeltaFrame {
    NoUpdate(u64),
    Delta {
        data: ResponseData,
        target: ProtobufSnapshotCursor,
    },
}

fn invalid(message: &str) -> StatsigErr {
    StatsigErr::GrpcError(message.into())
}

pub(super) fn decode_frame(frame: ConfigSpecResponse) -> Result<DeltaFrame, StatsigErr> {
    let Some(bytes) = frame.spec_bytes else {
        let response: SpecsResponseNoUpdates = serde_json::from_str(&frame.spec)
            .map_err(|_| invalid("Invalid JSON stream response"))?;
        if response.has_updates {
            return Err(invalid("Unexpected JSON update on delta stream"));
        }
        return Ok(DeltaFrame::NoUpdate(frame.last_updated));
    };
    // SFP sends one frame per update. The store can stop at DONE before trailing data.
    if !frame.spec.is_empty()
        || zstd::zstd_safe::find_frame_compressed_size(&bytes).ok() != Some(bytes.len())
    {
        return Err(invalid("Expected a single binary zstd frame"));
    }
    let mut data = ResponseData::from_bytes(bytes);
    data.append_header("content-type".into(), "application/octet-stream".into());
    data.append_header(
        "content-encoding".into(),
        ProtoCompression::Zstd.content_encoding().into(),
    );
    data.append_header("x-deltas-used".into(), "true".into());
    let target = delta_cursor(&mut data)?;
    if target.lcut != frame.last_updated {
        return Err(invalid("Delta does not match the stream LCUT"));
    }
    Ok(DeltaFrame::Delta { data, target })
}

// Read just the delta prefix. SpecStore parses the entities and verifies the checksums.
fn delta_cursor(data: &mut ResponseData) -> Result<ProtobufSnapshotCursor, StatsigErr> {
    let mut reader = ProtoStreamReader::new_for_response(data)?;
    // Match the store's envelope decoder. A partial read can accept a malformed
    // COPY_PREV that the store would skip before entering delta mode.
    let mut next = || {
        SpecsEnvelope::decode_length_delimited(reader.read_next_delimited_proto()?.freeze())
            .map_err(|_| invalid("Invalid protobuf envelope"))
    };
    if next()?.kind != SpecsEnvelopeKind::CopyPrev as i32 {
        return Err(invalid("Expected a delta starting with COPY_PREV"));
    }
    let top = next()?;
    if top.kind != SpecsEnvelopeKind::TopLevel as i32 {
        return Err(invalid("Expected a top-level envelope"));
    }
    let target = ProtobufSnapshotCursor::decode(top.data.as_deref().unwrap_or_default())
        .map_err(|_| invalid("Invalid top-level envelope"))?;
    if target.lcut == 0 || target.checksum.is_empty() {
        return Err(invalid("Missing delta cursor"));
    }
    drop(reader);
    data.rewind()?;
    Ok(target)
}

#[cfg(test)]
#[path = "__tests__/grpc_delta_payload_tests.rs"]
mod tests;
