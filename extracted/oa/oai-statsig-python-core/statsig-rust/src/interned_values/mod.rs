pub use interned_store::{
    InternedStore, MmapArtifactSnapshot, MmapArtifactState, MmapPreloadFailure, MmapPreloadFormat,
    MmapPreloadOptions, MmapPreloadReport, MmapReaderMemorySnapshot, MmapSyncCursor,
    MmapWriteOptions, MmapWriteOutcome,
};

/// Current full-graph interned mmap format emitted by the SDK writer.
///
/// Readers also accept format 2. Preload reports expose the oldest installed format.
pub const INTERNED_MMAP_FORMAT_VERSION: u32 = mmap_data_v2::MmapDataV2::FORMAT_VERSION;

/// Mmap data available to a worker. Each format has its own archive layout versions.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MmapFormat {
    /// Shared interned data. Workers still need full specs to evaluate.
    V2,
    /// Resolved evaluator data. Workers fetch ID-list memberships separately.
    V3,
}

pub mod interned_store;
pub(crate) mod mmap_data_v2;
pub(crate) mod mmap_data_v3;
mod mmap_sync;

#[cfg(test)]
mod __tests__;
