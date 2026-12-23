//! Per-version lazy DC state. A completed old request can only populate its own
//! detached slot, never replace a config in a newer store snapshot.
//!
//! The parser retains the original spec and remote references in DeferredConfig.
//! Resolution delegates downloading, verification, and value reuse to the existing
//! hydrator. Completed values stay in the revision's in-memory slot; this path does
//! not rewrite persistent DataStore snapshots or mmap artifacts.

use std::{
    collections::HashMap,
    sync::{
        Arc, OnceLock,
        atomic::{AtomicBool, Ordering},
    },
    time::{Duration, Instant},
};

use prost::Message;
use rand::RngExt;
use serde_json::value::{RawValue, to_raw_value};
use sha2::{Digest, Sha256};
use tokio::sync::Semaphore;

use crate::{
    StatsigErr, StatsigOptions,
    interned_string::InternedString,
    interned_values::{InternedStore, interned_store::MmapProjectId},
    networking::{DEFAULT_CDN_SPECS_URL, NetworkClient, ResponseData, providers::ProviderScope},
    observability::{
        observability_client_adapter::{MetricType, ObservabilityEvent},
        ops_stats::OpsStatsForInstance,
    },
    specs_adapter::remote_config_value_hydrator::{
        RemoteConfigValueHydrator, StoreHydrationOptions, VerifiedRemoteValues,
    },
    specs_response::{
        proto_specs::{VerifiedRemoteConfigValues, spec_with_remote_values},
        spec_types::{Spec, SpecsResponseFull},
        specs_hash_map::SpecPointer,
        statsig_config_specs as pb,
    },
};

use super::{SpecStore, blob_repair::ConditionMap};

#[path = "lazy_dynamic_config_refresh.rs"]
mod refresh;

// Deadline for load/admission work. A synchronous getter has a separate short
// wait budget; its timeout leaves the shared download running.
const LOAD_TIMEOUT: Duration = Duration::from_secs(30);
const MAX_CONFIG_LOADS: usize = 8;

fn retry_delay(attempts: u32) -> Duration {
    retry_delay_with_rng(attempts, &mut crate::utils::random::rng())
}

fn retry_delay_with_rng(attempts: u32, rng: &mut impl rand::Rng) -> Duration {
    // Equal jitter keeps a nonzero cooldown and spreads retries even once the
    // exponential window reaches its cap. Draw once per failed revision attempt;
    // all callers share the stored deadline instead of drawing their own delay.
    let ceiling_ms = (100_u64 << attempts.clamp(1, 6)).min(5_000);
    Duration::from_millis(rng.random_range(ceiling_ms / 2..=ceiling_ms))
}

#[cfg(test)]
#[path = "__tests__/lazy_compilation_tests.rs"]
mod compilation_tests;

#[cfg(test)]
#[path = "__tests__/lazy_dynamic_config_retry_tests.rs"]
mod retry_tests;

#[cfg(all(test, not(feature = "custom_network_provider")))]
#[path = "__tests__/lazy_dynamic_config_admission_tests.rs"]
mod admission_tests;

#[cfg(all(test, not(feature = "custom_network_provider")))]
#[path = "__tests__/lazy_dynamic_config_runtime_tests.rs"]
mod runtime_tests;

// Preserve the original payload for hydration; the evaluation template below
// deliberately removes remote references and blanks return values.
enum DeferredWire {
    Json(Box<RawValue>),
    Protobuf { bytes: Vec<u8>, checksum: String },
}

// The ready spec and its verification metadata share parsed value backing.
// These proofs permit later downloads to be skipped when remote metadata matches.
#[derive(Clone)]
pub(crate) struct ResolvedConfig {
    pub(crate) pointer: SpecPointer,
    pub(crate) verified: Arc<VerifiedRemoteValues>,
}

#[derive(Default)]
struct LoadState {
    // Retained when a completed attempt is replaced by a retry. The attempt's
    // result and cooldown live only in its shared completion below.
    attempts: u32,
    shared_load: Option<Arc<LazyDynamicConfigLoad>>,
}

#[derive(Clone)]
struct BoundSource {
    url: String,
    identity: String,
}

// One slot per spec revision and source, rather than one mutable slot per name.
// A refresh may retain this slot only when matches() confirms both identities.
pub(crate) struct DeferredConfig {
    // Rules/targeting remain available while values are pending. Empty template
    // values are not a successfully loaded config result.
    pub(crate) template: Spec,
    wire: DeferredWire,
    identity: [u8; 32],
    source_url: OnceLock<BoundSource>,
    // Filled once for this revision. Detached older revisions keep their own slot.
    resolved: OnceLock<ResolvedConfig>,
    pub(crate) fallback: OnceLock<(ResolvedConfig, ConditionMap)>,
    // One shared job per revision, with retry history preserved across attempts.
    // Only held while inspecting or updating state, never during a download/wait.
    load_state: parking_lot::Mutex<LoadState>,
}

#[derive(Default)]
struct LoadCompletion {
    result: Option<Result<(), StatsigErr>>,
    retry_at: Option<Instant>,
}

/// One completion per requested config revision, shared by async and sync callers.
pub(crate) struct LazyDynamicConfigLoad {
    // Identify the loaded revision without forming a cycle: its DeferredConfig
    // already owns this job through load_state.shared_load.
    slot: Option<std::sync::Weak<DeferredConfig>>,
    // A provisional shared job can be observed before runtime registration.
    // Failure to admit it is retryable without the download-failure cooldown.
    admitted: AtomicBool,
    runtime_id: Option<tokio::runtime::Id>,
    completion: parking_lot::Mutex<LoadCompletion>,
    notified: tokio::sync::Notify,
    changed: parking_lot::Condvar,
}

