use std::{
    borrow::Cow,
    collections::{HashMap, HashSet, hash_map::Entry},
    future::Future,
    marker::PhantomData,
    path::{Path, PathBuf},
    sync::{
        Arc, OnceLock, Weak,
        atomic::{AtomicBool, Ordering},
    },
    time::Instant,
};

use ahash::AHashMap;
use fancy_regex::Regex as FancyRegex;
use lazy_static::lazy_static;
use parking_lot::RwLock;
use rkyv::{
    Archive, Place, Serialize as RkyvSerialize,
    collections::swiss_table::{ArchivedHashMap, HashMapResolver},
    hash::FxHasher64,
    rancor::{Fallible, Source},
    ser::{Allocator, Writer},
    string::ArchivedString,
    with::{ArchiveWith, DeserializeWith, SerializeWith, With},
};
use serde_json::value::RawValue;
use sha2::{Digest, Sha256};

pub use super::mmap_sync::{MmapSyncCursor, MmapWriteOutcome};

use crate::{
    DynamicReturnable, StatsigErr, StatsigOptions,
    evaluation::{
        dynamic_returnable::{DynamicReturnableValue, owned_returnable_stable_hash},
        evaluator_value::{
            EvaluatorArrayKeyMode, EvaluatorValue, EvaluatorValueInner, MemoizedEvaluatorValue,
        },
        rkyv_value::{ArchivedRkyvValue, RkyvValue},
    },
    hashing,
    interned_string::{InternedString, InternedStringValue},
    log_d, log_e,
    networking::ResponseData,
    observability::ops_stats::OpsStatsForInstance,
    specs_adapter::remote_config_value_hydrator::VerifiedRemoteValues,
    specs_response::{
        parse_options::SpecsResponseParseOptions,
        proto_specs::deserialize_protobuf_with_options,
        spec_types::{Spec, SpecsResponseFull},
        specs_hash_map::{SpecPointer, SpecsHashMap},
    },
};

use super::{
    MmapFormat,
    mmap_data_v2::{ArchivedMmapEvaluatorValue, MmapDataV2},
};

mod mmap_artifact;
mod mmap_manifest;
pub(crate) use mmap_manifest::direct::{
    DirectMmapSnapshot, MmapPreloadBatch, MmapPublication, PreloadMode,
};
mod mmap_reader;
mod mmap_writer;

pub use mmap_artifact::{MmapArtifactSnapshot, MmapArtifactState};
pub use mmap_reader::MmapReaderMemorySnapshot;

#[cfg(all(test, any(unix, windows)))]
pub(crate) use mmap_manifest::open_committed_mmap_v2_for_test;
#[cfg(test)]
pub(crate) use mmap_manifest::write_mmap_manifest_for_test;
use mmap_reader::{
    MmapRegistryBuilder, MmapSpecKind,
    get_evaluator_value as get_archived_evaluator_value_from_mmap,
    get_returnable as get_returnable_from_mmap, get_spec as get_mmap_spec,
    get_string as get_string_from_mmap,
};
#[cfg(test)]
pub(crate) use mmap_writer::tests::{acquire_mmap_write_lock_for_test, write_mmap_v2_for_test};

const TAG: &str = "InternedStore";
const MMAP_DIRECTORY: &str = "statsig-interned-store";
const WEAK_STORE_SWEEP_INTERVAL: usize = 4096;

/// Specs URL and optional remote-value hydration limits for a conditional mmap write.
#[derive(Clone, Copy)]
pub struct MmapWriteOptions<'a> {
    pub specs_url: &'a str,
    pub dynamic_values: Option<crate::DynamicValuesOptions>,
}

impl MmapWriteOptions<'_> {
    pub(crate) fn into_statsig_options(
        self,
        experimental_flags: Option<HashSet<String>>,
    ) -> StatsigOptions {
        StatsigOptions {
            specs_url: Some(self.specs_url.to_owned()),
            dynamic_values: self.dynamic_values,
            experimental_flags,
            ..StatsigOptions::default()
        }
    }
}

impl<'a, T: AsRef<str> + ?Sized> From<&'a T> for MmapWriteOptions<'a> {
    fn from(url: &'a T) -> Self {
        Self {
            specs_url: url.as_ref(),
            dynamic_values: None,
        }
    }
}

/// Controls optional work performed while installing an interned mmap reader.
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct MmapPreloadOptions {
    /// Precompute stable hashes for archived JSON returnables.
    ///
    /// This trades preload CPU and process heap for predictable checksum-enabled
    /// GCIR latency. It does not change the mmap artifact and is disabled by
    /// default.
    pub precompute_returnable_stable_hashes: bool,
}

pub use super::MmapFormat as MmapPreloadFormat;

#[non_exhaustive]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct MmapPreloadReport {
    /// Oldest format version installed, or the current format if none were installed.
    pub format_version: u32,
    /// Preload format for each required key, in input order.
    pub required_formats: Vec<MmapPreloadFormat>,
    /// Preload format for each optional key, or None if skipped.
    pub optional_formats: Vec<Option<MmapPreloadFormat>>,
    /// Number of keys installed.
    pub loaded: usize,
    /// Optional inputs that were skipped, indexed within `optional_sdk_keys`.
    pub skipped_optional: Vec<MmapPreloadFailure>,
}

impl MmapPreloadReport {
    pub(crate) fn prepare<T>(
        required: impl IntoIterator<Item = T>,
        optional: impl IntoIterator<Item = T>,
        format_version: u32,
        mut prepare: impl FnMut(T) -> Result<MmapPreloadFormat, StatsigErr>,
    ) -> Result<Self, StatsigErr> {
        let required_formats = required
            .into_iter()
            .map(&mut prepare)
            .collect::<Result<_, _>>()?;
        Self::from_formats(
            required_formats,
            optional.into_iter().map(prepare),
            format_version,
        )
    }

    fn from_formats(
        required_formats: Vec<MmapPreloadFormat>,
        optional: impl IntoIterator<Item = Result<MmapPreloadFormat, StatsigErr>>,
        format_version: u32,
    ) -> Result<Self, StatsigErr> {
        let mut optional_formats = Vec::new();
        let mut skipped_optional = Vec::new();
        for (index, result) in optional.into_iter().enumerate() {
            match result {
                Ok(format) => optional_formats.push(Some(format)),
                Err(error) => {
                    optional_formats.push(None);
                    skipped_optional.push(MmapPreloadFailure {
                        index,
                        error: error.to_string(),
                    });
                }
            }
        }
        let total = required_formats.len() + optional_formats.len();
        if total == 0 {
            return Err(StatsigErr::InvalidOperation(
                "At least one interned mmap SDK key must be provided".into(),
            ));
        }
        Ok(Self {
            format_version,
            required_formats,
            optional_formats,
            loaded: total - skipped_optional.len(),
            skipped_optional,
        })
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) struct MmapProjectId {
    sdk_key_hash: [u8; 32],
    artifact_id: u32,
}

impl MmapProjectId {
    pub(crate) fn for_sdk_key(sdk_key: &str) -> Self {
        Self {
            sdk_key_hash: Sha256::digest(sdk_key.as_bytes()).into(),
            artifact_id: hashing::djb2_number(sdk_key) as u32,
        }
    }

