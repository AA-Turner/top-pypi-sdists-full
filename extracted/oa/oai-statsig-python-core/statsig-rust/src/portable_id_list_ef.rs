//! Compatibility surface for the proxy during the SDK release transition.
use crate::id_list_snapshot::{self, SnapshotLimits, prepare_v1};
pub use crate::id_list_snapshot::{
    MAX_IMAGE_BYTES, MEDIA_TYPE, RECORD_BYTES, V1_COUNT_BYTES, matches_partial_v1_count,
    matches_v1_prefix,
};
use std::io;

pub mod packed {
    pub use crate::elias_fano::packed::{Ef, RankEdit, StreamPacker};
    pub use crate::id_list_snapshot::records::{decode, encode};
}

pub const MAX_PREFIX_RECORDS: usize = SnapshotLimits::PORTABLE.max_records;

pub fn encode_prefix_v1(raw: &[u8], min_raw_bytes: usize) -> io::Result<Option<(usize, Vec<u8>)>> {
    let Ok(plan) = prepare_v1(raw, min_raw_bytes, SnapshotLimits::PORTABLE) else {
        return Ok(None);
    };
    let end = plan.raw_end();
    Ok(plan.encode().ok().map(|bytes| (end, bytes)))
}

pub fn validate_v1(image: &[u8]) -> io::Result<packed::Ef> {
    Ok(id_list_snapshot::validate(image)?.layout)
}