impl LazyDynamicConfigLoad {
    fn new(
        slot: Option<&Arc<DeferredConfig>>,
        result: Option<Result<(), StatsigErr>>,
        runtime_id: Option<tokio::runtime::Id>,
    ) -> Self {
        Self {
            slot: slot.map(Arc::downgrade),
            admitted: AtomicBool::new(false),
            runtime_id,
            completion: parking_lot::Mutex::new(LoadCompletion {
                result,
                retry_at: None,
            }),
            notified: tokio::sync::Notify::new(),
            changed: parking_lot::Condvar::new(),
        }
    }

    fn complete(&self, result: Result<(), StatsigErr>, retry_at: Option<Instant>) {
        let mut completion = self.completion.lock();
        if completion.result.is_some() {
            return;
        }
        completion.result = Some(result);
        completion.retry_at = retry_at;
        drop(completion);
        self.notified.notify_waiters();
        self.changed.notify_all();
    }

    fn reuse_outcome(
        &self,
        deadline: Option<Instant>,
    ) -> Result<Option<&'static str>, StartLoadError> {
        let completion = match deadline {
            Some(deadline) => self
                .completion
                .try_lock_until(deadline)
                .ok_or_else(admission_timeout)?,
            None => self.completion.lock(),
        };
        Ok(match &completion.result {
            None => Some("shared_wait"),
            Some(Ok(())) => Some("ready"),
            Some(Err(_))
                if completion
                    .retry_at
                    .is_some_and(|deadline| Instant::now() >= deadline) =>
            {
                None
            }
            Some(Err(_)) => Some("backoff"),
        })
    }

    /// Wait only for this caller's remaining budget. Dropping or timing out the
    /// wait leaves the shared job running, without spawning a waiter task.
    /// None means this caller timed out; Some(Err(_)) is a completed load failure.
    pub(crate) fn wait_until(&self, deadline: Instant) -> Option<Result<(), StatsigErr>> {
        // SDK callbacks can synchronously join the download scheduled on their
        // own executor. Inspect completion without occupying its worker.
        let deadline = if tokio::runtime::Handle::try_current()
            .ok()
            .is_some_and(|runtime| self.runtime_id == Some(runtime.id()))
        {
            Instant::now()
        } else {
            deadline
        };
        let mut completion = self.completion.try_lock_until(deadline)?;
        loop {
            if let Some(result) = &completion.result {
                return Some(result.clone());
            }
            let remaining = deadline.checked_duration_since(Instant::now())?;
            self.changed.wait_for(&mut completion, remaining);
        }
    }

    async fn wait(&self) -> Result<(), StatsigErr> {
        loop {
            let notified = self.notified.notified();
            tokio::pin!(notified);
            // Register first: completion can otherwise occur after the state
            // check but before the notification future is first polled.
            notified.as_mut().enable();
            if let Some(result) = self.completion.lock().result.clone() {
                return result;
            }
            notified.await;
        }
    }
}

// Wake waiters if the owned task is aborted. complete() is idempotent, so this
// fallback cannot overwrite a result already published by normal completion.
struct LoadCompletionGuard(Arc<LazyDynamicConfigLoad>);

impl Drop for LoadCompletionGuard {
    fn drop(&mut self) {
        // Normal completion already supplied its deadline (or succeeded). Avoid
        // drawing unused jitter when this cancellation guard is then dropped.
        if self.0.completion.lock().result.is_some() {
            return;
        }
        self.0.complete(
            Err(StatsigErr::InvalidOperation(
                "Lazy dynamic config job was cancelled".into(),
            )),
            // A caller's admission timeout did not attempt a download. Wake its
            // waiters, but let the next caller retry immediately after contention.
            Some(
                Instant::now()
                    + if self.0.admitted.load(Ordering::Acquire) {
                        retry_delay(1)
                    } else {
                        Duration::ZERO
                    },
            ),
        );
    }
}

fn admission_timeout() -> StartLoadError {
    StartLoadError::Failed(StatsigErr::InvalidOperation(
        "Lazy dynamic config admission deadline exceeded".into(),
    ))
}

enum StartLoadError {
    Capacity,
    Failed(StatsigErr),
}

impl StartLoadError {
    fn into_error(self) -> StatsigErr {
        match self {
            Self::Capacity => {
                StatsigErr::InvalidOperation("Lazy dynamic config job capacity is full".into())
            }
            Self::Failed(error) => error,
        }
    }
}

impl DeferredConfig {
    pub(crate) fn from_json(raw: &str) -> Result<Self, StatsigErr> {
        let mut fields: HashMap<String, Box<RawValue>> =
            serde_json::from_str(raw).map_err(|error| {
                StatsigErr::JsonParseError("LazyDynamicConfig".into(), error.to_string())
            })?;
        fields.insert(
            "defaultValue".into(),
            to_raw_value(&serde_json::json!({})).unwrap(),
        );
        fields.remove("remoteConfigMetadata");
        if let Some(raw_rules) = fields.get("rules") {
            let mut rules: Vec<HashMap<String, Box<RawValue>>> =
                serde_json::from_str(raw_rules.get()).map_err(|error| {
                    StatsigErr::JsonParseError("LazyDynamicConfig".into(), error.to_string())
                })?;
            for rule in &mut rules {
                rule.insert(
                    "returnValue".into(),
                    to_raw_value(&serde_json::json!({})).unwrap(),
                );
                rule.remove("remoteConfigMetadata");
            }
            fields.insert("rules".into(), to_raw_value(&rules).unwrap());
        }
        let template =
            serde_json::from_slice(&serde_json::to_vec(&fields).unwrap()).map_err(|error| {
                StatsigErr::JsonParseError("LazyDynamicConfig".into(), error.to_string())
            })?;
        Ok(Self {
            template,
            identity: Sha256::digest(raw.as_bytes()).into(),
            wire: DeferredWire::Json(RawValue::from_string(raw.to_owned()).unwrap()),
            source_url: OnceLock::new(),
            resolved: OnceLock::new(),
            fallback: OnceLock::new(),
            load_state: parking_lot::Mutex::new(LoadState::default()),
        })
    }