    pub(crate) fn aliases_artifact(self, other: Self) -> bool {
        self.artifact_id == other.artifact_id
    }

    fn artifact_id(self) -> u32 {
        self.artifact_id
    }
}

#[non_exhaustive]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct MmapPreloadFailure {
    pub index: usize,
    pub error: String,
}
static IMMORTAL_DATA: OnceLock<ImmortalData> = OnceLock::new();
static MMAP_EVALUATOR_OVERRIDE_EXISTS: AtomicBool = AtomicBool::new(false);

lazy_static! {
    static ref MUTABLE_STRINGS: MutableStore<String> = MutableStore::default();
    static ref MUTABLE_RETURNABLES: MutableStore<HashMap<String, RkyvValue>, u64> =
        MutableStore::default();
    static ref MUTABLE_EVALUATOR_VALUES: MutableStore<MemoizedEvaluatorValue> =
        MutableStore::default();
}

type MutableEntries<T, M> = AHashMap<u64, (Weak<T>, M)>;

struct MutableTable<T, M> {
    entries: MutableEntries<T, M>,
    insertions: usize,
    next_sweep_at: usize,
}

impl<T, M> Default for MutableTable<T, M> {
    fn default() -> Self {
        Self {
            entries: AHashMap::new(),
            insertions: 0,
            next_sweep_at: WEAK_STORE_SWEEP_INTERVAL,
        }
    }
}

struct MutableStore<T, M = ()> {
    table: RwLock<MutableTable<T, M>>,
}

impl<T, M> Default for MutableStore<T, M> {
    fn default() -> Self {
        Self {
            table: RwLock::new(MutableTable::default()),
        }
    }
}

impl<T> MutableStore<T> {
    fn get(&self, hash: u64) -> Option<Arc<T>> {
        self.get_with_metadata(hash).map(|(value, ())| value)
    }

    fn get_or_insert(&self, hash: u64, candidate: Arc<T>) -> Arc<T> {
        self.get_or_insert_with_metadata(hash, candidate, ()).0
    }

    fn replace(&self, hash: u64, value: &Arc<T>) {
        let mut table = self.table.write();
        table.entries.insert(hash, (Arc::downgrade(value), ()));
        Self::maybe_sweep(&mut table);
    }
}

impl<T, M: Copy> MutableStore<T, M> {
    fn get_with_metadata(&self, hash: u64) -> Option<(Arc<T>, M)> {
        let table = self.table.read();
        let (value, metadata) = table.entries.get(&hash)?;
        Some((value.upgrade()?, *metadata))
    }

    fn get_or_insert_with_metadata(
        &self,
        hash: u64,
        candidate: Arc<T>,
        metadata: M,
    ) -> (Arc<T>, M) {
        let mut table = self.table.write();
        let (value, metadata, inserted) = match table.entries.entry(hash) {
            Entry::Occupied(mut entry) => match entry.get().0.upgrade() {
                Some(value) => (value, entry.get().1, false),
                None => {
                    entry.insert((Arc::downgrade(&candidate), metadata));
                    (candidate, metadata, true)
                }
            },
            Entry::Vacant(entry) => {
                entry.insert((Arc::downgrade(&candidate), metadata));
                (candidate, metadata, true)
            }
        };

        if inserted {
            Self::maybe_sweep(&mut table);
        }
        (value, metadata)
    }

    #[cfg(test)]
    fn live_len(&self) -> usize {
        self.table
            .read()
            .entries
            .iter()
            .filter(|(_, (value, _))| value.strong_count() > 0)
            .count()
    }

    #[cfg(test)]
    fn stored_len(&self) -> usize {
        self.table.read().entries.len()
    }

    #[cfg(test)]
    fn stored_capacity(&self) -> usize {
        self.table.read().entries.capacity()
    }

    fn take_live(&self) -> Vec<(u64, Arc<T>)> {
        self.take_live_map(|hash, value, _| (hash, value))
    }

    fn take_live_map<R>(&self, mut project: impl FnMut(u64, Arc<T>, M) -> R) -> Vec<R> {
        let detached = {
            let mut table = self.table.write();
            std::mem::take(&mut *table)
        };

        let mut values = Vec::with_capacity(detached.entries.len());
        for (hash, (value, metadata)) in detached.entries {
            if let Some(value) = value.upgrade() {
                values.push(project(hash, value, metadata));
            }
        }
        values
    }

    fn sweep_dead(&self) {
        self.table
            .write()
            .entries
            .retain(|_, (value, _)| value.strong_count() > 0);
    }

    fn maybe_sweep(table: &mut MutableTable<T, M>) {
        table.insertions += 1;
        if table.insertions == table.next_sweep_at {
            table
                .entries
                .retain(|_, (value, _)| value.strong_count() > 0);
            table.next_sweep_at = table
                .insertions
                .saturating_add(table.entries.len().max(WEAK_STORE_SWEEP_INTERVAL));
        }
    }
}

// Archives compact live-entry vectors directly as ArchivedHashMaps, avoiding
// intermediate owned hash tables and rehashing.
pub(super) struct MapKVVec<A, B>(PhantomData<(A, B)>);

struct WithKey<'a, K, A> {
    key: &'a K,
    _adapter: PhantomData<A>,
}

impl<K, A> Copy for WithKey<'_, K, A> {}

impl<K, A> Clone for WithKey<'_, K, A> {
    fn clone(&self) -> Self {
        *self
    }
}

impl<K: PartialEq, A> PartialEq for WithKey<'_, K, A> {
    fn eq(&self, other: &Self) -> bool {
        self.key == other.key
    }
}

impl<K: Eq, A> Eq for WithKey<'_, K, A> {}

impl<K: std::hash::Hash, A> std::hash::Hash for WithKey<'_, K, A> {
    fn hash<H: std::hash::Hasher>(&self, state: &mut H) {
        self.key.hash(state);
    }
}

impl<K, A> Archive for WithKey<'_, K, A>
where
    A: ArchiveWith<K>,
{
    type Archived = A::Archived;
    type Resolver = A::Resolver;

    fn resolve(&self, resolver: Self::Resolver, out: Place<Self::Archived>) {
        A::resolve_with(self.key, resolver, out);
    }
}

impl<K, A, S> RkyvSerialize<S> for WithKey<'_, K, A>
where
    S: Fallible + ?Sized,
    A: SerializeWith<K, S>,
{
    fn serialize(&self, serializer: &mut S) -> Result<Self::Resolver, S::Error> {
        A::serialize_with(self.key, serializer)
    }
}

impl<A, B, K, V> ArchiveWith<Vec<(K, V)>> for MapKVVec<A, B>
where
    A: ArchiveWith<K>,
    B: ArchiveWith<V>,
{
    type Archived = ArchivedHashMap<A::Archived, B::Archived>;
    type Resolver = HashMapResolver;

    fn resolve_with(field: &Vec<(K, V)>, resolver: Self::Resolver, out: Place<Self::Archived>) {
        ArchivedHashMap::resolve_from_len(field.len(), (7, 8), resolver, out);
    }
}

