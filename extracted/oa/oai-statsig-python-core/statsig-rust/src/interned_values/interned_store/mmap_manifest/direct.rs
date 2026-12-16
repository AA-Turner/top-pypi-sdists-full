//! The manifest for an SDK key selects a V3 snapshot stored in a single
//! archive or in a main archive and numbered config parts.
//!
//! The writer installs the files before replacing the manifest. On first
//! mapping, the reader checks file lengths, digests and archive structure
//! across the whole set. A process can accept one generation per key.

use std::{
    fs::File,
    io::Read,
    path::{Path, PathBuf},
    sync::{Arc, OnceLock},
    time::{Duration, SystemTime, UNIX_EPOCH},
};

use memmap2::Mmap;
use ouroboros::self_referencing;
use parking_lot::{Mutex, MutexGuard};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

use super::{MAX_MMAP_MANIFEST_BYTES, MmapArtifactIdentity};
use crate::{
    StatsigErr,
    evaluation::evaluator_value::EvaluatorArrayKeyMode,
    hashing,
    interned_values::{
        interned_store::{
            MmapPreloadFormat, MmapPreloadOptions, MmapPreloadReport, MmapProjectId,
            MmapSyncCursor, add_committed_mmap_project, evaluator_value_hash,
            mmap_manifest_path_for_sdk_key, v2_preload_builder,
        },
        mmap_data_v3::{ArchivedConfigPart, ArchivedMmapDataV3, MmapDataV3},
    },
    specs_adapter::remote_config_value_hydrator::PublishedValueIndex,
    specs_response::{
        proto_specs::{SpecsFieldChecksums, VerifiedRemoteConfigValues},
        spec_types::SpecsResponseFull,
    },
};

const MAX_ARCHIVE_BYTES: u64 = 1 << 30;

mod parts;
use parts::{FileReference, StagedFile, part_path};

#[derive(Deserialize, Serialize)]
struct Metadata {
    #[serde(default, skip_serializing_if = "is_primary")]
    alternate: bool,
    version: u32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    hash_fingerprint: Option<[u8; 32]>,
    sdk_key_hash: [u8; 32],
    specs_url_hash: Option<[u8; 32]>,
    published_at_ms: u64,
    len: u64,
    sha256: [u8; 32],
}

#[serde_with::serde_as]
#[derive(Deserialize, Serialize)]
pub(super) struct DirectReference {
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    files: Vec<FileReference>,
    metadata: Metadata,
    // Bind the V2 identity, or its absence, to this evaluator archive.
    metadata_sha256: [u8; 32],
    // Older readers hash Metadata with their own schema. Keep this optional
    // capability outside it and bind it to the same verified publication.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    #[serde_as(deserialize_as = "serde_with::DefaultOnError")]
    session_update_modes_for: Option<[u8; 32]>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    #[serde_as(deserialize_as = "serde_with::DefaultOnError")]
    cursor: Option<CommittedCursor>,
}

// Kept outside Metadata so older readers can still verify their original digest.
#[derive(Deserialize, Serialize)]
struct CommittedCursor {
    checksum: Option<String>,
    sha256: [u8; 32],
}

impl CommittedCursor {
    fn digest(archive_sha256: &[u8; 32], lcut: u64, checksum: Option<&str>) -> [u8; 32] {
        let mut digest = Sha256::new();
        // Republishing identical specs can change the timestamp or V2 file identity.
        // The archive digest identifies the source snapshot across those changes.
        digest.update(archive_sha256);
        digest.update(lcut.to_le_bytes());
        digest.update([u8::from(checksum.is_some())]);
        digest.update(checksum.unwrap_or_default().as_bytes());
        digest.finalize().into()
    }
}

/// Split slots count the main archive and config files. Single files have no parts.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(in crate::interned_values::interned_store) struct ArchiveSlot {
    pub(super) alternate: bool,
    parts: usize,
}

impl DirectReference {
    pub(super) fn slot(&self) -> ArchiveSlot {
        ArchiveSlot {
            alternate: self.metadata.alternate,
            parts: if self.split() { self.files.len() } else { 0 },
        }
    }

    pub(super) fn split(&self) -> bool {
        self.files.len() > 1
    }

    fn preserves_session_update_mode(&self) -> bool {
        self.session_update_modes_for == Some(self.metadata_sha256)
    }
}

#[derive(Deserialize)]
struct Manifest {
    v2: Option<MmapArtifactIdentity>,
    #[serde(alias = "v3_split")]
    v3: DirectReference,
}

impl Metadata {
    fn matches_project(&self, key: &str) -> bool {
        self.sdk_key_hash == MmapProjectId::for_sdk_key(key).sdk_key_hash
    }
}