    pub(crate) fn from_protobuf(bytes: &[u8], checksum: &str) -> Result<Self, StatsigErr> {
        let mut spec = pb::Spec::decode(bytes).map_err(|error| {
            StatsigErr::ProtobufParseError("LazyDynamicConfig".into(), error.to_string())
        })?;
        spec.default_value = Some(pb::ReturnValue {
            value: Some(pb::return_value::Value::RawValue(b"{}".to_vec())),
        });
        spec.remote_config_metadata = None;
        for rule in &mut spec.rules {
            rule.return_value = Some(pb::ReturnValue {
                value: Some(pb::return_value::Value::RawValue(b"{}".to_vec())),
            });
            rule.remote_config_metadata = None;
        }
        let template = spec_with_remote_values(checksum.to_owned(), spec, None)?;
        let mut identity = Sha256::new();
        identity.update(checksum.as_bytes());
        identity.update([0]);
        identity.update(bytes);
        Ok(Self {
            template,
            identity: identity.finalize().into(),
            wire: DeferredWire::Protobuf {
                bytes: bytes.to_vec(),
                checksum: checksum.to_owned(),
            },
            source_url: OnceLock::new(),
            resolved: OnceLock::new(),
            fallback: OnceLock::new(),
            load_state: parking_lot::Mutex::new(LoadState::default()),
        })
    }

    pub(crate) fn bind_source(&self, source_url: &str) {
        self.source_url.get_or_init(|| {
            // These polling parameters are emitted by get_request_args.
            // Retain unknown auth/routing query bytes in the cache identity,
            // and keep the original URL for the hydrator's strict validation.
            let identity = url::Url::parse(source_url)
                .map(|mut source| {
                    if let Some(query) = source.query().map(str::to_owned) {
                        let retained: Vec<_> = query
                            .split('&')
                            .filter(|pair| {
                                !matches!(
                                    pair.split('=').next(),
                                    Some("sinceTime" | "checksum" | "accept_deltas")
                                )
                            })
                            .collect();
                        let query = (!retained.is_empty()).then(|| retained.join("&"));
                        source.set_query(query.as_deref());
                    }
                    source.set_fragment(None);
                    source.to_string()
                })
                .unwrap_or_else(|_| source_url.to_owned());
            BoundSource {
                url: source_url.to_owned(),
                identity,
            }
        });
    }

    pub(crate) fn matches(&self, other: &Self) -> bool {
        self.identity == other.identity
            && self.source_url.get().map(|source| &source.identity)
                == other.source_url.get().map(|source| &source.identity)
    }

    pub(crate) fn available(&self) -> Option<&ResolvedConfig> {
        self.fallback
            .get()
            .map(|(config, _)| config)
            .or_else(|| self.ready())
    }

    pub(crate) fn ready(&self) -> Option<&ResolvedConfig> {
        self.resolved.get()
    }
}

type BindingWait = fn(&mut (dyn FnMut() + Send));

pub(crate) struct LazyConfigResolver {
    wait_with_binding: OnceLock<BindingWait>,
    network: Arc<NetworkClient>,
    runtime: Arc<crate::StatsigRuntime>,
    refreshes: Arc<refresh::RefreshQueue>,
    store: OnceLock<std::sync::Weak<SpecStore>>,
    hydrator: Arc<RemoteConfigValueHydrator>,
    source_url: String,
    // Bound shared load jobs from before spawning through fetching and publication.
    jobs: Arc<Semaphore>,
    load_started: tokio::sync::Notify,
    closed: AtomicBool,
    ops: Arc<OpsStatsForInstance>,
}

impl LazyConfigResolver {
    pub(crate) fn new(
        sdk_key: &str,
        options: &StatsigOptions,
        ops: Arc<OpsStatsForInstance>,
    ) -> Arc<Self> {
        let headers = crate::statsig_metadata::StatsigMetadata::get_constant_request_headers(
            sdk_key,
            options.service_name.as_deref(),
        );
        // An owned executor and independent built-in HTTP pools let downloads
        // progress even when a synchronous getter blocks the caller's runtime.
        let network = Arc::new(NetworkClient::new_with_provider_scope(
            sdk_key,
            Some(headers),
            Some(options),
            ProviderScope::Isolated,
        ));
        // Inherit verification flags only. An explicit load must not defer itself again.
        let mut hydrator =
            RemoteConfigValueHydrator::new_with_ops_stats(Arc::clone(&network), Arc::clone(&ops))
                .with_retry_jitter();
        hydrator.configure_verification(options);
        let resolver = Arc::new(Self {
            wait_with_binding: OnceLock::new(),
            hydrator: Arc::new(hydrator),
            network,
            runtime: crate::StatsigRuntime::get_runtime_with_options_and_owned_preference(
                options.sdk_runtime_thread_count,
                options.runtime_thread_start_callback.clone(),
                true,
            ),
            refreshes: Arc::default(),
            store: OnceLock::new(),
            source_url: options
                .remote_config_value_source_url
                .clone()
                .or_else(|| options.specs_url.clone())
                .unwrap_or_else(|| DEFAULT_CDN_SPECS_URL.to_owned()),
            jobs: Arc::new(Semaphore::new(MAX_CONFIG_LOADS)),
            load_started: tokio::sync::Notify::new(),
            closed: AtomicBool::new(false),
            ops,
        });
        let weak_resolver = Arc::downgrade(&resolver);
        resolver
            .runtime
            .on_owned_runtime_started(move |runtime, deadline| {
                if let Some(resolver) = weak_resolver.upgrade() {
                    resolver.refreshes.start_on(&resolver, runtime, deadline);
                }
            });
        resolver.refreshes.start(&resolver);
        resolver
    }

