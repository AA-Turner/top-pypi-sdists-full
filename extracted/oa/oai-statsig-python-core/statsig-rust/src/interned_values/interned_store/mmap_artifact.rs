use std::{fs::Metadata, path::Path, time::UNIX_EPOCH};

use crate::StatsigErr;

use super::{
    InternedStore, committed_mmap_paths,
    mmap_manifest::{MmapV2Publication, direct, select_publication},
    previous_mmap_path,
};

/// Describes the interned mmap artifacts linked at the SDK-owned location.
///
/// This intentionally omits the SDK key, filesystem path, and platform-specific
/// file identity used to validate publication.
#[non_exhaustive]
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum MmapArtifactState {
    /// No publication is linked at the SDK-owned location.
    Missing,
    /// The V2 artifact and manifest identities match.
    CommittedV2,
    /// A V3-only manifest selects a compatible archive of the published length.
    CommittedV3,
    /// The V2 artifact and manifest do not form a committed identity, so
    /// readers must retry.
    IncompleteV2,
    /// Publication validation failed.
    Invalid,
}

impl MmapArtifactState {
    /// Returns a stable, bounded label suitable for telemetry.
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Missing => "missing",
            Self::CommittedV2 => "committed_v2",
            Self::CommittedV3 => "committed_v3",
            Self::IncompleteV2 => "incomplete_v2",
            Self::Invalid => "invalid",
        }
    }
}

/// Safe metadata for an SDK-owned interned mmap artifact.
///
/// Byte counts cover the selected interned archive, manifest, and evaluator archive.
/// Archive validation here checks publication metadata. Readers validate the
/// payload when loading it. State and format reflect the publication
/// observed during inspection. Linked file sizes and modification times are
/// best-effort and may span a concurrent atomic publication. Filesystem
/// capacity is best-effort and is omitted on unsupported platforms or when the
/// backing filesystem cannot be inspected.
#[non_exhaustive]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct MmapArtifactSnapshot {
    pub state: MmapArtifactState,
    /// Format of the committed artifact. Unavailable or
    /// invalid artifacts report `None`.
    pub format_version: Option<u32>,
    pub v2_bytes: Option<u64>,
    pub v3_bytes: Option<u64>,
    pub manifest_bytes: Option<u64>,
    pub total_linked_bytes: u64,
    pub linked_file_count: u64,
    /// Newest whole-second modification timestamp among the linked files.
    pub newest_linked_modified_unix_seconds: Option<u64>,
    pub filesystem_capacity_bytes: Option<u64>,
    pub filesystem_available_bytes: Option<u64>,
}

impl InternedStore {
    /// Inspects the SDK-owned artifact without exposing its derived path or file
    /// identity.
    ///
    /// V2 state uses the same committed-manifest identity validation as
    /// `preload_mmap`. The snapshot is informational and does not map or parse
    /// the archived config payload.
    pub fn inspect_mmap_artifact(sdk_key: &str) -> Result<MmapArtifactSnapshot, StatsigErr> {
        let (manifest_path, v2_path) = committed_mmap_paths(sdk_key, None);
        let mut v3 = None;
        let (publication, _, version) =
            select_publication(&manifest_path, &v2_path, sdk_key, None, |raw| {
                v3 = direct::inspect(raw, &manifest_path, sdk_key)?;
                Ok(())
            })?;
        let manifest_metadata = metadata_if_linked(&manifest_path)?;

        let (state, format_version, committed_v2_metadata) = match publication {
            MmapV2Publication::V3Only if v3.as_ref().is_some_and(|v3| v3.committed_v3_only) => (
                MmapArtifactState::CommittedV3,
                Some(crate::interned_values::mmap_data_v3::MmapDataV3::FORMAT_VERSION),
                None,
            ),
            MmapV2Publication::V3Only => (MmapArtifactState::Invalid, None, None),
            MmapV2Publication::Absent => (MmapArtifactState::Missing, None, None),
            MmapV2Publication::Committed { file, .. } => {
                let metadata = file
                    .metadata()
                    .map_err(|error| StatsigErr::FileError(error.to_string()))?;
                (
                    MmapArtifactState::CommittedV2,
                    Some(version),
                    Some(metadata),
                )
            }
            MmapV2Publication::Incomplete => (MmapArtifactState::IncompleteV2, None, None),
            MmapV2Publication::Invalid(_) => (MmapArtifactState::Invalid, None, None),
        };

        let mut v2_metadata = match committed_v2_metadata {
            Some(metadata) => Some(metadata),
            None => metadata_if_linked(&v2_path)?,
        };
        if v2_metadata.is_none() {
            if let Some((_, path)) = previous_mmap_path(sdk_key, &v2_path) {
                v2_metadata = metadata_if_linked(&path)?;
            }
        }
        let v2_bytes = v2_metadata.as_ref().map(Metadata::len);
        let files = v3.map(|v| v.files).unwrap_or_default();
        let v3_bytes = (!files.is_empty()).then(|| files.iter().map(Metadata::len).sum());
        let manifest_bytes = manifest_metadata.as_ref().map(Metadata::len);
        let total_linked_bytes = [v2_bytes, v3_bytes, manifest_bytes]
            .into_iter()
            .flatten()
            .fold(0_u64, u64::saturating_add);
        let linked_file_count = (files.len()
            + usize::from(v2_bytes.is_some())
            + usize::from(manifest_bytes.is_some())) as u64;
        let newest_linked_modified_unix_seconds = files
            .iter()
            .chain(v2_metadata.iter())
            .chain(manifest_metadata.iter())
            .filter_map(modified_unix_seconds)
            .max();
        let (filesystem_capacity_bytes, filesystem_available_bytes) = manifest_path
            .parent()
            .map(filesystem_space)
            .unwrap_or((None, None));

        Ok(MmapArtifactSnapshot {
            state,
            format_version,
            v2_bytes,
            v3_bytes,
            manifest_bytes,
            total_linked_bytes,
            linked_file_count,
            newest_linked_modified_unix_seconds,
            filesystem_capacity_bytes,
            filesystem_available_bytes,
        })
    }
}

pub(super) fn metadata_if_linked(path: &Path) -> Result<Option<Metadata>, StatsigErr> {
    match path.metadata() {
        Ok(metadata) => Ok(Some(metadata)),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(error) => Err(StatsigErr::FileError(error.to_string())),
    }
}

fn modified_unix_seconds(metadata: &Metadata) -> Option<u64> {
    metadata
        .modified()
        .ok()?
        .duration_since(UNIX_EPOCH)
        .ok()
        .map(|duration| duration.as_secs())
}

#[cfg(any(unix, windows))]
fn filesystem_space(path: &Path) -> (Option<u64>, Option<u64>) {
    fs4::statvfs(path)
        .map(|stats| (Some(stats.total_space()), Some(stats.available_space())))
        .unwrap_or((None, None))
}

#[cfg(not(any(unix, windows)))]
fn filesystem_space(_path: &Path) -> (Option<u64>, Option<u64>) {
    (None, None)
}