impl DirectReference {
    fn slot_for_writer(&self, key: &str) -> Result<ArchiveSlot, StatsigErr> {
        if !self.metadata.matches_project(key) {
            return Err(StatsigErr::InvalidOperation(
                "Mmap publication belongs to a different SDK key".into(),
            ));
        }
        Ok(self.slot())
    }

    fn is_compatible(&self) -> bool {
        let meta = &self.metadata;
        if meta.version != MmapDataV3::FORMAT_VERSION
            || meta.hash_fingerprint != Some(hash_fingerprint())
        {
            return false;
        }
        if self.files.is_empty() {
            // Earlier single-file manifests describe the file entirely in metadata.
            return (1..=MAX_ARCHIVE_BYTES).contains(&meta.len);
        }
        self.files.len() <= parts::MAX_FILES
            && self
                .files
                .iter()
                .all(|file| (1..=MAX_ARCHIVE_BYTES).contains(&file.len))
            && self
                .files
                .iter()
                .try_fold(0u64, |sum, f| sum.checked_add(f.len))
                == Some(meta.len)
            && parts::generation(&self.files) == meta.sha256
    }

    // Derive paths from the key and slot. Never open a path supplied by a manifest.
    fn members(&self, path: &Path) -> Result<Vec<(PathBuf, u64, [u8; 32])>, StatsigErr> {
        if self.files.is_empty() {
            return Ok(vec![(
                archive_path(path, self.metadata.alternate),
                self.metadata.len,
                self.metadata.sha256,
            )]);
        }
        self.files
            .iter()
            .enumerate()
            .map(|(index, file)| {
                let expected = if self.split() {
                    part_path(path, self.metadata.alternate, index)
                } else {
                    archive_path(path, self.metadata.alternate)
                };
                if expected.file_name().and_then(|n| n.to_str()) != Some(file.name.as_str()) {
                    return Err(StatsigErr::SerializationError(
                        "Unexpected evaluator part name".into(),
                    ));
                }
                Ok((expected, file.len, file.sha256))
            })
            .collect()
    }

    fn inspect_files(&self, path: &Path) -> Result<(Vec<std::fs::Metadata>, bool), StatsigErr> {
        let mut linked = Vec::new();
        let mut complete = true;
        let Ok(members) = self.members(path) else {
            return Ok((linked, false));
        };
        for (path, len, _) in members {
            if let Some(file) = super::super::mmap_artifact::metadata_if_linked(&path)? {
                complete &= file.is_file() && file.len() == len;
                linked.push(file);
            } else {
                complete = false;
            }
        }
        Ok((linked, complete))
    }
}

fn is_primary(alternate: &bool) -> bool {
    !alternate
}

pub(super) fn archive_path(manifest: &Path, alternate: bool) -> PathBuf {
    manifest.with_extension(if alternate {
        "alternate.v3.mmap"
    } else {
        "v3.mmap"
    })
}

// Only retire files after committing the new manifest. Derive every path locally.
pub(super) fn retire_unused(
    path: &Path,
    active: Option<ArchiveSlot>,
    previous: Option<ArchiveSlot>,
) {
    for alternate in [false, true] {
        let keep = active.filter(|slot| slot.alternate == alternate);
        if keep.is_none_or(|slot| slot.parts > 0) {
            let _ = std::fs::remove_file(archive_path(path, alternate));
        }
        let first = keep.map_or(0, |slot| slot.parts);
        let recorded = previous
            .filter(|slot| slot.alternate == alternate)
            .map_or(0, |slot| slot.parts);
        for index in first..parts::MAX_FILES {
            // Visit every recorded part, even across gaps. Beyond the recorded
            // set, an interrupted write may have left a contiguous run of files.
            if std::fs::remove_file(part_path(path, alternate, index)).is_err() && index >= recorded
            {
                break;
            }
        }
    }
}

pub(in crate::interned_values::interned_store) struct StagedArchive {
    files: Vec<StagedFile>,
    metadata: Metadata,
    lcut: u64,
    checksum: Option<String>,
}

#[derive(Clone, Copy)]
pub(crate) struct MmapPublication {
    pub(crate) project: MmapProjectId,
    pub(crate) published_at_ms: u64,
    preserves_session_update_mode: bool,
    max_age: Option<Duration>,
}

impl MmapPublication {
    pub(crate) fn supports_session_mode(&self, required: bool) -> bool {
        !required || self.preserves_session_update_mode
    }