impl<A, B, K, V, S> SerializeWith<Vec<(K, V)>, S> for MapKVVec<A, B>
where
    A: ArchiveWith<K> + SerializeWith<K, S>,
    B: ArchiveWith<V> + SerializeWith<V, S>,
    K: std::hash::Hash + Eq,
    A::Archived: std::hash::Hash + Eq,
    S: Fallible + Allocator + Writer + ?Sized,
    S::Error: Source,
{
    fn serialize_with(field: &Vec<(K, V)>, serializer: &mut S) -> Result<Self::Resolver, S::Error> {
        ArchivedHashMap::<_, _, FxHasher64>::serialize_from_iter::<
            _,
            _,
            _,
            WithKey<'_, K, A>,
            With<V, B>,
            S,
        >(
            field.iter().map(|(key, value)| {
                (
                    WithKey {
                        key,
                        _adapter: PhantomData,
                    },
                    With::<V, B>::cast(value),
                )
            }),
            (7, 8),
            serializer,
        )
    }
}

impl<A, B, K, V, D> DeserializeWith<ArchivedHashMap<A::Archived, B::Archived>, Vec<(K, V)>, D>
    for MapKVVec<A, B>
where
    A: ArchiveWith<K> + DeserializeWith<A::Archived, K, D>,
    B: ArchiveWith<V> + DeserializeWith<B::Archived, V, D>,
    D: Fallible + ?Sized,
{
    fn deserialize_with(
        field: &ArchivedHashMap<A::Archived, B::Archived>,
        deserializer: &mut D,
    ) -> Result<Vec<(K, V)>, D::Error> {
        let mut result = Vec::with_capacity(field.len());
        for (key, value) in field.iter() {
            result.push((
                A::deserialize_with(key, deserializer)?,
                B::deserialize_with(value, deserializer)?,
            ));
        }
        Ok(result)
    }
}

/// Immortal vs Mutable Data
/// ------------------------------------------------------------
/// -`ImmortalData` is static and never changes. It will only exist if a successful call to `preload` is made. It is intentionally
///  leaked so that it can be accessed across forks without incrementing the reference count.
/// -Mutable stores are sharded weak maps. Handles own the values, so dropping a
///  handle never takes a global lock. Dead weak entries are swept periodically.
/// ------------------------------------------------------------
/// In all cases, we first check if there is an ImmortalData entry and then fall back to a mutable store.
#[derive(Default)]
struct ImmortalData {
    strings: AHashMap<u64, &'static str>,
    returnables: AHashMap<u64, (&'static HashMap<String, RkyvValue>, u64)>,
    evaluator_values: AHashMap<u64, &'static MemoizedEvaluatorValue>,
    feature_gates: AHashMap<u64, &'static Spec>,
    dynamic_configs: AHashMap<u64, &'static Spec>,
    layer_configs: AHashMap<u64, &'static Spec>,
}
#[derive(Default)]
struct MutableData {
    strings: Vec<(u64, Arc<String>)>,
    returnables: Vec<(u64, Arc<HashMap<String, RkyvValue>>)>,
    evaluator_values: Vec<(u64, Arc<MemoizedEvaluatorValue>)>,
}

pub trait Internable: Sized {
    type Input<'a>;
    fn intern(input: Self::Input<'_>) -> Self;
}

pub struct InternedStore;

// Serde has no SDK context. Expose only this refresh's immutable snapshot,
// for the synchronous decode. Nested scopes restore the previous snapshot.
tokio::task_local! {
    static JSON_BASE: Option<Arc<SpecsResponseFull>>;
}

impl InternedStore {
    pub fn preload(data: &[u8]) -> Result<(), StatsigErr> {
        Self::preload_multi(&[data])
    }

    pub fn preload_multi(data: &[&[u8]]) -> Result<(), StatsigErr> {
        let start_time = Instant::now();

        if IMMORTAL_DATA.get().is_some() {
            log_e!(TAG, "Already preloaded");
            return Err(StatsigErr::InvalidOperation(
                "Already preloaded".to_string(),
            ));
        }

        let specs_responses = data
            .iter()
            .map(|data| {
                try_parse_as_json(data).or_else(|json_error| {
                    try_parse_as_proto(data).map_err(|proto_error| {
                        // Preload accepts either wire format. Preserve a rejected
                        // JSON object's validation error after both decoders fail.
                        if data.iter().find(|b| !b.is_ascii_whitespace()) == Some(&b'{') {
                            json_error
                        } else {
                            proto_error
                        }
                    })
                })
            })
            .collect::<Result<Vec<SpecsResponseFull>, StatsigErr>>()?;

        let immortal = mutable_to_immortal(specs_responses)?;

        if IMMORTAL_DATA.set(immortal).is_err() {
            return Err(StatsigErr::LockFailure(
                "Failed to set IMMORTAL_DATA".to_string(),
            ));
        }

        let end_time = Instant::now();
        log_d!(
            TAG,
            "Preload took {}ms",
            end_time.duration_since(start_time).as_millis()
        );

        Ok(())
    }

    /// Publishes the enabled mmap formats for `sdk_key` (V2 by default).
    ///
    /// Set `STATSIG_ENABLE_MMAP_V3_WRITE=1` in a dedicated writer process
    /// without an interned preload to also write V3. Set
    /// `STATSIG_DISABLE_MMAP_V2_WRITE=1` alongside it for V3 only.
    /// On Unix, both formats use mode `0644`. Restrict access to the mmap directory.
    pub async fn fetch_and_write_mmap(sdk_key: &str) -> Result<(), StatsigErr> {
        Self::prepare_mmap_write(sdk_key, None, None)?.await
    }

    /// Prepare a full fetch and require a particular format if specified.
    ///
    /// The rollout flags select the files to publish, as in [`Self::fetch_and_write_mmap`].
    /// A dual publication satisfies either requirement. A disabled format
    /// returns an error before the caller needs to start a runtime.
    /// Await the returned future to fetch specs and commit the manifest.
    pub fn prepare_mmap_write(
        sdk_key: impl AsRef<str>,
        specs_url: Option<&str>,
        required: Option<MmapFormat>,
    ) -> Result<impl Future<Output = Result<(), StatsigErr>>, StatsigErr> {
        use mmap_writer::WriteFormats;

        let formats = WriteFormats::from_env()?;
        match (required, formats) {
            (Some(MmapFormat::V3), WriteFormats::V2) => {
                return Err(StatsigErr::InvalidOperation(
                    "Publishing an evaluator mmap requires STATSIG_ENABLE_MMAP_V3_WRITE=1".into(),
                ));
            }
            (Some(MmapFormat::V2), WriteFormats::V3) => {
                return Err(StatsigErr::InvalidOperation(
                    "STATSIG_DISABLE_MMAP_V2_WRITE=1 disables the required interned mmap".into(),
                ));
            }
            _ => {}
        }
        let options = specs_url.map(|url| StatsigOptions {
            specs_url: Some(url.to_owned()),
            ..StatsigOptions::default()
        });
        Ok(async move {
            match mmap_writer::fetch_and_write_mmap(
                sdk_key.as_ref(),
                options.as_ref(),
                None,
                formats,
            )
            .await?
            {
                MmapWriteOutcome::Published(_) => Ok(()),
                MmapWriteOutcome::NoUpdate => Err(StatsigErr::InvalidOperation(
                    "An unconditional mmap fetch did not return a publishable config snapshot"
                        .into(),
                )),
            }
        })
    }

