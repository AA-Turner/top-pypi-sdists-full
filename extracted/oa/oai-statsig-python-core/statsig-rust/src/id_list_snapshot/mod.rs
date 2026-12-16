//! The v1 ID-list snapshot protocol. Transport, authorization and cache admission
//! belong to the caller. The cursor counts raw bytes before deduplication.
//! The image is a little-endian u64 member count followed by the EF restart
//! directory and the padded low and high bit streams. The cursor travels
//! separately in the HTTP headers.
use crate::elias_fano::{
    BuildError, Builder, PreparedSet,
    packed::{Ef, EfView},
};
use std::{fmt, io};

pub(crate) mod records;
#[cfg(test)]
mod tests;
pub(crate) use records::{additions, decode, encode};

pub const MEDIA_TYPE: &str = "application/vnd.statsig.id-list-ef;version=1";
pub const MAX_IMAGE_BYTES: usize = 64 * 1024 * 1024;
pub const RECORD_BYTES: usize = 10;
pub const V1_COUNT_BYTES: usize = crate::elias_fano::COUNT_BYTES;

/// Bounds on snapshot construction. Readers accept any valid v1 image.
#[derive(Clone, Copy)]
pub struct SnapshotLimits {
    /// Maximum number of original additions, including duplicates.
    pub max_records: usize,
    /// Heap space for ranks, bucket offsets and sorting. Excludes input,
    /// output, allocator overhead and fixed-size stack histograms.
    pub max_scratch_bytes: usize,
}

impl SnapshotLimits {
    pub const PORTABLE: Self = Self {
        max_records: 1 << 22,
        max_scratch_bytes: 32 << 20,
    };
}

#[derive(Debug, PartialEq, Eq)]
pub enum SnapshotError {
    NoUsablePrefix,
    ScratchBudgetExceeded,
    ImageTooLarge,
    TooDense,
    InvalidImage,
}

impl fmt::Display for SnapshotError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::NoUsablePrefix => "no qualifying ID-list prefix",
            Self::ScratchBudgetExceeded => "ID-list build exceeds its scratch budget",
            Self::ImageTooLarge => "ID-list snapshot exceeds the v1 size limit",
            Self::TooDense => "ID-list snapshot exceeds the EF block density limit",
            Self::InvalidImage => "invalid v1 ID-list snapshot or raw cursor",
        })
    }
}
impl std::error::Error for SnapshotError {}

impl From<BuildError> for SnapshotError {
    fn from(error: BuildError) -> Self {
        match error {
            BuildError::TooFewRanks => Self::NoUsablePrefix,
            BuildError::ScratchBudgetExceeded => Self::ScratchBudgetExceeded,
            BuildError::UnsupportedCount => Self::ImageTooLarge,
            BuildError::TooDense => Self::TooDense,
        }
    }
}

/// Prepare consecutive canonical additions, stopping at the first other
/// record or the record limit. The caller must pin the append-only file
/// generation and advance its cursor only after successful encoding.
///
/// ```
/// use statsig_rust::id_list_snapshot::{prepare_v1, decode_v1, SnapshotLimits};
/// let prefix = prepare_v1(b"+AAAAAAAA\n+AAAAAAAA\n-AAAAAAAA\n", 10, SnapshotLimits::PORTABLE)?;
/// let end = prefix.raw_end();
/// assert_eq!(end, 20);
/// let bytes = prefix.encode()?;
/// assert!(decode_v1(&bytes, end as u64)?.contains(b"AAAAAAAA"));
/// # Ok::<(), statsig_rust::id_list_snapshot::SnapshotError>(())
/// ```
pub fn prepare_v1(
    raw: &[u8],
    min_raw_bytes: usize,
    limits: SnapshotLimits,
) -> Result<PreparedSnapshot, SnapshotError> {
    let end = raw
        .len()
        .min(limits.max_records.saturating_mul(RECORD_BYTES));
    if end < min_raw_bytes {
        return Err(SnapshotError::NoUsablePrefix);
    }
    let set = Builder::new(limits.max_scratch_bytes)
        .prepare(additions(&raw[..end]), min_raw_bytes.div_ceil(RECORD_BYTES))?;
    if set.encoded_len() > MAX_IMAGE_BYTES {
        return Err(SnapshotError::ImageTooLarge);
    }
    Ok(PreparedSnapshot { set })
}