    pub(crate) fn expired(&self, worker_limit: Option<Duration>) -> bool {
        let limit = match (self.max_age, worker_limit) {
            (None, None) => return false,
            (Some(limit), None) | (None, Some(limit)) => limit,
            (Some(parent), Some(worker)) => parent.min(worker),
        };
        UNIX_EPOCH
            .checked_add(Duration::from_millis(self.published_at_ms))
            .and_then(|published| published.elapsed().ok())
            .is_none_or(|age| age > limit)
    }
}

pub(crate) struct DirectMmapSnapshot {
    mapping: &'static PinnedArchive,
    pub(crate) specs: SpecsResponseFull,
    pub(crate) field_checksums: SpecsFieldChecksums,
    pub(crate) publication: MmapPublication,
    pub(crate) verified_remote_values: VerifiedRemoteConfigValues,
}

fn file_error(error: std::io::Error) -> StatsigErr {
    StatsigErr::FileError(error.to_string())
}

fn url_hash(url: Option<&str>) -> Option<[u8; 32]> {
    url.map(|s| Sha256::digest(s.as_bytes()).into())
}

// V3 stores hashes for interned bytes, dynamic strings, evaluator targets and
// JSON returnables. The SDK hash still depends on the build target.
fn hash_fingerprint() -> [u8; 32] {
    const SAMPLE: &str = "statsig-evaluator-mmap-hash-compatibility-probe-for-published-values";
    let mut digest = Sha256::new();
    digest.update(usize::BITS.to_le_bytes());
    // The writer also caches lowercase strings and normalized array keys.
    let (major, minor, patch) = char::UNICODE_VERSION;
    digest.update([major, minor, patch]);
    for len in [1, 5, 12, 24, 48, SAMPLE.len()] {
        let text = &SAMPLE[..len];
        digest.update(hashing::hash_one(text.as_bytes()).to_le_bytes());
        digest.update(hashing::ahash_str(text).to_le_bytes());
    }
    digest.update(
        evaluator_value_hash(SAMPLE.as_bytes(), EvaluatorArrayKeyMode::ExactCase).to_le_bytes(),
    );
    digest.update(hashing::hash_u64_slice(&[1, 0x0123_4567_89ab_cdef]).to_le_bytes());
    digest.finalize().into()
}

fn metadata_hash(
    metadata: &Metadata,
    v2: Option<&MmapArtifactIdentity>,
) -> Result<[u8; 32], StatsigErr> {
    let bytes = serde_json::to_vec(&(metadata, v2))
        .map_err(|e| StatsigErr::SerializationError(e.to_string()))?;
    Ok(Sha256::digest(bytes).into())
}

impl StagedArchive {
    pub(in crate::interned_values::interned_store) fn new(
        specs: &SpecsResponseFull,
        verified: &VerifiedRemoteConfigValues,
        sdk_key: &str,
        source_url: Option<&str>,
    ) -> Result<Self, StatsigErr> {
        Self::with_limit(specs, verified, sdk_key, source_url, MAX_ARCHIVE_BYTES)
    }

    fn with_limit(
        specs: &SpecsResponseFull,
        verified: &VerifiedRemoteConfigValues,
        sdk_key: &str,
        source_url: Option<&str>,
        limit: u64,
    ) -> Result<Self, StatsigErr> {
        if !MmapDataV3::supports_response_format(specs.response_format.as_deref()) {
            return Err(StatsigErr::InvalidOperation(
                "Unsupported evaluator snapshot format".into(),
            ));
        }
        let files = parts::stage(
            &mmap_manifest_path_for_sdk_key(sdk_key),
            MmapDataV3::from_specs(specs, verified)?,
            limit,
        )?;
        let metadata = Metadata {
            alternate: false,
            version: MmapDataV3::FORMAT_VERSION,
            hash_fingerprint: Some(hash_fingerprint()),
            sdk_key_hash: MmapProjectId::for_sdk_key(sdk_key).sdk_key_hash,
            specs_url_hash: url_hash(source_url),
            published_at_ms: 0,
            len: files.iter().map(|f| f.len).sum(),
            sha256: files[0].sha256,
        };
        Ok(Self {
            files,
            metadata,
            lcut: specs.time,
            checksum: specs.checksum.clone().filter(|s| !s.is_empty()),
        })
    }