    pub(crate) fn read_mmap_specs(
        sdk_key: &str,
        max_age: Option<std::time::Duration>,
        require_session_update_mode: bool,
    ) -> Result<Option<DirectMmapSnapshot>, StatsigErr> {
        mmap_manifest::direct::read(sdk_key, max_age, require_session_update_mode)
    }

    pub async fn fetch_and_write_mmap_with_specs_url(
        sdk_key: &str,
        specs_url: &str,
    ) -> Result<(), StatsigErr> {
        Self::prepare_mmap_write(sdk_key, Some(specs_url), None)?.await
    }

    /// Pass a URL to use the defaults or [`MmapWriteOptions`] to override hydration limits.
    pub async fn fetch_and_write_mmap_with_specs_url_if_changed<'a>(
        sdk_key: &str,
        options: impl Into<MmapWriteOptions<'a>>,
        previous: Option<&MmapSyncCursor>,
    ) -> Result<MmapWriteOutcome, StatsigErr> {
        Self::fetch_and_write_mmap_with_flags_if_changed(sdk_key, options, None, previous).await
    }

    /// Conditional mmap write with per-call [`StatsigOptions::experimental_flags`].
    /// Pass `None` or an empty set to use the default behavior.
    pub async fn fetch_and_write_mmap_with_flags_if_changed<'a>(
        sdk_key: &str,
        options: impl Into<MmapWriteOptions<'a>>,
        experimental_flags: Option<HashSet<String>>,
        previous: Option<&MmapSyncCursor>,
    ) -> Result<MmapWriteOutcome, StatsigErr> {
        let formats = mmap_writer::WriteFormats::from_env()?;
        let options = options.into().into_statsig_options(experimental_flags);
        mmap_writer::fetch_and_write_mmap(sdk_key, Some(&options), previous, formats).await
    }

    /// Reports memory accounting for the currently loaded mmap reader.
    ///
    /// Returns `None` before a reader has been installed. Linux reports RSS,
    /// PSS, private dirty, deleted mapping bytes, and VMA segment count for the
    /// exact retained mapping by reading `/proc/self/smaps`, so callers should
    /// sample infrequently. Other platforms leave those optional fields unset.
    pub fn mmap_reader_memory_snapshot() -> Result<Option<MmapReaderMemorySnapshot>, StatsigErr> {
        mmap_reader::memory_snapshot()
    }

    /// Share matching specs without seeding the evaluator. With V3 reads enabled,
    /// prefer V3 and use V2 only when V3 is absent. Otherwise read V2 as usual.
    ///
    /// If any required key fails, nothing is installed. Each skipped optional key is
    /// reported with its index in `optional_sdk_keys` and its error. Supply at least
    /// one key across both groups. If no keys load, the registry remains available
    /// for a retry. Once any keys load, the registry is installed for the process.
    pub fn preload_mmap(
        required_sdk_keys: &[&str],
        optional_sdk_keys: &[&str],
        options: &MmapPreloadOptions,
    ) -> Result<MmapPreloadReport, StatsigErr> {
        Self::preload_mmap_from_directory(required_sdk_keys, optional_sdk_keys, options, None)
    }

    #[doc(hidden)]
    pub fn preload_mmap_with_options(
        sdk_key: &str,
        options: &MmapPreloadOptions,
    ) -> Result<MmapPreloadReport, StatsigErr> {
        Self::preload_mmap(&[sdk_key], &[], options)
    }

    /// Preloads one SDK-key-specific committed artifact from an explicit directory.
    ///
    /// The configured SDK key is still authenticated against the artifact's project
    /// identity; the directory only determines where the committed files are located.
    pub fn preload_mmap_with_options_from_directory(
        sdk_key: &str,
        options: &MmapPreloadOptions,
        directory: &Path,
    ) -> Result<MmapPreloadReport, StatsigErr> {
        Self::preload_mmap_from_directory(&[sdk_key], &[], options, Some(directory))
    }

    /// Reports whether the installed reader contains this exact SDK-key project.
    ///
    /// Callers must not treat an installed reader for another project as a match.
    pub fn has_preloaded_mmap_project(sdk_key: &str) -> bool {
        Self::has_mapped_specs(MmapProjectId::for_sdk_key(sdk_key))
    }

    pub(crate) fn has_mapped_specs(project: MmapProjectId) -> bool {
        crate::MmapSpecs::preloaded(project).is_some() || mmap_reader::has_project(project)
    }

    fn preload_mmap_from_directory(
        required_sdk_keys: &[&str],
        optional_sdk_keys: &[&str],
        options: &MmapPreloadOptions,
        directory: Option<&Path>,
    ) -> Result<MmapPreloadReport, StatsigErr> {
        if crate::MmapSpecs::enabled() {
            return crate::MmapSpecs::preload_batch(
                required_sdk_keys,
                optional_sdk_keys,
                PreloadMode::Interned(options, directory),
            );
        }
        let mut builder = v2_preload_builder()?;
        let mut report = MmapPreloadReport::prepare(
            required_sdk_keys,
            optional_sdk_keys,
            MmapDataV2::FORMAT_VERSION,
            |sdk_key| {
                add_committed_mmap_project(&mut builder, sdk_key, directory, |_| Ok(()))?;
                Ok(MmapPreloadFormat::V2)
            },
        )?;
        if report.loaded > 0 {
            report.format_version = builder.format_version();
            builder.install(options)?;
        }
        Ok(report)
    }

    pub(crate) fn with_mmap_project<T>(id: MmapProjectId, callback: impl FnOnce() -> T) -> T {
        mmap_reader::with_project(id, callback)
    }

    pub(crate) fn mapped_config_values(
        id: MmapProjectId,
        name: &InternedString,
    ) -> Option<&'static VerifiedRemoteValues> {
        if let Some(specs) = crate::MmapSpecs::preloaded(id) {
            return specs.verified_values().get(name).map(Arc::as_ref);
        }
        mmap_reader::verified_remote_values(id)
    }

    pub(crate) fn mmap_verified_remote_values(
        id: MmapProjectId,
    ) -> Option<&'static VerifiedRemoteValues> {
        mmap_reader::verified_remote_values(id)
    }
}

fn v2_preload_builder() -> Result<MmapRegistryBuilder, StatsigErr> {
    if mmap_reader::is_installed() {
        return Err(StatsigErr::InvalidOperation(
            "Interned mmap data is already preloaded".into(),
        ));
    }
    Ok(MmapRegistryBuilder::new())
}

fn add_committed_mmap_project(
    builder: &mut MmapRegistryBuilder,
    sdk_key: &str,
    directory: Option<&Path>,
    inspect_v3: impl FnMut(&[u8]) -> Result<(), StatsigErr>,
) -> Result<(), StatsigErr> {
    let id = MmapProjectId::for_sdk_key(sdk_key);
    // TODO: Bind proofless artifacts to the full SDK-key digest too. These paths
    // use a 32-bit hash, so colliding keys can overwrite each other's artifact.
    let (manifest, current) = committed_mmap_paths(sdk_key, directory);
    let (publication, proofs, version) =
        mmap_manifest::select_publication(&manifest, &current, sdk_key, Some(id), inspect_v3)?;
    let (file, session_update_modes) =
        mmap_manifest::committed_file(publication)?.ok_or_else(|| {
            StatsigErr::InvalidOperation(
                "No committed interned mmap V2 artifact was found".to_owned(),
            )
        })?;
    builder.add_file_with_remote_values(id, file, proofs, version, session_update_modes)
}