    pub(crate) fn shutdown(&self) {
        self.closed.store(true, Ordering::Release);
        self.jobs.close();
        self.network.shutdown();
        self.runtime.shutdown();
    }

    fn record(&self, outcome: &str, elapsed: Option<Duration>) {
        self.ops.log(ObservabilityEvent::new_event(
            MetricType::Increment,
            "lazy_dynamic_config.count".to_owned(),
            1.0,
            Some(HashMap::from([("outcome".to_owned(), outcome.to_owned())])),
        ));
        if let Some(elapsed) = elapsed {
            self.ops.log(ObservabilityEvent::new_event(
                MetricType::Dist,
                "lazy_dynamic_config.latency".to_owned(),
                elapsed.as_secs_f64() * 1000.0,
                Some(HashMap::from([("outcome".to_owned(), outcome.to_owned())])),
            ));
        }
    }

    async fn resolve(
        &self,
        name: &InternedString,
        config: &DeferredConfig,
        project: MmapProjectId,
        verified: &VerifiedRemoteConfigValues,
    ) -> (Result<(), StatsigErr>, Option<Instant>) {
        if config.ready().is_some() {
            self.record("ready", None);
            return (Ok(()), None);
        }
        // Only the revision's shared job reaches this point. Starting that job
        // already enforces single-flight loading and the previous retry deadline.
        if self.closed.load(Ordering::Acquire) {
            return (
                Err(StatsigErr::InvalidOperation(
                    "Lazy dynamic config resolver is shut down".into(),
                )),
                None,
            );
        }
        let started = Instant::now();
        self.record("attempt", None);
        let result =
            tokio::time::timeout(LOAD_TIMEOUT, self.fetch(name, config, project, verified))
                .await
                .map_err(|_| {
                    StatsigErr::InvalidOperation("Lazy dynamic config loading timed out".into())
                })
                .and_then(|result| result);
        match result {
            Ok(resolved) if !self.closed.load(Ordering::Acquire) => {
                let _ = config.resolved.set(resolved);
                config.load_state.lock().attempts = 0;
                self.record("success", Some(started.elapsed()));
                (Ok(()), None)
            }
            result => {
                let error = result.err().unwrap_or_else(|| {
                    StatsigErr::InvalidOperation("Lazy dynamic config resolver is shut down".into())
                });
                let retry_at = {
                    let mut state = config.load_state.lock();
                    state.attempts = state.attempts.saturating_add(1);
                    Some(Instant::now() + retry_delay(state.attempts))
                };
                self.record("failure", Some(started.elapsed()));
                (Err(error), retry_at)
            }
        }
    }

    async fn refresh(
        &self,
        name: &InternedString,
        config: &Arc<DeferredConfig>,
    ) -> (bool, Option<Instant>) {
        let Some(store) = self.store.get().and_then(std::sync::Weak::upgrade) else {
            return (true, None);
        };
        let current = store.load_data();
        if !current
            .snapshot
            .dynamic_configs
            .get(name)
            .and_then(SpecPointer::deferred)
            .is_some_and(|installed| Arc::ptr_eq(installed, config))
        {
            // Reconciliation queues work just before publishing its snapshot.
            // Retry if the slot is not installed yet; newer updates remove stale entries.
            return (false, Some(Instant::now() + retry_delay(1)));
        }
        drop(current);
        // Background refreshes and getters share job capacity, one job per revision,
        // and the same retry deadline. A failed refresh retains its serving snapshot.
        let load = match store
            .start_dynamic_config_load(name.as_str(), Some(config))
            .await
        {
            Ok(Some(load)) => load,
            Ok(None) => return (true, None),
            Err(_) => return (false, Some(Instant::now() + retry_delay(1))),
        };
        let result = load.wait().await;
        let retry_at = load.completion.lock().retry_at;
        (result.is_ok(), retry_at)
    }

    async fn acquire_job_permit(&self) -> Result<tokio::sync::OwnedSemaphorePermit, StatsigErr> {
        tokio::time::timeout(LOAD_TIMEOUT, Arc::clone(&self.jobs).acquire_owned())
            .await
            .map_err(|_| {
                StatsigErr::InvalidOperation("Lazy dynamic config admission timed out".into())
            })?
            .map_err(|_| {
                StatsigErr::InvalidOperation("Lazy dynamic config resolver is shut down".into())
            })
    }