    pub(super) fn publish(
        mut self,
        path: &Path,
        v2: Option<&MmapArtifactIdentity>,
        alternate: bool,
    ) -> Result<DirectReference, StatsigErr> {
        self.metadata.published_at_ms = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .ok()
            .and_then(|d| d.as_millis().try_into().ok())
            .ok_or_else(|| StatsigErr::InvalidOperation("Invalid mmap publication clock".into()))?;
        // Under the per-key writer lock, replace only the slot the committed
        // manifest does not reference.
        self.metadata.alternate = alternate;
        let split = self.files.len() > 1;
        let mut files = Vec::with_capacity(self.files.len());
        for (index, file) in self.files.into_iter().enumerate() {
            let dest = if split {
                part_path(path, alternate, index)
            } else {
                archive_path(path, alternate)
            };
            files.push(FileReference {
                name: dest.file_name().unwrap().to_string_lossy().into_owned(),
                len: file.len,
                sha256: file.sha256,
            });
            file.file.persist(dest).map_err(|e| file_error(e.error))?;
        }
        self.metadata.sha256 = parts::generation(&files);
        let metadata_sha256 = metadata_hash(&self.metadata, v2)?;
        // The cursor is optional. Leave room in the bounded manifest even if
        // every checksum byte needs six bytes of JSON escaping.
        let cursor = (self.checksum.as_ref().map_or(0, String::len)
            <= MAX_MMAP_MANIFEST_BYTES / 12)
            .then(|| CommittedCursor {
                sha256: CommittedCursor::digest(
                    &self.metadata.sha256,
                    self.lcut,
                    self.checksum.as_deref(),
                ),
                checksum: self.checksum,
            });
        Ok(DirectReference {
            files,
            metadata: self.metadata,
            metadata_sha256,
            session_update_modes_for: Some(metadata_sha256),
            cursor,
        })
    }
}

#[self_referencing]
struct Mapping {
    bytes: Mmap,
    #[borrows(bytes)]
    archive: &'this ArchivedMmapDataV3,
}

#[self_referencing]
struct ConfigMapping {
    bytes: Mmap,
    #[borrows(bytes)]
    archive: &'this ArchivedConfigPart<'static>,
}

struct PinnedArchive {
    key: [u8; 32],
    digest: [u8; 32],
    mapping: Mapping,
    configs: Vec<ConfigMapping>,
    // Shared by all candidates for this key. Only a successful read wins.
    accepted_digest: Arc<OnceLock<[u8; 32]>>,
}

// Evaluated values can outlive the SDK that returned them. The existing evaluator's
// archived handles require stable addresses for the process lifetime. Retain at most
// one accepted generation per key and 64 mappings total, including rejected candidates.
static MAPPINGS: [OnceLock<PinnedArchive>; 64] = [const { OnceLock::new() }; 64];
fn free_mappings() -> usize {
    MAPPINGS.len()
        - MAPPINGS
            .iter()
            .filter_map(OnceLock::get)
            .map(|m| 1 + m.configs.len())
            .sum::<usize>()
}

static INSTALL: Mutex<()> = Mutex::new(());

enum ArchiveMapping {
    Pinned(&'static PinnedArchive),
    New(PinnedArchive),
}

struct Candidate {
    publication: MmapPublication,
    mapping: ArchiveMapping,
}

impl Candidate {
    fn pin(self) -> Result<(&'static PinnedArchive, MmapPublication), StatsigErr> {
        let pinned = match self.mapping {
            ArchiveMapping::Pinned(existing) => existing,
            ArchiveMapping::New(archive) => {
                let slot = MAPPINGS
                    .iter()
                    .find(|slot| slot.get().is_none())
                    .ok_or_else(unavailable)?;
                slot.get_or_init(|| archive)
            }
        };
        Ok((pinned, self.publication))
    }

    fn materialize(self) -> Result<DirectMmapSnapshot, StatsigErr> {
        let (pinned, publication) = self.pin()?;
        pinned.materialize(publication)
    }
}

impl PinnedArchive {
    fn materialize(
        &'static self,
        publication: MmapPublication,
    ) -> Result<DirectMmapSnapshot, StatsigErr> {
        let (mut specs, field_checksums, mut verified_remote_values) =
            self.mapping.borrow_archive().materialize()?;
        specs
            .dynamic_configs
            .0
            .reserve(self.configs.iter().map(|m| m.borrow_archive().len()).sum());
        for config in &self.configs {
            config
                .borrow_archive()
                .attach(&mut specs.dynamic_configs, &mut verified_remote_values)?;
        }
        Ok(DirectMmapSnapshot {
            specs,
            field_checksums,
            verified_remote_values,
            publication,
            mapping: self,
        })
    }