pub(super) fn committed_mmap_paths(sdk_key: &str, directory: Option<&Path>) -> (PathBuf, PathBuf) {
    let manifest = manifest_path(sdk_key, directory);
    let current = manifest.with_file_name(mmap_file_name(
        &hashing::djb2(sdk_key),
        MmapDataV2::FORMAT_VERSION,
    ));
    (manifest, current)
}

fn mmap_file_name(artifact_id: &str, version: u32) -> String {
    format!("{artifact_id}_v{version}_interned_store.mmap")
}

fn previous_mmap_path(sdk_key: &str, current: &Path) -> Option<(u32, PathBuf)> {
    let version = super::mmap_data_v2::PREVIOUS?;
    let path = current.with_file_name(mmap_file_name(&hashing::djb2(sdk_key), version));
    Some((version, path))
}

#[cfg(test)]
mod preload_directory_tests {
    use std::path::Path;

    use super::{MMAP_DIRECTORY, committed_mmap_paths};

    #[test]
    fn explicit_artifact_directory_preserves_existing_file_names_without_mutating_environment() {
        let sdk_key = "secret-directory-selection";
        let default_directory = std::env::temp_dir();
        assert_eq!(
            committed_mmap_paths(sdk_key, None),
            committed_mmap_paths(sdk_key, Some(&default_directory))
        );

        let custom_directory = Path::new("/private/custom-artifact-root");
        let (manifest, current) = committed_mmap_paths(sdk_key, Some(custom_directory));
        let artifact_id = crate::hashing::djb2(sdk_key);
        let root = custom_directory.join(MMAP_DIRECTORY);
        assert_eq!(
            manifest,
            root.join(format!("{artifact_id}_interned_store_manifest.json"))
        );
        assert_eq!(
            current,
            root.join(format!(
                "{artifact_id}_v{}_interned_store.mmap",
                super::super::mmap_data_v2::MmapDataV2::FORMAT_VERSION
            ))
        );
    }
}

#[cfg(test)]
pub(crate) fn preload_mmap_v2_for_test(path: &Path) -> Result<(), StatsigErr> {
    mmap_reader::preload_v2(path, &MmapPreloadOptions::default())
}

#[cfg(test)]
pub(crate) fn preload_mmap_v2_multi_for_test(projects: &[(&str, &Path)]) -> Result<(), StatsigErr> {
    preload_mmap_v2_multi_with_options_for_test(projects, &MmapPreloadOptions::default())
}

#[cfg(test)]
pub(crate) fn preload_mmap_v2_multi_with_options_for_test(
    projects: &[(&str, &Path)],
    options: &MmapPreloadOptions,
) -> Result<(), StatsigErr> {
    let mut builder = MmapRegistryBuilder::new();
    for (sdk_key, path) in projects {
        let file =
            std::fs::File::open(path).map_err(|error| StatsigErr::FileError(error.to_string()))?;
        builder.add_file(MmapProjectId::for_sdk_key(sdk_key), file)?;
    }
    builder.install(options)
}

#[cfg(test)]
pub(crate) fn validate_mmap_v2_for_test(path: &Path) -> Result<(), StatsigErr> {
    mmap_reader::validate_v2(path)
}

pub(crate) fn mmap_v2_path_for_sdk_key(sdk_key: &str) -> PathBuf {
    std::env::temp_dir()
        .join(MMAP_DIRECTORY)
        .join(mmap_file_name(
            &hashing::djb2(sdk_key),
            MmapDataV2::FORMAT_VERSION,
        ))
}

pub(crate) fn mmap_manifest_path_for_sdk_key(sdk_key: &str) -> PathBuf {
    manifest_path(sdk_key, None)
}

fn manifest_path(sdk_key: &str, directory: Option<&Path>) -> PathBuf {
    let root = directory
        .map(Path::to_path_buf)
        .unwrap_or_else(std::env::temp_dir);
    root.join(MMAP_DIRECTORY).join(format!(
        "{}_interned_store_manifest.json",
        hashing::djb2(sdk_key)
    ))
}

pub(crate) fn mmap_lock_path_for_sdk_key(sdk_key: &str) -> PathBuf {
    std::env::temp_dir()
        .join(MMAP_DIRECTORY)
        .join(format!("{}_interned_store.lock", hashing::djb2(sdk_key)))
}

impl InternedStore {
    pub(crate) fn get_mmap_returnable_stable_hash(hash: u64) -> Option<u64> {
        mmap_reader::get_returnable_stable_hash(hash)
    }

    pub fn get_or_intern_string<T: AsRef<str> + ToString>(value: T) -> InternedString {
        let hash = hashing::hash_one(value.as_ref().as_bytes());

        if let Some(string) = get_string_from_mmap(hash) {
            return InternedString::from_static(hash, string);
        }

        if let Some(string) = get_string_from_shared(hash) {
            return InternedString::from_static(hash, string);
        }

        let ptr = get_string_from_local(hash, value);
        InternedString::from_pointer(hash, ptr)
    }

    pub fn get_or_intern_owned_string(value: String) -> InternedString {
        let hash = hashing::hash_one(value.as_bytes());

        if let Some(string) = get_string_from_mmap(hash) {
            return InternedString::from_static(hash, string);
        }

        if let Some(string) = get_string_from_shared(hash) {
            return InternedString::from_static(hash, string);
        }

        let ptr = get_owned_string_from_local(hash, value);
        InternedString::from_pointer(hash, ptr)
    }

    pub fn get_or_intern_returnable(value: Cow<'_, RawValue>) -> DynamicReturnable {
        Self::get_or_intern_returnable_json(value.get())
    }

    pub(crate) fn get_or_intern_returnable_json(raw_string: &str) -> DynamicReturnable {
        match raw_string {
            "true" => return DynamicReturnable::from_bool(true),
            "false" => return DynamicReturnable::from_bool(false),
            "null" => return DynamicReturnable::empty(),
            _ => {}
        }

        let hash = hashing::hash_one(raw_string.as_bytes());

        if let Some(returnable) = get_returnable_from_mmap(hash) {
            return DynamicReturnable::from_archived(hash, returnable);
        }

        if let Some((returnable, stable_hash)) = get_returnable_from_shared(hash) {
            return DynamicReturnable::from_static(hash, returnable, stable_hash);
        }

        get_returnable_from_local(hash, raw_string)
    }

    // Merged layer objects have no original JSON bytes. Reuse the stable hash
    // that already sorts nested keys and keep these keys distinct from wire values.
    pub(crate) fn intern_layer_map(value: HashMap<String, RkyvValue>) -> DynamicReturnable {
        let stable_hash = owned_returnable_stable_hash(&value);
        let hash = hashing::hash_one(("statsig-native-layer-v1", stable_hash));
        intern_with_stable_hash(hash, value, stable_hash)
    }

    /// Decode every wire value before publishing a snapshot. The SDK's ordinary
    /// interner substitutes an empty object for unsupported returnables.
    pub(crate) fn parse_snapshot_returnable(raw: &str) -> serde_json::Result<DynamicReturnable> {
        match raw {
            "true" => Ok(DynamicReturnable::from_bool(true)),
            "false" => Ok(DynamicReturnable::from_bool(false)),
            "null" => Ok(DynamicReturnable::empty()),
            _ => Ok(intern_owned_returnable(
                hashing::hash_one(raw.as_bytes()),
                serde_json::from_str(raw)?,
            )),
        }
    }