    async fn fetch(
        &self,
        name: &InternedString,
        config: &DeferredConfig,
        project: MmapProjectId,
        verified: &VerifiedRemoteConfigValues,
    ) -> Result<ResolvedConfig, StatsigErr> {
        let source = config
            .source_url
            .get()
            .map(|source| source.url.as_str())
            .unwrap_or(&self.source_url);
        match &config.wire {
            DeferredWire::Json(raw) => {
                // Wrap only the requested config to reuse the normal JSON hydration
                // and verification path. Default options leave deferral off here,
                // so this explicit load resolves the references instead of deferring again.
                let mut wrapper = serde_json::json!({"time": 1, "has_updates": true, "dynamic_configs": {}, "feature_gates": {}, "layer_configs": {}, "condition_map": {}, "experiment_to_layer": {}});
                let mut fields: HashMap<String, Box<RawValue>> =
                    serde_json::from_slice(&serde_json::to_vec(&wrapper.take()).unwrap()).unwrap();
                fields.insert(
                    "dynamic_configs".into(),
                    to_raw_value(&HashMap::from([(name.as_str(), raw.as_ref())])).unwrap(),
                );
                let mut data = ResponseData::from_bytes(serde_json::to_vec(&fields).unwrap());
                let options = StoreHydrationOptions::new(source, project);
                let update = self
                    .hydrator
                    .prepare_json_store_update(&mut data, options, verified, None)
                    .await?
                    .ok_or_else(|| {
                        StatsigErr::InvalidOperation("Deferred config has no remote values".into())
                    })?;
                let pointer = update
                    .values
                    .dynamic_configs
                    .get(name)
                    .cloned()
                    .ok_or_else(|| {
                        StatsigErr::InvalidOperation("Deferred config is malformed".into())
                    })?;
                let verified = update
                    .verified_remote_values
                    .get(name)
                    .cloned()
                    .unwrap_or_else(|| Arc::new(VerifiedRemoteValues::new()));
                Ok(ResolvedConfig { pointer, verified })
            }
            DeferredWire::Protobuf { bytes, checksum } => {
                let mut spec = pb::Spec::decode(bytes.as_slice()).map_err(|error| {
                    StatsigErr::ProtobufParseError("LazyDynamicConfig".into(), error.to_string())
                })?;
                let mut session = self
                    .hydrator
                    .begin_protobuf_hydration_with_trigger(source, None);
                // Seed the hydrator with verification-backed values from the live
                // snapshot and mmap. It fetches references that cannot safely reuse
                // those values; matching parsed JSON alone is not verification.
                session.set_previous_configs(verified);
                session
                    .set_previous_mmap_values(InternedStore::mapped_config_values(project, name));
                session.register_config_references(name, &spec, Some(source))?;
                let result = async {
                    session.download_registered_references().await?;
                    InternedStore::with_mmap_project(project, || {
                        let values = session.take_resolved_spec_values(&mut spec)?;
                        let pointer = SpecPointer::from_spec(spec_with_remote_values(
                            checksum.clone(),
                            spec,
                            Some(&values),
                        )?);
                        Ok(ResolvedConfig {
                            pointer,
                            verified: Arc::new(values.provenance),
                        })
                    })
                }
                .await;
                session.finish(result.as_ref().map(|_| ()));
                result
            }
        }
    }
}

#[cfg(test)]
#[path = "__tests__/lazy_dynamic_config_source_tests.rs"]
mod source_tests;

impl SpecStore {
    pub(crate) fn bind_lazy_refresh_store(self: &Arc<Self>) {
        if let Some(resolver) = &self.lazy_config_resolver {
            let _ = resolver.store.set(Arc::downgrade(self));
        }
    }

    fn publish_refreshed_dynamic_config(
        &self,
        name: &InternedString,
        config: &Arc<DeferredConfig>,
    ) -> Result<bool, StatsigErr> {
        let Some(ready) = config.ready() else {
            return Ok(false);
        };
        // A fresh slot leaves every existing snapshot pinned to its complete
        // last-good revision, including dependency walks already in progress.
        let next = match &config.wire {
            DeferredWire::Json(raw) => DeferredConfig::from_json(raw.get())?,
            DeferredWire::Protobuf { bytes, checksum } => {
                DeferredConfig::from_protobuf(bytes, checksum)?
            }
        };
        if let Some(source) = config.source_url.get() {
            let _ = next.source_url.set(source.clone());
        }
        let _ = next.resolved.set(ready.clone());
        let _guard = self
            .try_lock_for_update("refresh_lazy_dynamic_config")
            .ok_or_else(|| StatsigErr::LockFailure("Cannot publish lazy config refresh".into()))?;
        let latest = self.load_data();
        if !latest
            .snapshot
            .dynamic_configs
            .get(name)
            .and_then(SpecPointer::deferred)
            .is_some_and(|current| Arc::ptr_eq(current, config))
        {
            return Ok(true);
        }
        let mut updated = latest.as_ref().clone();
        let mut values = latest
            .snapshot
            .with_cursor(latest.snapshot.time, latest.snapshot.checksum.clone())
            .map_err(|error| {
                StatsigErr::JsonParseError("LazyConfigRefresh".into(), error.to_string())
            })?;
        values
            .dynamic_configs
            .insert(name.clone(), SpecPointer::from_deferred(next));
        updated.snapshot = Arc::new(values);
        updated.id_list_dependencies = Arc::default();
        updated.id_list_lookup_conditions = Arc::default();
        updated.gcir_evaluation_plan = Arc::default();
        let mut verified = latest.verified_remote_values.as_ref().clone();
        verified.insert(name.clone(), Arc::clone(&ready.verified));
        updated.verified_remote_values = Arc::new(verified);
        self.publish_data(updated);
        Ok(true)
    }

    #[cfg(feature = "testing")]
    #[doc(hidden)]
    pub async fn resolve_dynamic_config_for_testing(
        self: &Arc<Self>,
        name: &str,
    ) -> Result<(), StatsigErr> {
        self.bind_lazy_refresh_store();
        self.resolve_dynamic_config(name).await
    }

    #[cfg(feature = "testing")]
    #[doc(hidden)]
    pub fn is_dynamic_config_deferred_for_testing(&self, name: &str) -> bool {
        self.is_dynamic_config_deferred(name)
    }