    fn accept(&self) -> bool {
        *self.accepted_digest.get_or_init(|| self.digest) == self.digest
    }
}

fn unavailable() -> StatsigErr {
    StatsigErr::InvalidOperation(
        "No compatible evaluator mmap publication or free mapping slot".into(),
    )
}

fn open(path: &Path) -> Result<Option<File>, StatsigErr> {
    match File::open(path) {
        Ok(f) => Ok(Some(f)),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(e) => Err(file_error(e)),
    }
}

fn read_manifest_bytes(path: &Path) -> Result<Option<Vec<u8>>, StatsigErr> {
    let Some(file) = open(path)? else {
        return Ok(None);
    };
    let mut raw = Vec::new();
    file.take(MAX_MMAP_MANIFEST_BYTES as u64 + 1)
        .read_to_end(&mut raw)
        .map_err(file_error)?;
    Ok(Some(raw))
}

fn read_manifest(path: &Path) -> Result<Option<Manifest>, StatsigErr> {
    let Some(raw) = read_manifest_bytes(path)? else {
        return Ok(None);
    };
    parse_manifest(&raw)
}

fn parse_manifest(raw: &[u8]) -> Result<Option<Manifest>, StatsigErr> {
    if raw.len() > MAX_MMAP_MANIFEST_BYTES {
        return Ok(None);
    }
    let Ok(manifest) = serde_json::from_slice::<Manifest>(raw) else {
        return Ok(None);
    };
    if metadata_hash(&manifest.v3.metadata, manifest.v2.as_ref())? != manifest.v3.metadata_sha256 {
        return Ok(None);
    }
    Ok(Some(manifest))
}

pub(in crate::interned_values::interned_store) struct InspectedV3 {
    pub(in crate::interned_values::interned_store) files: Vec<std::fs::Metadata>,
    pub(in crate::interned_values::interned_store) committed_v3_only: bool,
}

pub(in crate::interned_values::interned_store) fn inspect(
    raw: &[u8],
    path: &Path,
    key: &str,
) -> Result<Option<InspectedV3>, StatsigErr> {
    let Some(manifest) = parse_manifest(raw)? else {
        return Ok(None);
    };
    if !manifest.v3.metadata.matches_project(key) || !manifest.v3.is_compatible() {
        return Ok(None);
    }
    let (files, complete) = manifest.v3.inspect_files(path)?;
    let committed_v3_only = manifest.v2.is_none() && complete;
    Ok(Some(InspectedV3 {
        files,
        committed_v3_only,
    }))
}

pub(super) fn is_v3_only_manifest(raw: &[u8]) -> Result<bool, StatsigErr> {
    Ok(parse_manifest(raw)?.is_some_and(|manifest| manifest.v2.is_none()))
}

pub(in crate::interned_values::interned_store) struct FetchPlan {
    pub(in crate::interned_values::interned_store) cursor: Option<MmapSyncCursor>,
    pub(in crate::interned_values::interned_store) floor: u64,
    pub(in crate::interned_values::interned_store) previous_v3: Option<ArchiveSlot>,
}

// The per-key lock keeps the generation and selected slot stable until commit.
pub(in crate::interned_values::interned_store) fn conditional_fetch(
    key: &str,
    source_url: Option<&str>,
    formats: super::super::mmap_writer::WriteFormats,
    previous: Option<&MmapSyncCursor>,
) -> Result<FetchPlan, StatsigErr> {
    use super::super::{mmap_v2_path_for_sdk_key, mmap_writer::WriteFormats, previous_mmap_path};

    #[derive(Deserialize)]
    struct Publication<'a> {
        #[serde(default, borrow)]
        format_version: Option<&'a serde_json::value::RawValue>,
        #[serde(default, borrow)]
        session_update_modes: Option<&'a serde_json::value::RawValue>,
        v2: Option<MmapArtifactIdentity>,
        #[serde(default, borrow, alias = "v3_split")]
        v3: Option<&'a serde_json::value::RawValue>,
        lcut: Option<u64>,
    }