    pub fn get_or_intern_evaluator_value(value: Cow<'_, RawValue>) -> EvaluatorValue {
        Self::get_or_intern_evaluator_value_with_array_key_mode(
            value,
            EvaluatorArrayKeyMode::Normalized,
        )
    }

    pub(crate) fn get_or_intern_evaluator_value_with_array_key_mode(
        value: Cow<'_, RawValue>,
        array_key_mode: EvaluatorArrayKeyMode,
    ) -> EvaluatorValue {
        let hash = evaluator_value_hash(value.get().as_bytes(), array_key_mode);

        if let Some(evaluator_value) = get_evaluator_value_from_mmap(hash) {
            return evaluator_value;
        }

        if let Some(evaluator_value) = get_evaluator_value_from_shared(hash) {
            return EvaluatorValue::from_static(hash, evaluator_value);
        }

        let ptr = get_or_create_evaluator_value_from_local(hash, value, array_key_mode);
        EvaluatorValue::from_pointer(hash, ptr)
    }

    pub fn replace_evaluator_value(hash: u64, evaluator_value: Arc<MemoizedEvaluatorValue>) {
        MUTABLE_EVALUATOR_VALUES.replace(hash, &evaluator_value);
    }

    pub(crate) fn replace_mmap_evaluator_value(
        hash: u64,
        evaluator_value: Arc<MemoizedEvaluatorValue>,
    ) {
        let has_regex = evaluator_value.regex_value.is_some();
        MUTABLE_EVALUATOR_VALUES.replace(hash, &evaluator_value);
        if has_regex {
            MMAP_EVALUATOR_OVERRIDE_EXISTS.store(true, Ordering::Release);
        }
    }

    pub fn try_get_preloaded_evaluator_value(bytes: &[u8]) -> Option<EvaluatorValue> {
        Self::try_get_preloaded_evaluator_value_with_array_key_mode(
            bytes,
            EvaluatorArrayKeyMode::Normalized,
        )
    }

    pub(crate) fn try_get_preloaded_evaluator_value_with_array_key_mode(
        bytes: &[u8],
        array_key_mode: EvaluatorArrayKeyMode,
    ) -> Option<EvaluatorValue> {
        let hash = evaluator_value_hash(bytes, array_key_mode);
        if let Some(evaluator_value) = get_evaluator_value_from_mmap(hash) {
            return Some(evaluator_value);
        }

        if let Some(evaluator_value) = get_evaluator_value_from_shared(hash) {
            return Some(EvaluatorValue::from_static(hash, evaluator_value));
        }

        None
    }

    pub fn try_get_preloaded_returnable(bytes: &[u8]) -> Option<DynamicReturnable> {
        match bytes {
            b"true" => return Some(DynamicReturnable::from_bool(true)),
            b"false" => return Some(DynamicReturnable::from_bool(false)),
            b"null" => return Some(DynamicReturnable::empty()),
            _ => {}
        }

        let hash = hashing::hash_one(bytes);

        if let Some(returnable) = get_returnable_from_mmap(hash) {
            return Some(DynamicReturnable::from_archived(hash, returnable));
        }

        if let Some((returnable, stable_hash)) = get_returnable_from_shared(hash) {
            return Some(DynamicReturnable::from_static(
                hash,
                returnable,
                stable_hash,
            ));
        }

        None
    }

    pub fn try_get_preloaded_dynamic_config(name: &InternedString) -> Option<SpecPointer> {
        Self::preloaded_spec(MmapSpecKind::DynamicConfig, name)
    }

    pub fn try_get_preloaded_layer_config(name: &InternedString) -> Option<SpecPointer> {
        Self::preloaded_spec(MmapSpecKind::LayerConfig, name)
    }

    pub fn try_get_preloaded_feature_gate(name: &InternedString) -> Option<SpecPointer> {
        Self::preloaded_spec(MmapSpecKind::FeatureGate, name)
    }

    fn preloaded_spec(kind: MmapSpecKind, name: &InternedString) -> Option<SpecPointer> {
        if let Some(base) = mmap_reader::active_snapshot() {
            let specs = match kind {
                MmapSpecKind::FeatureGate => &base.feature_gates,
                MmapSpecKind::DynamicConfig => &base.dynamic_configs,
                MmapSpecKind::LayerConfig => &base.layer_configs,
            };
            return specs.get(name).cloned();
        }
        if let Some(spec) = get_mmap_spec(kind, name.hash) {
            return Some(SpecPointer::from_mmap(spec));
        }
        let shared = IMMORTAL_DATA.get()?;
        let specs = match kind {
            MmapSpecKind::FeatureGate => &shared.feature_gates,
            MmapSpecKind::DynamicConfig => &shared.dynamic_configs,
            MmapSpecKind::LayerConfig => &shared.layer_configs,
        };
        specs.get(&name.hash).map(|spec| SpecPointer::Static(spec))
    }

    pub(crate) fn with_json_snapshot<T>(
        snapshot: Option<&Arc<SpecsResponseFull>>,
        decode: impl FnOnce() -> T,
    ) -> T {
        JSON_BASE.sync_scope(snapshot.cloned(), decode)
    }

    /// Look up mapped candidates by name. The decoder checks the entity,
    /// metadata and any verified values before accepting a candidate.
    pub(crate) fn try_reuse_spec(
        name: &InternedString,
        accept: impl Fn(&SpecPointer) -> Option<SpecPointer>,
    ) -> Option<SpecPointer> {
        let find = |base: &SpecsResponseFull| {
            [
                &base.feature_gates,
                &base.dynamic_configs,
                &base.layer_configs,
            ]
            .into_iter()
            .filter_map(|specs| specs.get(name))
            .filter(|spec| spec.is_mmap())
            .find_map(&accept)
        };
        if let Some(base) = mmap_reader::active_snapshot() {
            return find(base);
        }
        if let Ok(Some(spec)) = JSON_BASE.try_with(|base| find(base.as_ref()?)) {
            return Some(spec);
        }
        if !mmap_reader::has_v2() {
            return None;
        }
        [
            MmapSpecKind::FeatureGate,
            MmapSpecKind::DynamicConfig,
            MmapSpecKind::LayerConfig,
        ]
        .into_iter()
        .find_map(|kind| accept(&SpecPointer::from_mmap(get_mmap_spec(kind, name.hash)?)))
    }

    #[cfg(test)]
    pub(crate) fn has_preloaded_mmap_v2() -> bool {
        mmap_reader::has_v2()
    }
    pub(crate) fn get_mmap_string(hash: u64) -> Option<&'static str> {
        get_string_from_mmap(hash)
    }

    #[cfg(test)]
    pub fn get_memoized_len() -> (
        /* strings */ usize,
        /* returnables */ usize,
        /* evaluator values */ usize,
    ) {
        (
            MUTABLE_STRINGS.live_len(),
            MUTABLE_RETURNABLES.live_len(),
            MUTABLE_EVALUATOR_VALUES.live_len(),
        )
    }
}

// ------------------------------------------------------------------------------- [ Preloading ]