    // Carry an unchanged revision's slot into the next snapshot so a refresh
    // preserves its loaded values or in-flight work instead of starting over.
    pub(super) fn reconcile_lazy_configs(
        &self,
        next: &mut SpecsResponseFull,
        verified: &mut VerifiedRemoteConfigValues,
    ) {
        let Some(resolver) = &self.lazy_config_resolver else {
            return;
        };
        let current = self.load_data();
        let same_routing = current.snapshot.app_id == next.app_id
            && current.snapshot.sdk_keys_to_app_ids == next.sdk_keys_to_app_ids
            && current.snapshot.hashed_sdk_keys_to_app_ids == next.hashed_sdk_keys_to_app_ids;
        let mut refreshes = Vec::new();
        for (name, pointer) in &mut next.dynamic_configs.0 {
            let Some(candidate) = pointer.deferred() else {
                continue;
            };
            candidate.bind_source(&resolver.source_url);
            if let Some(previous) = current.snapshot.dynamic_configs.get(name) {
                if previous
                    .deferred()
                    .is_some_and(|old| old.matches(candidate))
                {
                    *pointer = previous.clone();
                } else if same_routing {
                    let (old_view, pending, old_conditions) = previous.evaluation_view();
                    // Routing changes must take effect immediately. Otherwise retain the
                    // complete serving revision, including its own condition definitions.
                    let same_target_apps =
                        old_view.target_app_ids() == candidate.template.target_app_ids;
                    // Eager partial hydration can leave placeholder values behind.
                    // Only a complete serving revision is safe to reuse as a fallback.
                    if !pending && same_target_apps && current.had_complete_config(name) {
                        let ready = previous
                            .deferred()
                            .and_then(|old| old.available())
                            .cloned()
                            .unwrap_or_else(|| ResolvedConfig {
                                pointer: previous.clone(),
                                verified: current
                                    .verified_remote_values
                                    .get(name)
                                    .cloned()
                                    .unwrap_or_default(),
                            });
                        let mut conditions = ConditionMap::default();
                        let live = old_conditions.unwrap_or(&current.snapshot.condition_map);
                        let retained = current
                            .retained_conditions()
                            .and_then(|configs| configs.get(name));
                        for index in 0..old_view.rules_len() {
                            let rule = old_view.rule(index);
                            for offset in 0..rule.conditions_len() {
                                let id = rule.condition_id(offset);
                                if let Some(condition) =
                                    super::blob_repair::resolve_condition(id, live, retained)
                                {
                                    conditions.insert(id.to_interned(), condition.clone());
                                }
                            }
                        }
                        let _ = candidate.fallback.set((ready, conditions));
                    }
                }
            }
            let config = pointer.deferred().expect("deferred pointer retained");
            if config.fallback.get().is_some() {
                refreshes.push((name.clone(), Arc::clone(config)));
            }
            if let Some(ready) = config.available() {
                verified.insert(name.clone(), Arc::clone(&ready.verified));
            } else if let Some(previous) = current.verified_remote_values.get(name) {
                verified
                    .entry(name.clone())
                    .or_insert_with(|| Arc::clone(previous));
            }
        }
        resolver.refreshes.replace(refreshes);
        resolver.refreshes.start(resolver);
    }

    #[cfg(feature = "testing")]
    pub(crate) fn is_dynamic_config_deferred(&self, name: &str) -> bool {
        self.lazy_config_resolver.is_some()
            && self
                .load_data()
                .snapshot
                .dynamic_configs
                .get(&InternedString::from_str_ref(name))
                .is_some_and(SpecPointer::has_pending_lazy_values)
    }

    pub(crate) fn set_lazy_dynamic_config_wait(&self, wait: BindingWait) {
        if let Some(resolver) = &self.lazy_config_resolver {
            let _ = resolver.wait_with_binding.set(wait);
        }
    }

    pub(crate) fn wait_for_dynamic_config_load_sync(
        self: &Arc<Self>,
        name: &str,
        deadline: Instant,
    ) -> Result<Option<()>, StatsigErr> {
        let mut result = None;
        let mut wait = || {
            result = Some(
                self.start_dynamic_config_load_sync(name, deadline)
                    .and_then(|load| load.wait_until(deadline).transpose()),
            );
        };
        self.with_lazy_dynamic_config_wait(&mut wait);
        result.expect("synchronous wait callback must run the wait")
    }

    pub(crate) fn with_lazy_dynamic_config_wait(&self, wait: &mut (dyn FnMut() + Send)) {
        // Release interpreter locks only for cold I/O waits. Evaluation and
        // conversion of eager/warm results keep their fast path.
        match self
            .lazy_config_resolver
            .as_ref()
            .and_then(|resolver| resolver.wait_with_binding.get())
        {
            Some(with_binding) => with_binding(wait),
            None => wait(),
        }
    }

    /// Start or join one revision's existing job. At the instance-wide job
    /// limit this declines new work immediately; an existing job is still joined.
    pub(crate) fn start_dynamic_config_load_sync(
        self: &Arc<Self>,
        name: &str,
        deadline: Instant,
    ) -> Result<Arc<LazyDynamicConfigLoad>, StatsigErr> {
        match self.try_start_dynamic_config_load_until(name, None, Some(deadline)) {
            Err(StartLoadError::Capacity) => {
                if let Some(resolver) = &self.lazy_config_resolver {
                    resolver.record("capacity", None);
                }
                Err(StartLoadError::Capacity.into_error())
            }
            result => result.map_err(StartLoadError::into_error),
        }
    }

    fn try_start_dynamic_config_load(
        self: &Arc<Self>,
        name: &str,
        reserved: Option<tokio::sync::OwnedSemaphorePermit>,
    ) -> Result<Arc<LazyDynamicConfigLoad>, StartLoadError> {
        self.try_start_dynamic_config_load_until(name, reserved, None)
    }