    let path = mmap_manifest_path_for_sdk_key(key);
    let mut plan = FetchPlan {
        cursor: None,
        floor: previous.map_or(0, |cursor| cursor.lcut),
        previous_v3: None,
    };
    let Some(raw) = read_manifest_bytes(&path)? else {
        // Legacy V2 callers may supply a cursor without a local publication.
        plan.cursor = previous.filter(|_| formats == WriteFormats::V2).cloned();
        return Ok(plan);
    };
    if raw.len() > MAX_MMAP_MANIFEST_BYTES {
        return Ok(plan);
    }
    let Ok(publication) = serde_json::from_slice::<Publication>(&raw) else {
        // V3 readers ignore top-level writer fields such as lcut. Preserve
        // their selected slot even if one of those fields needs repair.
        if let Some(manifest) = parse_manifest(&raw)?.filter(|m| m.v3.metadata.len != 0) {
            plan.previous_v3 = Some(manifest.v3.slot_for_writer(key)?);
        }
        return Ok(plan);
    };
    let committed_formats = match (publication.v2.is_some(), publication.v3.is_some()) {
        (true, false) => WriteFormats::V2,
        (true, true) => WriteFormats::Dual,
        (false, true) => WriteFormats::V3,
        (false, false) => return Ok(plan),
    };
    // V3 readers ignore the V2 format marker. If it is damaged, keep the
    // generation floor from the surviving archive and fetch full specs to repair it.
    let current_version = crate::interned_values::INTERNED_MMAP_FORMAT_VERSION;
    let format_version = publication
        .format_version
        .map_or(Some(current_version), |value| {
            serde_json::from_str::<u32>(value.get()).ok()
        });
    let mut use_cursor = committed_formats == formats && format_version.is_some();
    let lcut = publication.lcut.unwrap_or_default();
    // A matching V2 protects the generation even if the optional V3 reference
    // cannot be decoded or verified. A full fetch can then repair V3.
    if let Some(identity) = &publication.v2 {
        let matches = |path: &Path| -> Result<bool, StatsigErr> {
            let linked = open(path)?
                .as_ref()
                .map(MmapArtifactIdentity::from_file)
                .transpose()?;
            Ok(linked.as_ref() == Some(identity))
        };
        let current = mmap_v2_path_for_sdk_key(key);
        let current_matches = matches(&current)?;
        // A previous layout still establishes the generation floor. Fetch full
        // specs to upgrade it even if the source cursor has not changed.
        if current_matches
            || previous_mmap_path(key, &current)
                .map(|(_, path)| matches(&path))
                .transpose()?
                .unwrap_or(false)
        {
            plan.floor = plan.floor.max(lcut);
        }
        use_cursor &= current_matches
            && format_version == Some(current_version)
            && publication
                .session_update_modes
                .is_some_and(|value| value.get() == "true");
    }
    if let Some(raw_v3) = publication.v3 {
        let Ok(reference) = serde_json::from_str::<DirectReference>(raw_v3.get()) else {
            return Ok(plan);
        };
        let meta = &reference.metadata;
        if meta.len == 0
            || metadata_hash(meta, publication.v2.as_ref())? != reference.metadata_sha256
        {
            return Ok(plan);
        }
        plan.previous_v3 = Some(reference.slot_for_writer(key)?);
        let (_, matches) = reference.inspect_files(&path)?;
        if matches {
            plan.floor = plan.floor.max(lcut);
        }
        // An incompatible archive still establishes the committed generation.
        // Fetch full specs so this build can publish a compatible replacement.
        use_cursor &= matches
            && reference.is_compatible()
            && meta.specs_url_hash == url_hash(source_url)
            && reference.preserves_session_update_mode();
        if use_cursor && previous.is_some() {
            // Another publisher may have committed a different checksum at the same LCUT.
            // Request and resolve changes against the archive currently selected on disk.
            plan.cursor = reference.cursor.and_then(|cursor| {
                let lcut = publication.lcut?;
                let digest =
                    CommittedCursor::digest(&meta.sha256, lcut, cursor.checksum.as_deref());
                (digest == cursor.sha256).then_some(MmapSyncCursor {
                    lcut,
                    checksum: cursor.checksum,
                })
            });
        }
    } else if use_cursor {
        plan.cursor = previous.cloned();
    }
    Ok(plan)
}

// Check the same manifest bytes used to select V2. A rejected V3 reference,
// including a malformed or null entry, must never look like a V2-only publication.
fn require_v2_only(raw: &[u8]) -> Result<(), StatsigErr> {
    let fields: std::collections::BTreeMap<String, &serde_json::value::RawValue> =
        serde_json::from_slice(raw).map_err(|_| unavailable())?;
    if fields.contains_key("v3") || fields.contains_key("v3_split") {
        return Err(StatsigErr::InvalidOperation(
            "Manifest lists V3 but evaluator preload failed".into(),
        ));
    }
    Ok(())
}

/// Hold the install lock from file selection through batch registration.
///
/// Pin V3 files before indexing because results can borrow their contents
/// even after the SDK is dropped. A failed batch registers no keys, but
/// files already pinned still count toward the process-wide 64-file limit.
pub(crate) struct MmapPreloadBatch {
    _install: MutexGuard<'static, ()>,
}

#[derive(Clone, Copy)]
pub(crate) enum PreloadMode<'a> {
    Bootstrap(Option<Duration>),
    Interned(&'a MmapPreloadOptions, Option<&'a Path>),
}

impl MmapPreloadBatch {
    pub(crate) fn lock() -> Self {
        Self {
            _install: INSTALL.lock(),
        }
    }