fn try_parse_as_json(data: &[u8]) -> Result<SpecsResponseFull, StatsigErr> {
    SpecsResponseFull::deserialize_json_with_options(
        data,
        SpecsResponseParseOptions::for_shared_preload(),
    )
    .map_err(|e| StatsigErr::JsonParseError(TAG.to_string(), e.to_string()))
}

fn try_parse_as_proto(data: &[u8]) -> Result<SpecsResponseFull, StatsigErr> {
    let current = SpecsResponseFull::default();
    let mut next = SpecsResponseFull::default();

    let mut response_data = ResponseData::from_bytes_with_headers(
        data.to_vec(),
        Some(std::collections::HashMap::from([(
            "content-encoding".to_string(),
            "statsig-br".to_string(),
        )])),
    );

    let ops_stats = OpsStatsForInstance::new();

    deserialize_protobuf_with_options(
        &ops_stats,
        &current,
        &mut next,
        &mut response_data,
        SpecsResponseParseOptions::for_shared_preload(),
    )?;

    Ok(next)
}

// ------------------------------------------------------------------------------- [ String ]

fn get_string_from_shared(hash: u64) -> Option<&'static str> {
    match IMMORTAL_DATA.get() {
        Some(shared) => shared.strings.get(&hash).copied(),
        None => None,
    }
}

fn get_string_from_local<T: ToString>(hash: u64, value: T) -> Arc<String> {
    if let Some(string) = MUTABLE_STRINGS.get(hash) {
        return string;
    }

    MUTABLE_STRINGS.get_or_insert(hash, Arc::new(value.to_string()))
}

fn get_owned_string_from_local(hash: u64, value: String) -> Arc<String> {
    if let Some(string) = MUTABLE_STRINGS.get(hash) {
        return string;
    }

    MUTABLE_STRINGS.get_or_insert(hash, Arc::new(value))
}

// ------------------------------------------------------------------------------- [ Returnable ]

fn get_returnable_from_shared(hash: u64) -> Option<(&'static HashMap<String, RkyvValue>, u64)> {
    match IMMORTAL_DATA.get() {
        Some(shared) => shared.returnables.get(&hash).copied(),
        None => None,
    }
}

fn get_returnable_from_local(hash: u64, raw_string: &str) -> DynamicReturnable {
    if let Some((returnable, stable_hash)) = MUTABLE_RETURNABLES.get_with_metadata(hash) {
        return DynamicReturnable::from_cached_value(
            hash,
            DynamicReturnableValue::JsonPointer(returnable),
            stable_hash,
        );
    }

    let owned: HashMap<String, RkyvValue> = match serde_json::from_str(raw_string) {
        Ok(owned) => owned,
        Err(e) => {
            log_e!(TAG, "Failed to parse returnable from local: {}", e);
            return DynamicReturnable::from_pointer(hash, Arc::new(HashMap::new()));
        }
    };

    intern_owned_returnable(hash, owned)
}

// Dual publication drains this table to build V2. A fresh download would hit the
// same conflicting entry, so a detected collision must stop publication.
pub(super) fn intern_verified_returnable(
    hash: u64,
    stable_hash: u64,
    owned: Arc<HashMap<String, RkyvValue>>,
) -> Result<DynamicReturnable, StatsigErr> {
    let (value, cached_hash) =
        MUTABLE_RETURNABLES.get_or_insert_with_metadata(hash, Arc::clone(&owned), stable_hash);
    if cached_hash != stable_hash || (!Arc::ptr_eq(&value, &owned) && value != owned) {
        return Err(StatsigErr::SerializationError(
            "Interner hash collision while reusing a verified remote value".into(),
        ));
    }
    Ok(DynamicReturnable::from_cached_value(
        hash,
        DynamicReturnableValue::JsonPointer(value),
        stable_hash,
    ))
}

fn intern_owned_returnable(hash: u64, owned: HashMap<String, RkyvValue>) -> DynamicReturnable {
    let stable_hash = owned_returnable_stable_hash(&owned);
    intern_with_stable_hash(hash, owned, stable_hash)
}

fn intern_with_stable_hash(
    hash: u64,
    owned: HashMap<String, RkyvValue>,
    stable_hash: u64,
) -> DynamicReturnable {
    let (returnable, stable_hash) =
        MUTABLE_RETURNABLES.get_or_insert_with_metadata(hash, Arc::new(owned), stable_hash);
    DynamicReturnable::from_cached_value(
        hash,
        DynamicReturnableValue::JsonPointer(returnable),
        stable_hash,
    )
}

// ------------------------------------------------------------------------------- [ Evaluator Value ]

fn evaluator_value_hash(bytes: &[u8], array_key_mode: EvaluatorArrayKeyMode) -> u64 {
    match array_key_mode {
        EvaluatorArrayKeyMode::Normalized => hashing::hash_one(bytes),
        // Keep exact targets separate from normalized targets in all stores,
        // including existing mmap artifacts that only retain one casing.
        EvaluatorArrayKeyMode::ExactCase => {
            hashing::hash_one(("statsig-exact-case-target-v1", bytes))
        }
    }
}

fn get_evaluator_value_from_mmap(hash: u64) -> Option<EvaluatorValue> {
    let (value, regex) = get_archived_evaluator_value_from_mmap(hash)?;

    if regex.is_none() && MMAP_EVALUATOR_OVERRIDE_EXISTS.load(Ordering::Acquire) {
        if let Some(value) =
            get_evaluator_value_from_local(hash).filter(|value| value.regex_value.is_some())
        {
            return Some(EvaluatorValue::from_pointer(hash, value));
        }
    }

    Some(EvaluatorValue::from_mmap(hash, value, regex))
}

fn get_evaluator_value_from_shared(hash: u64) -> Option<&'static MemoizedEvaluatorValue> {
    match IMMORTAL_DATA.get() {
        Some(shared) => shared.evaluator_values.get(&hash).copied(),
        None => None,
    }
}

fn get_evaluator_value_from_local(hash: u64) -> Option<Arc<MemoizedEvaluatorValue>> {
    MUTABLE_EVALUATOR_VALUES.get(hash)
}

fn get_or_create_evaluator_value_from_local(
    hash: u64,
    value: Cow<'_, RawValue>,
    array_key_mode: EvaluatorArrayKeyMode,
) -> Arc<MemoizedEvaluatorValue> {
    if let Some(evaluator_value) = MUTABLE_EVALUATOR_VALUES.get(hash) {
        return evaluator_value;
    }

    let ptr = Arc::new(MemoizedEvaluatorValue::from_raw_value_with_array_key_mode(
        value,
        array_key_mode,
    ));
    MUTABLE_EVALUATOR_VALUES.get_or_insert(hash, ptr)
}

// ------------------------------------------------------------------------------- [ Helpers ]