    fn try_start_dynamic_config_load_until(
        self: &Arc<Self>,
        name: &str,
        reserved: Option<tokio::sync::OwnedSemaphorePermit>,
        deadline: Option<Instant>,
    ) -> Result<Arc<LazyDynamicConfigLoad>, StartLoadError> {
        let resolver = self.lazy_config_resolver.as_ref().ok_or_else(|| {
            StartLoadError::Failed(StatsigErr::InvalidOperation(
                "Lazy dynamic config loading is disabled".into(),
            ))
        })?;
        if resolver.closed.load(Ordering::Acquire) {
            return Err(StartLoadError::Failed(StatsigErr::InvalidOperation(
                "Lazy dynamic config resolver is shut down".into(),
            )));
        }
        let runtime = match deadline {
            Some(deadline) => resolver
                .runtime
                .try_get_or_create_owned_runtime_handle(deadline)
                .ok_or_else(admission_timeout)?,
            None => resolver
                .runtime
                .get_handle()
                .map_err(StartLoadError::Failed)?,
        };
        resolver.refreshes.start_on(
            resolver,
            &runtime,
            deadline.unwrap_or_else(|| Instant::now() + Duration::from_secs(5)),
        );
        let name = InternedString::from_str_ref(name);
        let current = self.load_data();
        let pointer = current.snapshot.dynamic_configs.get(&name).ok_or_else(|| {
            StartLoadError::Failed(StatsigErr::InvalidOperation(
                "Dynamic config was removed during lazy loading".into(),
            ))
        })?;
        let Some(config) = pointer.deferred().cloned() else {
            return Ok(Arc::new(LazyDynamicConfigLoad::new(
                None,
                Some(Ok(())),
                None,
            )));
        };
        // Check and install the shared handle under one lock so simultaneous
        // getters cannot each spawn a job for the same revision.
        let mut state = match deadline {
            Some(deadline) => config
                .load_state
                .try_lock_until(deadline)
                .ok_or_else(admission_timeout)?,
            None => config.load_state.lock(),
        };
        // Keep completed failures through cooldown so a hot failing getter
        // cannot allocate another background task for every caller.
        if let Some(existing) = state.shared_load.as_ref() {
            if let Some(outcome) = existing.reuse_outcome(deadline)? {
                let existing = Arc::clone(existing);
                drop(state);
                // Telemetry can call a user logger which re-enters this getter.
                resolver.record(outcome, None);
                return Ok(existing);
            }
        }
        if config.ready().is_some() {
            drop(state);
            if config.fallback.get().is_some() {
                self.publish_refreshed_dynamic_config(&name, &config)
                    .map_err(StartLoadError::Failed)?;
            }
            return Ok(Arc::new(LazyDynamicConfigLoad::new(
                Some(&config),
                Some(Ok(())),
                None,
            )));
        }
        let permit = match reserved {
            Some(permit) => permit,
            None => {
                Arc::clone(&resolver.jobs)
                    .try_acquire_owned()
                    .map_err(|error| match error {
                        tokio::sync::TryAcquireError::NoPermits => StartLoadError::Capacity,
                        tokio::sync::TryAcquireError::Closed => {
                            StartLoadError::Failed(StatsigErr::InvalidOperation(
                                "Lazy dynamic config resolver is shut down".into(),
                            ))
                        }
                    })?
            }
        };
        let load = Arc::new(LazyDynamicConfigLoad::new(
            Some(&config),
            None,
            Some(runtime.id()),
        ));
        state.shared_load = Some(Arc::clone(&load));
        drop(state);
        resolver.load_started.notify_waiters();
        // Capture outside the async body so aborting an unpolled job also
        // completes its waiters. Cancelling a waiter does not own this guard.
        let completion_guard = LoadCompletionGuard(Arc::clone(&load));
        let store = Arc::clone(self);
        let verified = Arc::clone(&current.verified_remote_values);
        let (registered, registration) = tokio::sync::oneshot::channel();
        let task = async move {
            let _permit = permit;
            let guard = completion_guard;
            // A verified-cache hit can finish immediately. Wait until
            // StatsigRuntime has registered its task before completing.
            if registration.await.is_err() {
                return;
            }
            let (result, retry_at) = store
                .resolve_dynamic_config_version(&name, &config, &verified)
                .await;
            guard.0.complete(result, retry_at);
        };
        // Use the selected executor for both kinds of callers, so runtime_id
        // identifies the actual job even across a concurrent runtime reset.
        // Sync registration shares its caller's original admission deadline.
        if !resolver.runtime.try_spawn_on(
            &runtime,
            deadline.unwrap_or_else(|| Instant::now() + Duration::from_secs(5)),
            "lazy_dynamic_config_load",
            task,
        ) {
            // Dropping the unstarted task completes its shared job through the
            // guard and wakes joiners for immediate admission retry.
            return Err(admission_timeout());
        }
        load.admitted.store(true, Ordering::Release);
        resolver.record("job_started", None);
        let _ = registered.send(());
        Ok(load)
    }

    async fn start_dynamic_config_load(
        self: &Arc<Self>,
        name: &str,
        expected: Option<&Arc<DeferredConfig>>,
    ) -> Result<Option<Arc<LazyDynamicConfigLoad>>, StatsigErr> {
        let resolver = self.lazy_config_resolver.as_ref().ok_or_else(|| {
            StatsigErr::InvalidOperation("Lazy dynamic config loading is disabled".into())
        })?;
        // Keep this future across notifications so unrelated loads cannot move
        // this caller to the back of the FIFO queue or reset its timeout.
        let permit = resolver.acquire_job_permit();
        tokio::pin!(permit);
        loop {
            let changed = resolver.load_started.notified();
            tokio::pin!(changed);
            changed.as_mut().enable();
            if !self.lazy_revision_matches(name, expected) {
                return Ok(None);
            }
            match self.try_start_dynamic_config_load(name, None) {
                Ok(load) => return Ok(Some(load)),
                Err(StartLoadError::Failed(error)) => return Err(error),
                Err(StartLoadError::Capacity) => {}
            }
            tokio::select! {
                // Join a newly shared job without waiting for an unrelated
                // caller ahead of us to surrender its reserved permit.
                _ = changed => continue,
                permit = &mut permit => {
                    let permit = permit?;
                    if !self.lazy_revision_matches(name, expected) {
                        return Ok(None);
                    }
                    return self.try_start_dynamic_config_load(name, Some(permit))
                        .map(Some).map_err(StartLoadError::into_error);
                }
            }
        }
    }