    pub(crate) fn preload(
        &self,
        required: &[&str],
        optional: &[&str],
        mode: PreloadMode<'_>,
    ) -> Result<(Vec<DirectMmapSnapshot>, MmapPreloadReport), StatsigErr> {
        let (max_age, options, directory) = match mode {
            PreloadMode::Bootstrap(age) => (age, &MmapPreloadOptions::default(), None),
            PreloadMode::Interned(options, directory) => (None, options, directory),
        };
        let mut projects: Vec<MmapProjectId> = Vec::new();
        let mut free_slots = free_mappings();
        let mut interned = None;
        let mut stage = |key: &str, allow_v2: bool| {
            let project = MmapProjectId::for_sdk_key(key);
            if projects.iter().any(|id| id.aliases_artifact(project)) {
                return Err(StatsigErr::InvalidOperation(
                    "Duplicate or colliding evaluator mmap SDK key identifier".into(),
                ));
            }
            let candidate = prepare(key, false, max_age, free_slots, directory)?;
            if let Some(candidate) = &candidate {
                if let ArchiveMapping::New(new) = &candidate.mapping {
                    free_slots -= 1 + new.configs.len();
                }
            } else if allow_v2 {
                let builder = match &mut interned {
                    Some(builder) => builder,
                    None => interned.insert(v2_preload_builder()?),
                };
                add_committed_mmap_project(builder, key, directory, require_v2_only)?;
            } else {
                return Err(unavailable());
            }
            projects.push(project);
            Ok(candidate)
        };

        let mut staged = Vec::new();
        let mut required_formats = Vec::with_capacity(required.len());
        for key in required {
            if let Some(candidate) = stage(key, true)? {
                staged.push(candidate);
                required_formats.push(MmapPreloadFormat::V3);
            } else {
                required_formats.push(MmapPreloadFormat::V2);
            }
        }
        let mut archives = self.materialize_required(staged)?;
        // An optional miss only needs space for its error.
        let optional = optional
            .iter()
            .map(|key| {
                stage(key, matches!(mode, PreloadMode::Interned(..)))?
                    .map(|candidate| candidate.materialize().map(Box::new))
                    .transpose()
            })
            .collect::<Vec<_>>();

        // Recheck age after indexing all snapshots and before accepting any generation.
        if archives
            .iter()
            .any(|archive| archive.publication.expired(None))
        {
            return Err(unavailable());
        }
        let optional_formats = optional.into_iter().map(|result| {
            let Some(archive) = result? else {
                return Ok(MmapPreloadFormat::V2);
            };
            if archive.publication.expired(None) {
                return Err(unavailable());
            }
            archives.push(*archive);
            Ok(MmapPreloadFormat::V3)
        });
        let mut report = MmapPreloadReport::from_formats(
            required_formats,
            optional_formats,
            MmapDataV3::FORMAT_VERSION,
        )?;
        if let Some(builder) = interned.filter(|builder| !builder.is_empty()) {
            report.format_version = builder.format_version();
            builder.install(options)?;
        }
        for archive in &archives {
            archive.mapping.accept();
        }
        Ok((archives, report))
    }

    fn materialize_required(
        &self,
        staged: Vec<Candidate>,
    ) -> Result<Vec<DirectMmapSnapshot>, StatsigErr> {
        // An early candidate can expire while staging the rest. Check all before the first pin.
        if staged
            .iter()
            .any(|candidate| candidate.publication.expired(None))
        {
            return Err(unavailable());
        }
        staged.into_iter().map(Candidate::materialize).collect()
    }
}

pub(in crate::interned_values::interned_store) fn read(
    key: &str,
    max_age: Option<Duration>,
    require_session_update_mode: bool,
) -> Result<Option<DirectMmapSnapshot>, StatsigErr> {
    let (pinned, publication) = {
        let _install = INSTALL.lock();
        let free = free_mappings();
        let Some(candidate) = prepare(key, require_session_update_mode, max_age, free, None)?
        else {
            return Ok(None);
        };
        candidate.pin()?
    };
    let snapshot = pinned.materialize(publication)?;
    let _install = INSTALL.lock();
    Ok((!publication.expired(None) && pinned.accept()).then_some(snapshot))
}

/// Validate a previous publication without pinning any of its files for process lifetime.
pub(in crate::interned_values::interned_store) struct WriterArchive(ArchiveMapping);

impl WriterArchive {
    pub(in crate::interned_values::interned_store) fn open(
        key: &str,
    ) -> Result<Option<Self>, StatsigErr> {
        Ok(prepare(key, false, None, parts::MAX_FILES, None)?.map(|c| Self(c.mapping)))
    }