/// Owns the sorted members. The image is allocated only by `encode`.
pub struct PreparedSnapshot {
    set: PreparedSet,
}

impl PreparedSnapshot {
    /// First uncovered byte in the original log, counting duplicate additions.
    pub fn raw_end(&self) -> usize {
        self.set.input_count * RECORD_BYTES
    }
    /// Exact number of bytes needed for the complete image.
    pub fn encoded_len(&self) -> usize {
        self.set.encoded_len()
    }

    /// A dense block can still fail here. Discard the candidate on error.
    pub fn encode(self) -> Result<Vec<u8>, SnapshotError> {
        let mut image = vec![0; self.encoded_len()];
        self.set.encode_into_zeroed(&mut image)?;
        Ok(image)
    }
}

/// Check the cursor and validate the complete section in place. The caller
/// verifies the transfer digest, file identity and authorized file size.
pub fn decode_v1(image: &[u8], raw_end: u64) -> Result<SnapshotView<'_>, SnapshotError> {
    if raw_end == 0 || !raw_end.is_multiple_of(RECORD_BYTES as u64) {
        return Err(SnapshotError::InvalidImage);
    }
    let view = validate(image).map_err(|_| SnapshotError::InvalidImage)?;
    if view.layout.count as u64 > raw_end / RECORD_BYTES as u64 {
        return Err(SnapshotError::InvalidImage);
    }
    Ok(SnapshotView(view))
}

/// An exact set borrowed from a validated v1 image.
pub struct SnapshotView<'a>(EfView<'a>);

impl SnapshotView<'_> {
    pub fn member_count(&self) -> usize {
        self.0.layout.count
    }
    pub fn contains(&self, key: &[u8; 8]) -> bool {
        decode(key).is_some_and(|rank| self.0.contains(rank))
    }
    /// Yield canonical keys in rank order without materializing a table.
    pub fn keys(&self) -> impl Iterator<Item = [u8; 8]> + '_ {
        self.0.ranks().map(encode)
    }
    pub(crate) fn into_layout(self) -> Ef {
        self.0.layout
    }
}

pub(crate) fn validate(image: &[u8]) -> io::Result<EfView<'_>> {
    if image.len() > MAX_IMAGE_BYTES {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            SnapshotError::ImageTooLarge,
        ));
    }
    EfView::validate(image)
}

/// A complete v1 count must fit in its low four bytes and imply the given image size.
#[doc(hidden)]
pub fn matches_v1_prefix(prefix: &[u8], total: u64) -> bool {
    total <= MAX_IMAGE_BYTES as u64
        && prefix.get(4..V1_COUNT_BYTES) == Some(&[0; 4])
        && Ef::section_layout(prefix, total).is_ok()
}

/// For a split count, check whether its available bytes could describe an image
/// of this size. The v1 layout grows with the member count.
#[doc(hidden)]
pub fn matches_partial_v1_count(prefix: &[u8], total: u64) -> bool {
    if prefix.is_empty() || prefix.len() >= V1_COUNT_BYTES || total > MAX_IMAGE_BYTES as u64 {
        return false;
    }
    let mut low = 1;
    let mut high = total as usize; // V1 needs at least one byte per member within this cap.
    while low <= high {
        let count = low + (high - low) / 2;
        let Ok(layout) = Ef::layout(count, V1_COUNT_BYTES) else {
            return false;
        };
        match (layout.end as u64).cmp(&total) {
            std::cmp::Ordering::Less => low = count + 1,
            std::cmp::Ordering::Greater => high = count - 1,
            std::cmp::Ordering::Equal => return (count as u64).to_le_bytes().starts_with(prefix),
        }
    }
    false
}
