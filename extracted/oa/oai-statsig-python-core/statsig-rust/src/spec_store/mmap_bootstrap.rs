//! Prepare the initial evaluator state without starting an SDK or its runtime.
//! Preload once in the process that forks workers. Each child attaches a
//! compatible snapshot to its own store and refreshes independently.
//! A replacement worker inherits the parent's original snapshot.

use super::{ConfigSyncCursor, SharedConfigUpdate, SpecStore, SpecStoreData};
use crate::{
    SpecsSource, StatsigErr,
    interned_values::{
        InternedStore, MmapPreloadReport,
        interned_store::{
            DirectMmapSnapshot, MmapPreloadBatch, MmapProjectId, MmapPublication, PreloadMode,
        },
        mmap_data_v3::MmapDataV3,
    },
    specs_response::specs_hash_map::SpecDecodeStats,
};
use std::{
    sync::{Arc, OnceLock, atomic::Ordering},
    time::Duration,
};

/// An indexed evaluator archive that a single-threaded parent can load before forking.
pub struct MmapSpecs {
    data: Arc<SpecStoreData>,
    publication: MmapPublication,
}

struct Preloaded {
    bootstrap: bool,
    projects: Vec<MmapSpecs>,
}

static PRELOADED: OnceLock<Preloaded> = OnceLock::new();

impl MmapSpecs {
    /// Preload all keys once in the process that forks workers. Keep that
    /// process single-threaded at every fork. Enable reads with
    /// `STATSIG_ENABLE_MMAP_SPECS=1` in the parent and workers.
    ///
    /// In a standard build, a required key can use V2 only if its manifest
    /// omits both `v3` and `v3_split`. The SDK skips optional keys without
    /// usable V3. The report gives each key's format in input order.
    ///
    /// The SDK key selects the snapshot. Workers refresh through their own
    /// specs endpoints. Only share a key and directory across endpoints that
    /// serve the same specs. By default, snapshots have no age limit.
    ///
    /// # Errors
    ///
    /// An unusable required key fails the whole batch, even if it has valid
    /// V2 alongside invalid V3. Once a nonempty batch is registered, further
    /// calls fail. Pinned V3 files count toward the process limit of 64
    /// even if registration fails.
    pub fn preload_keys(
        required_sdk_keys: &[&str],
        optional_sdk_keys: &[&str],
    ) -> Result<MmapPreloadReport, StatsigErr> {
        Self::preload(required_sdk_keys, optional_sdk_keys, None)
    }

    /// Like [`Self::preload_keys`], with an optional V3 age limit checked at preload
    /// and again when each worker attaches. The limit does not apply to V2.
    pub fn preload(
        required_sdk_keys: &[&str],
        optional_sdk_keys: &[&str],
        max_age: Option<Duration>,
    ) -> Result<MmapPreloadReport, StatsigErr> {
        Self::preload_batch(
            required_sdk_keys,
            optional_sdk_keys,
            PreloadMode::Bootstrap(max_age),
        )
    }

    pub(crate) fn preload_batch(
        required_sdk_keys: &[&str],
        optional_sdk_keys: &[&str],
        mode: PreloadMode<'_>,
    ) -> Result<MmapPreloadReport, StatsigErr> {
        let batch = MmapPreloadBatch::lock();
        if PRELOADED.get().is_some() {
            return Err(StatsigErr::InvalidOperation(
                "Evaluator mmap specs are already preloaded".into(),
            ));
        }
        if !Self::enabled() {
            return MmapPreloadReport::prepare(
                required_sdk_keys,
                optional_sdk_keys,
                MmapDataV3::FORMAT_VERSION,
                |_| {
                    Err(StatsigErr::InvalidOperation(
                        "Evaluator mmap preload requires STATSIG_ENABLE_MMAP_SPECS=1".into(),
                    ))
                },
            );
        }
        let (archives, report) = batch.preload(required_sdk_keys, optional_sdk_keys, mode)?;
        if report.loaded > 0 {
            let handles = Preloaded {
                bootstrap: matches!(mode, PreloadMode::Bootstrap(_)),
                projects: archives.into_iter().map(Self::from_archive).collect(),
            };
            PRELOADED.set(handles).map_err(|_| {
                StatsigErr::InvalidOperation("Evaluator mmap specs are already preloaded".into())
            })?;
        }
        Ok(report)
    }

    /// Open a V3 snapshot of any age without starting an SDK.
    /// Returns `None` if reads are disabled or the file is missing or incompatible.
    pub fn load(sdk_key: &str) -> Option<Self> {
        Self::load_with_max_age(sdk_key, None)
    }