    pub(in crate::interned_values::interned_store) fn index(
        &self,
    ) -> Result<PublishedValueIndex<'_>, StatsigErr> {
        let archive = match &self.0 {
            ArchiveMapping::New(archive) => archive,
            ArchiveMapping::Pinned(archive) => archive,
        };
        archive
            .mapping
            .borrow_archive()
            .index_verified_values(archive.configs.iter().map(|part| *part.borrow_archive()))
    }
}

#[cfg(any(unix, windows))]
fn prepare(
    key: &str,
    require_session_update_mode: bool,
    max_age: Option<Duration>,
    free_slots: usize,
    directory: Option<&Path>,
) -> Result<Option<Candidate>, StatsigErr> {
    let path = crate::interned_values::interned_store::manifest_path(key, directory);
    let Some(Manifest { v3, .. }) = read_manifest(&path)? else {
        return Ok(None);
    };
    let meta = &v3.metadata;
    let publication = MmapPublication {
        project: MmapProjectId::for_sdk_key(key),
        published_at_ms: meta.published_at_ms,
        preserves_session_update_mode: v3.preserves_session_update_mode(),
        max_age,
    };
    if !publication.supports_session_mode(require_session_update_mode)
        || meta.sdk_key_hash != publication.project.sdk_key_hash
        || !v3.is_compatible()
        || publication.expired(None)
    {
        return Ok(None);
    }

    let members = v3.members(&path)?;
    let mut accepted_digest = None;
    for existing in MAPPINGS
        .iter()
        .filter_map(OnceLock::get)
        .filter(|p| p.key == meta.sdk_key_hash)
    {
        if existing
            .accepted_digest
            .get()
            .is_some_and(|digest| *digest != meta.sha256)
        {
            return Ok(None);
        }
        if existing.digest == meta.sha256 {
            // The pinned files were validated together and are immutable.
            if !v3.inspect_files(&path)?.1 || members.len() != 1 + existing.configs.len() {
                return Ok(None);
            }
            return Ok(Some(Candidate {
                publication,
                mapping: ArchiveMapping::Pinned(existing),
            }));
        }
        accepted_digest = Some(&existing.accepted_digest);
    }
    if members.len() > free_slots {
        return Ok(None);
    }
    let mut mapped = Vec::with_capacity(members.len());
    for (path, len, sha256) in members {
        let Some(file) = open(&path)? else {
            return Ok(None);
        };
        let metadata = file.metadata().map_err(file_error)?;
        if !metadata.is_file() || metadata.len() != len {
            return Ok(None);
        }
        // SAFETY: All publishers must replace files by rename. Writing to or
        // truncating this inode would invalidate the mapped data, even after
        // the reader has checked the digest and archive structure.
        let bytes = unsafe { Mmap::map(&file) }.map_err(file_error)?;
        if bytes.len() as u64 != len || Sha256::digest(&bytes[..])[..] != sha256 {
            return Ok(None);
        }
        mapped.push(bytes);
    }
    let mut files = mapped.into_iter();
    let bytes = files.next().ok_or_else(unavailable)?;
    let mapping = MappingTryBuilder {
        bytes,
        archive_builder: |b| rkyv::access::<ArchivedMmapDataV3, rkyv::rancor::Error>(b),
    }
    .try_build()
    .map_err(|e| StatsigErr::SerializationError(e.to_string()))?;
    if !mapping.borrow_archive().valid_main(v3.split()) {
        return Ok(None);
    }
    let mut configs = Vec::with_capacity(files.len());
    for bytes in files {
        let part = ConfigMappingTryBuilder {
            bytes,
            archive_builder: |b| {
                rkyv::access::<ArchivedConfigPart<'static>, rkyv::rancor::Error>(b)
            },
        }
        .try_build()
        .map_err(|e| StatsigErr::SerializationError(e.to_string()))?;
        configs.push(part);
    }
    let mut previous = None;
    for part in &configs {
        if !part.borrow_archive().validate(&mut previous) {
            return Ok(None);
        }
    }
    if publication.expired(None) {
        return Ok(None);
    }
    Ok(Some(Candidate {
        publication,
        mapping: ArchiveMapping::New(PinnedArchive {
            key: meta.sdk_key_hash,
            digest: meta.sha256,
            mapping,
            configs,
            accepted_digest: accepted_digest.cloned().unwrap_or_default(),
        }),
    }))
}

#[cfg(not(any(unix, windows)))]
fn prepare(
    _: &str,
    _: bool,
    _: Option<Duration>,
    _: usize,
    _: Option<&Path>,
) -> Result<Option<Candidate>, StatsigErr> {
    Ok(None)
}

#[cfg(test)]
mod tests;