    fn lazy_revision_matches(&self, name: &str, expected: Option<&Arc<DeferredConfig>>) -> bool {
        expected.is_none_or(|expected| {
            self.load_data()
                .snapshot
                .dynamic_configs
                .get(&InternedString::from_str_ref(name))
                .and_then(SpecPointer::deferred)
                .is_some_and(|current| Arc::ptr_eq(current, expected))
        })
    }

    pub(crate) async fn resolve_dynamic_config(
        self: &Arc<Self>,
        name: &str,
    ) -> Result<(), StatsigErr> {
        let Some(resolver) = &self.lazy_config_resolver else {
            return Ok(());
        };
        let interned_name = InternedString::from_str_ref(name);
        for _ in 0..3 {
            let current = self.load_data();
            let pointer = current
                .snapshot
                .dynamic_configs
                .get(&interned_name)
                .ok_or_else(|| {
                    StatsigErr::InvalidOperation(
                        "Dynamic config was removed during lazy loading".into(),
                    )
                })?;
            if !pointer.has_pending_lazy_values() {
                resolver.record("ready", None);
                return Ok(());
            }
            drop(current);
            let load = self
                .start_dynamic_config_load(name, None)
                .await?
                .expect("unrestricted loads do not reject a revision");
            let result = load.wait().await;
            if result.is_err() && !load.admitted.load(Ordering::Acquire) {
                // This waiter may have joined a sync caller's provisional job.
                // Its admission deadline is not this async caller's deadline.
                continue;
            }
            // A refresh may have replaced the requested revision during the wait.
            // Accept this result only for the same slot; otherwise use the latest
            // ready value or retry its pending revision within this bounded loop.
            let latest = self.load_data();
            let pointer = latest
                .snapshot
                .dynamic_configs
                .get(&interned_name)
                .ok_or_else(|| {
                    StatsigErr::InvalidOperation(
                        "Dynamic config was removed during lazy loading".into(),
                    )
                })?;
            if load.slot.as_ref().is_none_or(|slot| {
                pointer
                    .deferred()
                    .is_some_and(|current| std::ptr::eq(slot.as_ptr(), Arc::as_ptr(current)))
            }) {
                return result;
            }
            if !pointer.has_pending_lazy_values() {
                return Ok(());
            }
        }
        Err(StatsigErr::InvalidOperation(
            "Dynamic config changed during lazy loading".into(),
        ))
    }

    async fn resolve_dynamic_config_version(
        self: &Arc<Self>,
        name: &InternedString,
        config: &Arc<DeferredConfig>,
        verified: &VerifiedRemoteConfigValues,
    ) -> (Result<(), StatsigErr>, Option<Instant>) {
        let Some(resolver) = &self.lazy_config_resolver else {
            return (
                Err(StatsigErr::InvalidOperation(
                    "Lazy loading is disabled".into(),
                )),
                None,
            );
        };
        let (result, retry_at) = resolver
            .resolve(name, config, self.mmap_project_id, verified)
            .await;
        let result = self.publish_dynamic_config_version(name, config, result);
        // Preserve a download's shared deadline; also retry publication failures
        // so a verified replacement cannot get stuck behind a transient update lock.
        let retry_at = if result.is_err() {
            Some(retry_at.unwrap_or_else(|| Instant::now() + retry_delay(1)))
        } else {
            retry_at
        };
        (result, retry_at)
    }

    fn publish_dynamic_config_version(
        &self,
        name: &InternedString,
        config: &Arc<DeferredConfig>,
        result: Result<(), StatsigErr>,
    ) -> Result<(), StatsigErr> {
        if config.fallback.get().is_some() && result.is_ok() {
            self.publish_refreshed_dynamic_config(name, config)?;
            return result;
        }
        let _guard = self
            .try_lock_for_update("resolve_dynamic_config")
            .ok_or_else(|| {
                StatsigErr::LockFailure("Cannot publish lazy dynamic config values".into())
            })?;
        let latest = self.load_data();
        // resolve() can finish an older detached slot while a refresh runs.
        // Publish its verification metadata only if the store still uses that slot.
        if latest
            .snapshot
            .dynamic_configs
            .get(name)
            .and_then(SpecPointer::deferred)
            .is_some_and(|current| Arc::ptr_eq(current, config))
        {
            if let Some(ready) = config.ready() {
                if !latest
                    .verified_remote_values
                    .get(name)
                    .is_some_and(|values| Arc::ptr_eq(values, &ready.verified))
                {
                    // Ready values are already visible through the shared slot;
                    // this snapshot update carries their verification proofs.
                    let mut updated = latest.as_ref().clone();
                    let mut values = latest.verified_remote_values.as_ref().clone();
                    values.insert(name.clone(), Arc::clone(&ready.verified));
                    updated.verified_remote_values = Arc::new(values);
                    self.publish_data(updated);
                }
            }
            return result;
        }
        if let Some(resolver) = &self.lazy_config_resolver {
            resolver.record("stale_completion", None);
        }
        if latest.snapshot.dynamic_configs.get(name).is_none() {
            return Err(StatsigErr::InvalidOperation(
                "Dynamic config was removed during lazy loading".into(),
            ));
        }
        Ok(())
    }
}