    /// Like [`Self::load`], with a limit checked at load and worker attachment.
    pub fn load_with_max_age(sdk_key: &str, max_age: impl Into<Option<Duration>>) -> Option<Self> {
        Self::load_for_store(sdk_key, max_age.into(), false)
    }

    fn load_for_store(
        sdk_key: &str,
        max_age: Option<Duration>,
        require_session_update_mode: bool,
    ) -> Option<Self> {
        if !Self::enabled() {
            return None;
        }
        let archive = InternedStore::read_mmap_specs(sdk_key, max_age, require_session_update_mode)
            .ok()??;
        Some(Self::from_archive(archive))
    }

    fn from_archive(archive: DirectMmapSnapshot) -> Self {
        let specs = archive.specs;
        let total =
            specs.feature_gates.len() + specs.dynamic_configs.len() + specs.layer_configs.len();
        let data = Arc::new(SpecStoreData {
            source: SpecsSource::Bootstrap,
            time_received_at: Some(archive.publication.published_at_ms),
            sync_cursor: ConfigSyncCursor {
                lcut: specs.time,
                checksum: specs.checksum.clone(),
            },
            snapshot: Arc::new(specs),
            field_checksums: archive.field_checksums,
            verified_remote_values: Arc::new(archive.verified_remote_values),
            spec_decode_stats: SpecDecodeStats { total, mmap: total },
            ..SpecStoreData::default()
        });
        Self {
            data,
            publication: archive.publication,
        }
    }

    pub(crate) fn preloaded(project: MmapProjectId) -> Option<&'static Self> {
        PRELOADED
            .get()?
            .projects
            .iter()
            .find(|s| s.publication.project == project)
    }

    pub(crate) fn snapshot(&self) -> &crate::specs_response::spec_types::SpecsResponseFull {
        &self.data.snapshot
    }

    pub(crate) fn verified_values(
        &self,
    ) -> &crate::specs_response::proto_specs::VerifiedRemoteConfigValues {
        &self.data.verified_remote_values
    }

    pub(crate) fn enabled() -> bool {
        std::env::var_os("STATSIG_ENABLE_MMAP_SPECS").as_deref() == Some(std::ffi::OsStr::new("1"))
    }
}

impl SpecStore {
    pub(crate) fn has_mmap_bootstrap(&self) -> bool {
        self.mmap_attached.load(Ordering::Relaxed)
    }

    pub(crate) fn preloaded_mmap_specs(&self) -> Option<&'static MmapSpecs> {
        MmapSpecs::preloaded(self.mmap_project_id)
    }

    pub(crate) fn worker_bootstrap_specs(&self) -> Option<&'static MmapSpecs> {
        if !PRELOADED.get()?.bootstrap {
            return None;
        }
        self.preloaded_mmap_specs()
    }

    pub(crate) fn attach_mmap_specs(
        &self,
        sdk_key: &str,
        specs: Option<&MmapSpecs>,
        worker_limit: Option<Duration>,
    ) -> Result<(), &'static str> {
        let specs = match specs {
            Some(specs) => specs,
            None => {
                &MmapSpecs::load_for_store(sdk_key, worker_limit, self.preserve_session_update_mode)
                    .ok_or("no_usable_publication")?
            }
        };
        if specs.publication.project != self.mmap_project_id {
            return Err("key_mismatch");
        }
        if !specs
            .publication
            .supports_session_mode(self.preserve_session_update_mode)
        {
            return Err("session_modes_missing");
        }
        if specs.publication.expired(worker_limit) {
            return Err("age_limit");
        }
        // This check can elect a writer, so only run it for a usable snapshot.
        // Writers need a full response to publish to their readers.
        if let Some(store) = &self.data_store {
            #[cfg(feature = "ffi-support")]
            let read_only = store
                .try_is_read_only(crate::data_store_interface::RoleCheck(()))
                .ok_or("unknown_datastore_role")?;
            #[cfg(not(feature = "ffi-support"))]
            let read_only = store.is_read_only();
            if !read_only {
                return Err("writable_datastore");
            }
        }

        let _scope = self.output_policy.enter();
        if let Some(configs) = &self.global_configs {
            configs.apply_specs(
                &specs.data.snapshot,
                specs.data.lcut(),
                false,
                SharedConfigUpdate::MmapAttachment,
                self.ops_stats.remote_telemetry_disabled(),
            );
        }
        self.mmap_attached.store(true, Ordering::Relaxed);
        self.pending_events.lock().stage_mmap_bootstrap(&specs.data);
        self.publish_data(Arc::clone(&specs.data));
        Ok(())
    }
}

#[cfg(test)]
mod tests;