fn mutable_to_immortal(
    specs_responses: Vec<SpecsResponseFull>,
) -> Result<ImmortalData, StatsigErr> {
    let strings = MUTABLE_STRINGS.take_live();
    let returnables =
        MUTABLE_RETURNABLES.take_live_map(|hash, value, stable_hash| (hash, value, stable_hash));
    let evaluator_values = MUTABLE_EVALUATOR_VALUES.take_live();
    let mut immortal = ImmortalData::default();

    for (hash, arc) in strings {
        let raw = Arc::into_raw(arc);
        let leaked: &'static str = unsafe { &*raw };
        immortal.strings.insert(hash, leaked);
    }

    for (hash, returnable, stable_hash) in returnables {
        let raw_returnable = Arc::into_raw(returnable);
        let leaked = unsafe { &*raw_returnable };
        immortal.returnables.insert(hash, (leaked, stable_hash));
    }

    for (hash, evaluator_value) in evaluator_values {
        let raw_evaluator_value = Arc::into_raw(evaluator_value);
        let leaked = unsafe { &*raw_evaluator_value };
        immortal.evaluator_values.insert(hash, leaked);
    }

    for response in specs_responses {
        try_insert_specs(response.feature_gates, &mut immortal.feature_gates);
        try_insert_specs(response.dynamic_configs, &mut immortal.dynamic_configs);
        try_insert_specs(response.layer_configs, &mut immortal.layer_configs);
    }

    Ok(immortal)
}

fn take_mutable_data() -> MutableData {
    MutableData {
        strings: MUTABLE_STRINGS.take_live(),
        returnables: MUTABLE_RETURNABLES.take_live(),
        evaluator_values: MUTABLE_EVALUATOR_VALUES.take_live(),
    }
}

fn try_insert_specs(source: SpecsHashMap, destination: &mut AHashMap<u64, &'static Spec>) {
    for (name, spec_ptr) in source.0.into_iter() {
        let Some(spec) = spec_ptr.into_pointer() else {
            continue;
        };

        if spec.checksum.is_none() {
            // no point doint this if there is no checksum field to verify against later
            continue;
        }

        let raw_spec = Arc::into_raw(spec);
        let spec = unsafe { &*raw_spec };
        destination.insert(name.hash, spec);
    }
}

// ------------------------------------------------------------------------------- [ Helper Implementations ]

impl EvaluatorValue {
    fn from_mmap(
        hash: u64,
        evaluator_value: &'static ArchivedMmapEvaluatorValue,
        regex: Option<&'static FancyRegex>,
    ) -> Self {
        Self {
            hash,
            inner: EvaluatorValueInner::Mmap(
                crate::evaluation::evaluator_value::MmapEvaluatorValueHandle::new(
                    evaluator_value,
                    regex,
                ),
            ),
        }
    }

    fn from_static(hash: u64, evaluator_value: &'static MemoizedEvaluatorValue) -> Self {
        Self {
            hash,
            inner: EvaluatorValueInner::Static(evaluator_value),
        }
    }

    fn from_pointer(hash: u64, pointer: Arc<MemoizedEvaluatorValue>) -> Self {
        Self {
            hash,
            inner: EvaluatorValueInner::Pointer(pointer),
        }
    }
}

impl DynamicReturnable {
    fn from_static(
        hash: u64,
        returnable: &'static HashMap<String, RkyvValue>,
        stable_hash: u64,
    ) -> Self {
        Self::from_cached_value(
            hash,
            DynamicReturnableValue::JsonStatic(returnable),
            stable_hash,
        )
    }

    fn from_archived(
        hash: u64,
        returnable: &'static ArchivedHashMap<ArchivedString, ArchivedRkyvValue>,
    ) -> Self {
        Self::from_archived_value(hash, returnable)
    }

    fn from_pointer(hash: u64, pointer: Arc<HashMap<String, RkyvValue>>) -> Self {
        Self::from_interned_value(hash, DynamicReturnableValue::JsonPointer(pointer))
    }
}

impl InternedString {
    pub(crate) fn from_static(hash: u64, string: &'static str) -> Self {
        Self {
            hash,
            value: InternedStringValue::Static(string),
        }
    }

    fn from_pointer(hash: u64, pointer: Arc<String>) -> Self {
        Self {
            hash,
            value: InternedStringValue::Pointer(pointer),
        }
    }
}

#[cfg(test)]
#[path = "__tests__/mutable_store_metadata_tests.rs"]
mod mutable_store_metadata_tests;

#[cfg(test)]
mod mutable_store_tests {
    use super::MutableStore;
    use std::sync::{Arc, Barrier};

    #[test]
    fn concurrent_insertions_share_one_live_value() {
        const THREAD_COUNT: usize = 16;
        let store = Arc::new(MutableStore::<String>::default());
        let start = Arc::new(Barrier::new(THREAD_COUNT));

        let threads = (0..THREAD_COUNT)
            .map(|_| {
                let store = Arc::clone(&store);
                let start = Arc::clone(&start);
                std::thread::spawn(move || {
                    start.wait();
                    store.get_or_insert(42, Arc::new("shared".to_owned()))
                })
            })
            .collect::<Vec<_>>();
        let handles = threads
            .into_iter()
            .map(|thread| thread.join().expect("interner thread should finish"))
            .collect::<Vec<_>>();

        assert!(handles.iter().all(|value| Arc::ptr_eq(value, &handles[0])));
    }

    #[test]
    fn dead_value_is_replaced() {
        let store = MutableStore::<String>::default();
        let first = store.get_or_insert(42, Arc::new("first".to_owned()));
        let weak_first = Arc::downgrade(&first);
        drop(first);

        assert!(store.get(42).is_none());

        let second = store.get_or_insert(42, Arc::new("second".to_owned()));
        assert!(weak_first.upgrade().is_none());
        assert_eq!(second.as_str(), "second");
        assert_eq!(store.live_len(), 1);
    }

    #[test]
    fn dead_entries_are_bounded_by_periodic_sweeps() {
        let store = MutableStore::<String>::default();

        for hash in 0..super::WEAK_STORE_SWEEP_INTERVAL as u64 {
            drop(store.get_or_insert(hash, Arc::new(hash.to_string())));
        }

        assert_eq!(store.live_len(), 0);
        assert_eq!(store.stored_len(), 1);
    }

    #[test]
    fn take_live_retires_the_old_table() {
        let store = MutableStore::<String>::default();
        let live = store.get_or_insert(1, Arc::new("live".to_owned()));
        drop(store.get_or_insert(2, Arc::new("dead".to_owned())));

        assert!(store.stored_capacity() > 0);
        let taken = store.take_live();

        assert!(Arc::ptr_eq(
            &taken.iter().find(|(hash, _)| *hash == 1).unwrap().1,
            &live
        ));
        assert!(!taken.iter().any(|(hash, _)| *hash == 2));
        assert_eq!(store.stored_len(), 0);
        assert_eq!(store.stored_capacity(), 0);
    }

    #[test]
    fn take_live_releases_weak_metadata_before_a_batch_drop() {
        const BATCH_SIZE: u64 = 1024;

        let store = MutableStore::<String>::default();
        let handles = (0..BATCH_SIZE)
            .map(|hash| store.get_or_insert(hash, Arc::new(hash.to_string())))
            .collect::<Vec<_>>();
        assert!(store.stored_capacity() >= BATCH_SIZE as usize);

        let taken = store.take_live();

        assert_eq!(taken.len(), BATCH_SIZE as usize);
        assert_eq!(store.stored_len(), 0);
        assert_eq!(store.stored_capacity(), 0);

        drop(handles);
        assert!(taken.iter().all(|(_, value)| Arc::strong_count(value) == 1));
        drop(taken);
        assert_eq!(store.stored_len(), 0);
    }
}
