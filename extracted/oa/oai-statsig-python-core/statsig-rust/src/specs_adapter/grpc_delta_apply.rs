use super::grpc_delta_payload::{DeltaFrame, decode_frame};
use super::{
    SpecsSource, SpecsSyncTrigger, SpecsUpdate, SpecsUpdateHydration, SpecsUpdateListener,
};
use crate::StatsigErr;
use crate::specs_response::proto_stream_reader::ProtobufSnapshotCursor as Cursor;
use oai_statsig_grpc::statsig_forward_proxy::ConfigSpecResponse;

pub(crate) fn stream_cursor(listener: &dyn SpecsUpdateListener) -> Option<Cursor> {
    let info = listener.get_current_specs_info();
    Some(Cursor {
        lcut: info.lcut.filter(|time| *time > 0)?,
        checksum: info.checksum.filter(|value| !value.is_empty())?,
    })
}

pub(crate) async fn apply_frame(
    listener: &dyn SpecsUpdateListener,
    expected: Cursor,
    frame: ConfigSpecResponse,
    hydration: SpecsUpdateHydration,
) -> Result<Cursor, StatsigErr> {
    let frame = decode_frame(frame)?;
    if stream_cursor(listener).as_ref() != Some(&expected) {
        return Err(StatsigErr::GrpcError("Delta stream base changed".into()));
    }
    let (data, target) = match frame {
        DeltaFrame::NoUpdate(lcut) if lcut == expected.lcut => return Ok(expected),
        DeltaFrame::NoUpdate(_) => {
            return Err(StatsigErr::GrpcError("Unexpected no-update LCUT".into()));
        }
        DeltaFrame::Delta { data, target } => (data, target),
    };
    if target.lcut <= expected.lcut {
        return Err(StatsigErr::GrpcError(
            "Delta did not advance the LCUT".into(),
        ));
    }

    let update = SpecsUpdate {
        data,
        source: SpecsSource::Adapter("GRPC_DELTAS".into()),
        source_api: Some("GRPC_DELTAS".into()),
        received_at: chrono::Utc::now().timestamp_millis() as u64,
        has_updates: Some(true),
    };
    listener
        .did_receive_specs_update_async(
            update,
            Some(hydration.with_sync_trigger(SpecsSyncTrigger::Background)),
        )
        .await?;

    // A specs callback can publish another update before the listener returns.
    if stream_cursor(listener).as_ref() != Some(&target) {
        return Err(StatsigErr::GrpcError(
            "Delta target does not match the current cursor".into(),
        ));
    }
    Ok(target)
}
