//! Publish the evaluator snapshot and refresh state together for one SDK.
//! Readers can finish using a previous snapshot while an update replaces it.
//! Unchanged specs can still point into the original mmap. Refreshing one
//! worker leaves the parent's snapshot and other workers' stores untouched.

mod events;
mod mmap_bootstrap;
#[cfg(test)]
#[path = "spec_store/tests.rs"]
mod sdk_config_event_tests;
use events::{PendingSpecEvents, SpecUpdateOrigin};
pub use mmap_bootstrap::MmapSpecs;

mod blob_repair;
pub(crate) mod lazy_dynamic_configs;
pub(crate) use blob_repair::FullBlobOverlay;
use blob_repair::effective_conditions;
use blob_repair::{BlobRepair, restore_full_configs, restore_pending_configs};
pub(crate) use blob_repair::{ConditionMap, RetainedConditions, resolve_condition};
use lazy_dynamic_configs::LazyConfigResolver;

use crate::id_lists_adapter::id_list_load_timing::{self, Phase};
use crate::id_lists_adapter::{IdListUpdateBase, IdListUpdateBatch, PreparedIdListUpdate};
use arc_swap::ArcSwap;
use async_trait::async_trait;
use chrono::Utc;
use dashmap::DashMap;
use parking_lot::{Mutex, MutexGuard};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, OnceLock, Weak};
use std::time::{Duration, Instant};

use serde_json::Value;

use crate::data_store_interface::{DataStoreCacheKeys, DataStoreTrait, RequestPath};
use crate::evaluation::dynamic_string::DynamicString;
use crate::evaluation::evaluation_data::{RuleRef, SpecView};
use crate::evaluation::evaluation_details::EvaluationDetails;
use crate::evaluation::evaluator::SpecType;
use crate::gcir::evaluation_plan::GcirEvaluationPlan;
use crate::global_configs::{GlobalConfigs, SharedConfigUpdate};
use crate::hashing::{self, HashUtil};
use crate::id_lists_adapter::{
    IdList, IdListEncoding, IdListPropagationState, IdListPropagationUpdate, IdListPublicationMode,
    IdListUpdate, IdListsUpdateListener,
};
use crate::interned_string::InternedString;
use crate::interned_values::interned_store::{InternedStore, MmapProjectId};
use crate::macros::LOCK_TIMEOUT;
use crate::networking::ResponseData;
use crate::observability::observability_client_adapter::{
    MetricType, ObservabilityClient, ObservabilityEvent,
};
use crate::observability::ops_stats::{OPS_STATS, OpsStatsForInstance};
use crate::observability::sdk_errors_observer::ErrorBoundaryEvent;
use crate::sdk_event_emitter::{SdkEvent, SdkEventEmitter};
use crate::specs_adapter::SpecsSyncTrigger;
use crate::specs_adapter::remote_config_value_hydrator::{
    HydrationFailureReason, IncompleteBlobConfigs, PartialBlobRefresh, PartialHydration,
    RemoteConfigValueHydrator, StoreHydrationOptions,
};
use crate::specs_response::parse_options::{SpecsResponseParseOptions, with_parse_options};
use crate::specs_response::proto_compression::{
    ProtoCompression, ProtobufBody, is_protobuf_response, prepare_data_store_bytes,
};
use crate::specs_response::proto_specs::{
    ProtobufMapChanges, ProtobufMapReuse, ProtobufStoreParseBase, ProtobufUpdate,
    SpecsFieldChecksums, VerifiedRemoteConfigValues, deserialize_protobuf_for_store_with_options,
    prepare_protobuf_store_update, repair_pending_blob_configs,
};
use crate::specs_response::spec_types::UnavailableValues;
use crate::specs_response::spec_types::{
    ConditionOperator, ConditionType, SpecsResponseFull, SpecsResponseNoUpdates,
};
use crate::specs_response::specs_hash_map::{SpecDecodeStats, SpecPointer, track_spec_decodes};
use crate::statsig_options::SnapshotEvaluationSessionInitOptions;
use crate::utils::{get_loggable_sdk_key, try_release_unused_heap_memory};
use crate::{
    DynamicValue, SpecsCursorUpdate, SpecsFormat, SpecsInfo, SpecsSource, SpecsUpdate,
    SpecsUpdateHydration, SpecsUpdateListener, StatsigErr, StatsigOptions, StatsigRuntime, log_d,
    log_e, log_error_to_statsig_and_console, log_w,
};

#[derive(Default)]
pub(crate) struct LiveOverlayTargetAppIndex {
    pub(crate) has_live_entities: bool,
    pub(crate) target_app_ids: HashSet<String>,
}

pub(crate) struct IdListLookupCondition {
    pub(crate) name: String,
    pub(crate) id_type: DynamicString,
}

type IdListDependencyCache = DashMap<(IdListDependencySpecKind, String), Arc<HashSet<String>>>;

#[derive(Clone)]
pub struct SpecStoreData {
    pub(crate) compiled: Option<Arc<crate::evaluation::compiled::ResolvedSpecCache>>,
    pub source: SpecsSource,
    pub source_api: Option<String>,
    pub time_received_at: Option<u64>,
    pub snapshot: Arc<SpecsResponseFull>,
    default_environment: OnceLock<Arc<HashMap<String, DynamicValue>>>,
    stop_after_rule_failure: OnceLock<bool>,
    pub id_lists: Arc<HashMap<String, IdList>>,
    pub(crate) has_id_list_conditions: bool,
    pub(crate) may_have_time_dependent_evaluations: bool,
    pub(crate) id_list_lookup_conditions: Arc<OnceLock<Vec<IdListLookupCondition>>>,
    id_list_dependencies: Arc<IdListDependencyCache>,
    pub(crate) auto_capture_settings_value: Option<Arc<Value>>,
    pub(crate) auto_capture_settings_hash: u64,
    pub(crate) live_overlay_target_app_index: Arc<OnceLock<LiveOverlayTargetAppIndex>>,
    pub gcir_evaluation_plan: Arc<OnceLock<GcirEvaluationPlan>>,
    sync_cursor: ConfigSyncCursor,
    // Reused as the starting point for delta telemetry so unchanged maps can use native cloning.
    spec_decode_stats: SpecDecodeStats,
    field_checksums: SpecsFieldChecksums,
    // Verification provenance follows the snapshot's publication and lifetime.
    // Values share their parsed representation; no resident raw blob cache.
    verified_remote_values: Arc<VerifiedRemoteConfigValues>,
    blob_repair: Option<BlobRepair>,
    lazy_dynamic_configs_enabled: bool,
}

/// Last accepted update time and optional server checksum for specs refreshes.
/// The cursor can advance while the evaluator keeps the same mapped values.
/// A file digest checks archive bytes and cannot serve as this checksum.
#[derive(Clone, Default)]
struct ConfigSyncCursor {
    lcut: u64,
    checksum: Option<String>,
}

impl Default for SpecStoreData {
    fn default() -> Self {
        Self {
            compiled: None,
            snapshot: Arc::new(SpecsResponseFull::default()),
            default_environment: OnceLock::new(),
            stop_after_rule_failure: OnceLock::new(),
            time_received_at: None,
            source: SpecsSource::Uninitialized,
            source_api: None,
            id_lists: Arc::new(HashMap::new()),
            has_id_list_conditions: false,
            may_have_time_dependent_evaluations: true,
            id_list_lookup_conditions: Arc::new(OnceLock::new()),
            id_list_dependencies: Arc::new(Default::default()),
            auto_capture_settings_value: None,
            auto_capture_settings_hash: 0,
            live_overlay_target_app_index: Arc::new(OnceLock::new()),
            gcir_evaluation_plan: Arc::new(OnceLock::new()),
            sync_cursor: ConfigSyncCursor::default(),
            spec_decode_stats: SpecDecodeStats::default(),
            field_checksums: SpecsFieldChecksums::default(),
            verified_remote_values: Arc::new(VerifiedRemoteConfigValues::new()),
            blob_repair: None,
            lazy_dynamic_configs_enabled: false,
        }
    }
}

impl SpecStoreData {
    // Resolve the control only for opted-in clients and keep it pinned to the
    // same specs as the rules, including across concurrent refreshes.
    pub(crate) fn stop_after_rule_failure_enabled(&self) -> bool {
        *self.stop_after_rule_failure.get_or_init(|| {
            self.snapshot
                .sdk_configs
                .as_ref()
                .and_then(|configs| configs.get("stop_after_rule_failure"))
                .and_then(|value| value.json_value.as_f64())
                == Some(1.0)
        })
    }

    pub(crate) fn default_environment(&self) -> Option<&HashMap<String, DynamicValue>> {
        self.snapshot.default_environment.as_deref().map(|tier| {
            self.default_environment
                .get_or_init(|| Arc::new(HashMap::from([("tier".into(), crate::dyn_value!(tier))])))
                .as_ref()
        })
    }

    fn protobuf_parse_base(&self, reuse_layer_map: bool) -> ProtobufStoreParseBase<'_> {
        let mut base = ProtobufStoreParseBase::new(
            &self.snapshot,
            self.spec_decode_stats,
            &self.field_checksums,
            &self.verified_remote_values,
        );
        base.unavailable = self.partial_hydration().map(|repair| &repair.unavailable);
        base.reuse_layer_map = reuse_layer_map;
        base.pending_producer_configs = self.partial_blobs().map(|p| p.producer_configs());
        base
    }

    fn specs_info(&self, lcut: u64, checksum: Option<&str>) -> SpecsInfo {
        SpecsInfo {
            lcut: Some(lcut),
            checksum: checksum.map(str::to_owned),
            source: self.source.clone(),
            source_api: self.source_api.clone(),
        }
    }

    pub(crate) fn id_list_lookup_conditions(&self) -> &[IdListLookupCondition] {
        self.id_list_lookup_conditions
            .get_or_init(|| {
                effective_conditions(&self.snapshot, self.retained_conditions())
                    .filter_map(|condition| {
                        if !matches!(
                            condition.compiled_operator,
                            ConditionOperator::InSegmentList | ConditionOperator::NotInSegmentList
                        ) {
                            return None;
                        }

                        let name = condition
                            .target_value
                            .as_ref()?
                            .as_value_ref()
                            .string_value()?;
                        Some(IdListLookupCondition {
                            name: name.to_string(),
                            id_type: condition.id_type.clone(),
                        })
                    })
                    .collect()
            })
            .as_slice()
    }

    /// Returns every ID-list name reachable from a public evaluation through
    /// nested gates, experiment-group checks, shared controls, delegates,
    /// CMAB targeting, and override mappings.
    pub(crate) fn id_list_dependencies(
        &self,
        name: &str,
        spec_type: &SpecType,
    ) -> Arc<HashSet<String>> {
        let kind = match spec_type {
            SpecType::Gate => IdListDependencySpecKind::Gate,
            SpecType::DynamicConfig | SpecType::Experiment => {
                IdListDependencySpecKind::DynamicConfig
            }
            SpecType::Layer => IdListDependencySpecKind::Layer,
            SpecType::ParameterStore => return Arc::new(HashSet::new()),
        };
        let key = (kind, name.to_string());
        if let Some(cached) = self.id_list_dependencies.get(&key) {
            return Arc::clone(cached.value());
        }

        let mut walker = IdListDependencyWalker::new(self);
        walker.collect_spec(kind, name);
        let dependencies = Arc::new(walker.names);
        let cached = self.id_list_dependencies.entry(key).or_insert(dependencies);
        Arc::clone(cached.value())
    }

    pub(crate) fn gcir_evaluation_plan(&self, hashing: &HashUtil) -> &GcirEvaluationPlan {
        self.gcir_evaluation_plan
            .get_or_init(|| GcirEvaluationPlan::new(self.snapshot.as_ref(), hashing))
    }

    pub(crate) fn unavailable_details(&self) -> EvaluationDetails {
        EvaluationDetails::unavailable(&self.source, self.published_lcut(), self.time_received_at)
    }

    pub(crate) fn unrecognized_details(&self) -> EvaluationDetails {
        EvaluationDetails::unrecognized(&self.source, self.published_lcut(), self.time_received_at)
    }

    // Evaluations use the producer revision even when repair requests send a zero cursor.
    pub(crate) fn published_lcut(&self) -> u64 {
        self.sync_cursor.lcut
    }

    pub(crate) fn readiness_specs_info(&self) -> SpecsInfo {
        let lcut = self.evaluation_lcut();
        self.specs_info(
            lcut,
            self.sync_cursor.checksum.as_deref().filter(|_| lcut != 0),
        )
    }

    pub(crate) fn has_unavailable_blob_values(&self) -> bool {
        self.partial_blobs().is_some()
            || self
                .partial_hydration()
                .is_some_and(|repair| !repair.unavailable.is_empty())
    }

    pub(crate) fn snapshot_json(&self) -> Option<String> {
        // A mixed snapshot cannot be exported as an offline base for the advanced cursor.
        if self.blob_repair.is_some() {
            return None;
        }
        serde_json::to_string(self.snapshot.as_ref()).ok()
    }

    // Readiness describes accepted evaluations, independently of HTTP repair.
    // Intentionally deferred lazy values do not block SDK initialization.
    pub(crate) fn evaluation_lcut(&self) -> u64 {
        if self.has_unavailable_blob_values() {
            0
        } else {
            self.published_lcut()
        }
    }

    pub(crate) fn bootstrap_lcut(&self) -> u64 {
        let lcut = self.evaluation_lcut();
        if lcut == 0 || !self.lazy_dynamic_configs_enabled {
            return lcut;
        }
        // Like partial hydration, freshness is conservative for the whole snapshot,
        // even when response filters exclude a pending config. Retained fallback
        // values are usable but must not advertise the replacement's LCUT before
        // that revision loads, or clients can miss its same-LCUT repair.
        if self
            .snapshot
            .dynamic_configs
            .iter()
            .any(|(_, pointer)| pointer.has_pending_lazy_values())
        {
            0
        } else {
            lcut
        }
    }

    pub(crate) fn lcut(&self) -> u64 {
        if self.partial_hydration().is_some() {
            0
        } else {
            self.sync_cursor.lcut
        }
    }

    fn checksum(&self) -> Option<&str> {
        if self.partial_hydration().is_some() {
            None
        } else {
            self.sync_cursor.checksum.as_deref()
        }
    }
}

#[derive(Clone, Copy, Eq, Hash, PartialEq)]
enum IdListDependencySpecKind {
    Gate,
    DynamicConfig,
    Layer,
}

struct IdListDependencyWalker<'a> {
    data: &'a SpecStoreData,
    visited: HashSet<(IdListDependencySpecKind, String)>,
    names: HashSet<String>,
}

impl<'a> IdListDependencyWalker<'a> {
    fn new(data: &'a SpecStoreData) -> Self {
        Self {
            data,
            visited: HashSet::new(),
            names: HashSet::new(),
        }
    }

    fn collect_spec(&mut self, kind: IdListDependencySpecKind, name: &str) {
        if !self.visited.insert((kind, name.to_string())) {
            return;
        }

        let snapshot = self.data.snapshot.as_ref();
        let interned_name = InternedString::from_str_ref(name);
        let spec = match kind {
            IdListDependencySpecKind::Gate => snapshot.feature_gates.get(&interned_name),
            IdListDependencySpecKind::DynamicConfig => snapshot.dynamic_configs.get(&interned_name),
            IdListDependencySpecKind::Layer => snapshot.layer_configs.get(&interned_name),
        };

        if spec.is_none()
            && kind == IdListDependencySpecKind::DynamicConfig
            && self
                .data
                .unavailable_values()
                .is_some_and(|values| values.contains_key(&interned_name))
        {
            return;
        }

        if let Some((spec, _, lazy_conditions)) = spec.map(|pointer| pointer.evaluation_view()) {
            let retained = if kind == IdListDependencySpecKind::DynamicConfig {
                self.data
                    .retained_conditions()
                    .and_then(|by_config| by_config.get(&interned_name))
            } else {
                None
            };
            self.collect_spec_rules(spec, kind, retained, lazy_conditions);
        }

        if matches!(
            kind,
            IdListDependencySpecKind::DynamicConfig | IdListDependencySpecKind::Layer
        ) {
            if let Some(target) = snapshot
                .cmab_configs
                .as_ref()
                .and_then(|configs| configs.get(name))
                .and_then(|cmab| cmab.targeting_gate_name.as_ref())
            {
                self.collect_spec(IdListDependencySpecKind::Gate, target.as_str());
            }
        }

        self.collect_override_mappings(kind, name);
    }

    fn collect_spec_rules(
        &mut self,
        spec: SpecView<'_>,
        kind: IdListDependencySpecKind,
        retained: Option<&ConditionMap>,
        lazy_conditions: Option<&ConditionMap>,
    ) {
        for index in 0..spec.rules_len() {
            let rule = spec.rule(index);
            self.collect_rule(rule, retained, lazy_conditions);
            if kind != IdListDependencySpecKind::Layer {
                continue;
            }
            if let Some(experiments) = rule.shared_control_experiments() {
                for experiment in experiments.iter() {
                    self.collect_spec(
                        IdListDependencySpecKind::DynamicConfig,
                        experiment.name.as_str(),
                    );
                }
            }
        }
    }

    fn collect_rule(
        &mut self,
        rule: RuleRef<'_>,
        retained: Option<&ConditionMap>,
        lazy_conditions: Option<&ConditionMap>,
    ) {
        let snapshot = self.data.snapshot.as_ref();
        for index in 0..rule.conditions_len() {
            let Some(condition) = resolve_condition(
                rule.condition_id(index),
                lazy_conditions.unwrap_or(&snapshot.condition_map),
                retained,
            ) else {
                continue;
            };

            if matches!(
                condition.compiled_operator,
                ConditionOperator::InSegmentList | ConditionOperator::NotInSegmentList
            ) {
                if let Some(name) = condition
                    .target_value
                    .as_ref()
                    .and_then(|value| value.as_value_ref().string_value())
                {
                    self.names.insert(name.to_string());
                }
                continue;
            }

            match condition.compiled_condition_type {
                ConditionType::PassGate | ConditionType::FailGate => {
                    if let Some(name) = condition
                        .target_value
                        .as_ref()
                        .and_then(|value| value.as_value_ref().string_value())
                    {
                        self.collect_spec(IdListDependencySpecKind::Gate, name);
                    }
                }
                ConditionType::ExperimentGroup => {
                    if let Some(name) = condition.field.as_ref() {
                        self.collect_spec(
                            IdListDependencySpecKind::DynamicConfig,
                            name.value.as_str(),
                        );
                    }
                }
                _ => {}
            }
        }

        if let Some(delegate) = rule.config_delegate() {
            self.collect_spec(IdListDependencySpecKind::DynamicConfig, delegate.as_str());
        }
    }

    fn collect_override_mappings(&mut self, kind: IdListDependencySpecKind, name: &str) {
        let snapshot = self.data.snapshot.as_ref();
        let Some(mappings) = snapshot
            .overrides
            .as_ref()
            .and_then(|overrides| overrides.get(name))
        else {
            return;
        };

        for mapping in mappings {
            if let Some(override_rules) = snapshot.override_rules.as_ref() {
                for override_rule in &mapping.rules {
                    if let Some(rule) = override_rules.get(&override_rule.rule_name) {
                        self.collect_rule(RuleRef::from(rule), None, None);
                    }
                }
            }
            self.collect_spec(kind, mapping.new_config_name.as_str());
        }
    }
}

fn cursor_is_stale_or_duplicate(data: &SpecStoreData, lcut: u64, checksum: &str) -> bool {
    lcut < data.lcut() || (lcut == data.lcut() && data.checksum() == Some(checksum))
}

fn proto_response_lcut(data: &ResponseData) -> Option<u64> {
    data.get_header_ref("x-since-time")?.parse().ok()
}

fn proto_response_matches_cursor(data: &ResponseData, current: &SpecStoreData) -> bool {
    let Some(lcut) = proto_response_lcut(data) else {
        return false;
    };
    let Some(checksum) = data.get_header_ref("x-checksum") else {
        return false;
    };

    lcut == current.lcut() && current.checksum() == Some(checksum)
}

fn same_parse_base(expected: &SpecStoreData, current: &SpecStoreData) -> bool {
    Arc::ptr_eq(&expected.snapshot, &current.snapshot)
        && expected.sync_cursor.lcut == current.sync_cursor.lcut
        && expected.sync_cursor.checksum == current.sync_cursor.checksum
        // A retry can repair individual blobs without replacing the serving snapshot.
        && expected.partial_blobs().map(Arc::as_ptr) == current.partial_blobs().map(Arc::as_ptr)
}

const TAG: &str = stringify!(SpecStore);
const RESPONSE_TYPE_TAG: &str = "response_type";
const DELTAS_USED_HEADER: &str = "x-deltas-used";

#[derive(Clone, Copy)]
enum ConfigResponseType {
    Delta,
    Full,
    NoUpdate,
}

impl ConfigResponseType {
    fn from_applied_response_data(data: &ResponseData) -> Self {
        if data.get_header_ref(DELTAS_USED_HEADER).is_some() {
            Self::Delta
        } else {
            Self::Full
        }
    }

    fn as_str(self) -> &'static str {
        match self {
            Self::Delta => "delta",
            Self::Full => "full",
            Self::NoUpdate => "no_update",
        }
    }
}

const CONFIG_PROTO_UPDATE_COUNT_METRIC: &str = "config_proto_update.count";
const CONFIG_PROTO_UPDATE_LATENCY_METRIC: &str = "config_proto_update.latency";
const CONFIG_PROTO_MAP_SEED_COUNT_METRIC: &str = "config_proto_map_seed.count";
const CONFIG_PROTO_UPDATE_OUTCOME_TAG: &str = "outcome";
const CONFIG_PROTO_UPDATE_CURSOR_ONLY: &str = "cursor_only";
const CONFIG_PROTO_UPDATE_DUPLICATE: &str = "duplicate";
const CONFIG_PROTO_UPDATE_MATERIALIZED: &str = "materialized";
const INTERNED_MMAP_SPEC_DECODE_COUNT_METRIC: &str = "interned_mmap.spec_decode.count";
const REMOTE_CONFIG_SNAPSHOT_VERIFIED_VALUES_METRIC: &str =
    "remote_config_snapshot.verified_values";

pub struct SpecStore {
    // Read once at construction. Absent env uses the client opt-in (default off).
    // Exact "1" enables process-wide, "0" or any invalid value disables it.
    // Recreate clients to change the setting. Config-only sessions never compile.
    compile_evaluation: bool,
    output_policy: crate::output_policy::OutputPolicy,
    data: ArcSwap<SpecStoreData>,
    update_lock: Mutex<()>,
    protobuf_map_reuse: Option<ProtobufMapReuse>,
    id_list_propagation: Mutex<HashMap<String, IdListPropagationState>>,
    id_list_mutation: Mutex<()>,
    #[cfg(test)]
    pub(crate) before_id_list_build: Option<Arc<dyn Fn() + Send + Sync>>,
    id_list_encoding: IdListEncoding,
    id_list_init_build_concurrency: u64,
    config_updates: Arc<crate::ConfigUpdates>,

    data_store_keys: DataStoreCacheKeys,
    data_store: Option<Arc<dyn DataStoreTrait>>,
    data_store_write_claimed: Arc<AtomicBool>,
    statsig_runtime: Arc<StatsigRuntime>,
    ops_stats: Arc<OpsStatsForInstance>,
    observability_client: Option<Weak<dyn ObservabilityClient>>,
    global_configs: Option<Arc<GlobalConfigs>>,
    event_emitter: Arc<SdkEventEmitter>,
    mmap_attached: AtomicBool,
    pending_events: Mutex<PendingSpecEvents>,
    loggable_sdk_key: String,
    mmap_project_id: MmapProjectId,
    pub(crate) enable_partial_blob_publication: bool,
    preserve_session_update_mode: bool,
    lazy_config_resolver: Option<Arc<LazyConfigResolver>>,
    enable_dcs_deltas: bool,
    precompute_gcir_evaluation_plan: bool,
    prepare_snapshot_evaluation_data: bool,
    prepare_time_dependence_metadata: bool,
    internal_observability_enabled: bool,
    release_unused_heap_memory_after_update: bool,
}

impl SpecStore {
    #[must_use]
    pub fn new(
        sdk_key: &str,
        data_store_key: String,
        statsig_runtime: Arc<StatsigRuntime>,
        event_emitter: Arc<SdkEventEmitter>,
        options: Option<&StatsigOptions>,
    ) -> SpecStore {
        Self::new_with_snapshot_evaluation_session_options(
            sdk_key,
            data_store_key,
            statsig_runtime,
            event_emitter,
            options,
            &SnapshotEvaluationSessionInitOptions::default(),
        )
    }

    pub(crate) fn new_with_snapshot_evaluation_session_options(
        sdk_key: &str,
        data_store_key: String,
        statsig_runtime: Arc<StatsigRuntime>,
        event_emitter: Arc<SdkEventEmitter>,
        options: Option<&StatsigOptions>,
        session_options: &SnapshotEvaluationSessionInitOptions,
    ) -> SpecStore {
        let output_policy = crate::output_policy::OutputPolicy::from_options(options);
        let _output_scope = output_policy.enter();
        let enable_dcs_deltas = options.and_then(|options| options.enable_dcs_deltas) == Some(true);
        let mut data_store = None;
        if let Some(options) = options {
            data_store = options.data_store.clone();
        }

        let sdk_instance_id = options
            .map(|opts| opts.get_sdk_instance_id(sdk_key))
            .unwrap_or(sdk_key);
        SpecStore {
            compile_evaluation: !session_options.config_only_mode
                && match std::env::var_os("STATSIG_COMPILED_EVALUATION") {
                    Some(value) => value == "1",
                    None => options
                        .and_then(|o| o.experimental_flags.as_ref())
                        .is_some_and(|flags| flags.contains("compiled_evaluation")),
                },
            output_policy,
            data_store_keys: DataStoreCacheKeys::from_selected_key(&data_store_key),
            data: ArcSwap::from_pointee(SpecStoreData {
                lazy_dynamic_configs_enabled: options
                    .is_some_and(StatsigOptions::lazy_dynamic_configs_enabled),
                ..SpecStoreData::default()
            }),
            update_lock: Mutex::new(()),
            protobuf_map_reuse: (cfg!(feature = "experimental_compact_conditions")
                && matches!(
                    std::env::var("STATSIG_ENABLE_PROTOBUF_MAP_REUSE").as_deref(),
                    Ok("true" | "1")
                ))
            .then(ProtobufMapReuse::default),
            id_list_propagation: Mutex::new(HashMap::new()),
            id_list_mutation: Mutex::new(()),
            #[cfg(test)]
            before_id_list_build: None,
            id_list_init_build_concurrency: match options
                .and_then(|o| o.id_list_init_build_concurrency)
            {
                Some(limit @ 1..=32) => limit as u64,
                None => 1,
                Some(value) => {
                    log_w!(
                        TAG,
                        "Invalid id_list_init_build_concurrency {value}; using 1 (expected 1 through 32)"
                    );
                    1
                }
            },
            id_list_encoding: IdListEncoding::from_options(options),
            config_updates: Arc::new(crate::ConfigUpdates::default()),
            event_emitter,
            mmap_attached: AtomicBool::new(false),
            pending_events: Mutex::default(),
            data_store,
            data_store_write_claimed: Arc::new(AtomicBool::new(false)),
            statsig_runtime,
            ops_stats: OPS_STATS.get_for_instance_with_options(sdk_instance_id, options),
            observability_client: options
                .filter(|opts| opts.enable_id_list_access_metrics == Some(true))
                .and_then(|opts| opts.observability_client.clone()),
            global_configs: (!session_options.config_only_mode)
                .then(|| GlobalConfigs::get_instance(sdk_instance_id)),
            loggable_sdk_key: get_loggable_sdk_key(sdk_key),
            mmap_project_id: MmapProjectId::for_sdk_key(
                session_options
                    .interned_mmap_sdk_key
                    .as_deref()
                    .unwrap_or(sdk_key),
            ),
            lazy_config_resolver: options
                .filter(|options| options.lazy_dynamic_configs_enabled())
                .map(|options| {
                    LazyConfigResolver::new(
                        sdk_key,
                        options,
                        OPS_STATS.get_for_instance_with_options(sdk_instance_id, Some(options)),
                    )
                }),
            enable_dcs_deltas,
            enable_partial_blob_publication: matches!(
                std::env::var("STATSIG_ENABLE_PARTIAL_BLOB_PUBLICATION").as_deref(),
                Ok("true" | "1")
            ),
            preserve_session_update_mode: session_options.preserve_dcs_session_update_mode
                || options
                    .and_then(|options| options.preserve_dcs_session_update_mode)
                    .unwrap_or(false),
            precompute_gcir_evaluation_plan: session_options.precompute_gcir_evaluation_plan,
            prepare_snapshot_evaluation_data: session_options.config_only_mode,
            // Config-only mode alone is not feature opt-in. Capture the local control once,
            // before either scan; missing/invalid values leave preparation disabled.
            prepare_time_dependence_metadata: session_options.config_only_mode
                && matches!(
                    std::env::var("STATSIG_ENABLE_TIME_DEPENDENCE_METADATA").as_deref(),
                    Ok("true") | Ok("1")
                ),
            internal_observability_enabled: !session_options.config_only_mode,
            release_unused_heap_memory_after_update: !session_options.config_only_mode,
        }
    }

    pub fn set_source(&self, source: SpecsSource) {
        let _output_scope = self.output_policy.enter();
        {
            let Some(_update_guard) = self.try_lock_for_update("set_source") else {
                return;
            };

            let mut next_data = self.load_data().as_ref().clone();
            next_data.source = source.clone();
            self.publish_data(next_data);
        }

        log_d!(TAG, "Source Changed ({:?})", source);
    }

    pub(crate) fn readiness_specs_info(&self) -> SpecsInfo {
        self.load_data().readiness_specs_info()
    }

    pub(crate) fn experiment_to_layer_sha256(&self, cursor: &SpecsInfo) -> Option<[u8; 32]> {
        if !self.enable_dcs_deltas {
            return None;
        }
        let data = self.load_data();
        if data.lcut() == 0
            || Some(data.lcut()) != cursor.lcut
            || data.checksum() != cursor.checksum.as_deref()
        {
            return None;
        }
        data.field_checksums.experiment_to_layer_sha256
    }

    pub fn get_current_values(&self) -> Option<SpecsResponseFull> {
        let _output_scope = self.output_policy.enter();
        let data = self.load_data();
        let json = data.snapshot_json()?;
        let mut values = serde_json::from_str::<SpecsResponseFull>(&json).ok()?;
        values.time = data.lcut();
        values.checksum = data.sync_cursor.checksum.clone();
        Some(values)
    }

    #[cfg(feature = "testing")]
    pub fn get_spec_storage_counts_for_testing(&self) -> (usize, usize) {
        let data = self.load_data();
        (data.spec_decode_stats.total, data.spec_decode_stats.mmap)
    }

    pub fn get_fields_used_for_entity(
        &self,
        entity_name: &str,
        entity_type: SpecType,
    ) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        let data = self.load_data();
        let entities = match entity_type {
            SpecType::Gate => &data.snapshot.feature_gates,
            SpecType::DynamicConfig | SpecType::Experiment => &data.snapshot.dynamic_configs,
            SpecType::Layer => &data.snapshot.layer_configs,
            SpecType::ParameterStore => return vec![],
        };

        let entity_name = InternedString::from_str_ref(entity_name);
        let entity = entities.get(&entity_name);

        entity
            .map(|entity| entity.view().fields_used())
            .unwrap_or_default()
    }

    pub fn unperformant_keys_entity_filter(
        &self,
        top_level_key: &str,
        entity_type: &str,
    ) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        let data = self.load_data();
        if top_level_key == "param_stores" {
            match &data.snapshot.param_stores {
                Some(param_stores) => {
                    return param_stores
                        .keys()
                        .map(|k| k.unperformant_to_string())
                        .collect();
                }
                None => return vec![],
            }
        }

        let values = match top_level_key {
            "feature_gates" => &data.snapshot.feature_gates,
            "dynamic_configs" => &data.snapshot.dynamic_configs,
            "layer_configs" => &data.snapshot.layer_configs,
            _ => {
                log_e!(TAG, "Invalid top level key: {}", top_level_key);
                return vec![];
            }
        };

        if entity_type == "*" {
            return values.keys().map(|k| k.unperformant_to_string()).collect();
        }

        values
            .iter()
            .filter(|(_, v)| v.view().entity().as_str() == entity_type)
            .map(|(k, _)| k.unperformant_to_string())
            .collect()
    }

    pub fn set_values(&self, specs_update: SpecsUpdate) -> Result<(), StatsigErr> {
        self.set_values_reporting_response(specs_update, None)
    }

    fn set_values_reporting_response(
        &self,
        mut specs_update: SpecsUpdate,
        response_has_updates: Option<&AtomicBool>,
    ) -> Result<(), StatsigErr> {
        let _output_scope = self.output_policy.enter();
        let update_started_at = Instant::now();
        // Updating the spec store is a three step process:
        // 1. Prep (serialized writer path). Deserialize and compare to the current snapshot.
        // 2. Apply (serialized writer path). Publish a new immutable snapshot.
        // 3. Notify (no writer lock). Emit SDK events and update the data store.
        let mut decoded_has_updates = None;
        let locked_result = (|| {
            let Some(_update_guard) = self.try_lock_for_update("set_values") else {
                return Err(StatsigErr::LockFailure(
                    "Failed to acquire spec store update lock for set_values".to_string(),
                ));
            };

            let prep_result =
                self.specs_update_prep(&mut specs_update, &mut decoded_has_updates)?;
            self.apply_prep_result(prep_result, &specs_update)
                .map_err(|e: StatsigErr| {
                    log_error_to_statsig_and_console!(self.ops_stats, TAG, e);
                    e
                })
        })();
        if let Some(response_has_updates) = response_has_updates {
            response_has_updates.store(
                decoded_has_updates
                    .unwrap_or_else(|| response_body_has_updates(&mut specs_update.data)),
                Ordering::Relaxed,
            );
        }
        let locked_result = locked_result?;

        self.finish_set_values(locked_result, specs_update, update_started_at, true)
    }
}

// -------------------------------------------------------------------------------------------- [ Private ]

fn response_body_has_updates(data: &mut ResponseData) -> bool {
    let has_updates = data
        .deserialize_into::<SpecsResponseNoUpdates>()
        .map_or(true, |response| response.has_updates);
    let _ = data.rewind();
    has_updates
}

#[derive(Default)]
struct RemoteValueState {
    verified: VerifiedRemoteConfigValues,
    partial_hydration: Option<PartialHydration>,
    pending_delta: Option<Box<IncompleteBlobConfigs>>,
}

impl RemoteValueState {
    fn should_keep_current_partial_snapshot(
        &self,
        current: &SpecStoreData,
        candidate: &SpecsResponseFull,
    ) -> bool {
        let Some(previous) = current.partial_hydration() else {
            return false;
        };
        if current.snapshot.time != candidate.time
            || current.sync_cursor.checksum != candidate.checksum
        {
            return false;
        }
        let Some(partial) = &self.partial_hydration else {
            return false;
        };
        let next = &partial.unavailable;
        if next.is_empty() {
            // When all evaluations are already verified, another unsuccessful
            // raw-sidecar fetch has no new in-memory snapshot to publish.
            return partial.failed_blobs.is_empty() && previous.failed_blobs.is_empty();
        }
        // A retry of the same revision must never withdraw a value already served.
        if !next.iter().all(|(name, slots)| {
            current.had_complete_config(name)
                || previous
                    .unavailable
                    .get(name)
                    .is_some_and(|old| slots.is_subset(old))
        }) {
            return true;
        }
        next == &previous.unavailable
            && !self.verified.iter().any(|(name, proofs)| {
                // A retained definition only changes when its missing slots change.
                // Fetching an uncached over-budget proof again cannot advance it.
                if previous.unavailable.contains_key(name) && current.had_complete_config(name) {
                    return false;
                }
                let previous = current.verified_remote_values.get(name);
                proofs
                    .keys()
                    .any(|sha| previous.is_none_or(|old| !old.contains_key(sha)))
            })
    }
}

// This short-lived result carries the prepared checksums inline to avoid
// another heap allocation on each materialized update.
#[allow(clippy::large_enum_variant)]
enum PrepResult {
    HasUpdates {
        values: Box<SpecsResponseFull>,
        field_checksums: SpecsFieldChecksums,
        response_format: SpecsFormat,
        is_delta: bool,
        spec_decode_stats: SpecDecodeStats,
        remote_values: RemoteValueState,
    },
    CursorOnly {
        lcut: u64,
        checksum: String,
        field_checksums: SpecsFieldChecksums,
        response_type: ConfigResponseType,
    },
    Duplicate,
    NoUpdates,
    CurrentValuesNewer,
}

enum LockedSetValuesResult {
    Applied(SpecsFormat, ApplyResult, ConfigResponseType, bool),
    CursorOnly(SpecsSource, Option<String>, ConfigResponseType),
    NoSemanticUpdate(SpecsSource, Option<String>, ConfigResponseType),
    Duplicate,
    CurrentValuesNewer,
}

enum DeserializedSpecs {
    Materialized {
        values: Box<SpecsResponseFull>,
        is_delta: bool,
        field_checksums: SpecsFieldChecksums,
    },
    CursorOnly {
        lcut: u64,
        checksum: String,
        field_checksums: SpecsFieldChecksums,
    },
}

struct ApplyResult {
    prev_source: SpecsSource,
    prev_lcut: u64,
    prev_checksum: Option<String>,
    time_received_at: u64,
    notification: SpecUpdateNotification,
    deferred_public_event: bool,
    spec_decode_stats: SpecDecodeStats,
    blob_repair: Option<BlobRepair>,
}

#[derive(Clone)]
struct SpecUpdateNotification {
    source: SpecsSource,
    source_api: Option<String>,
    values: Arc<SpecsResponseFull>,
}

impl SpecStore {
    fn permits_pending_delta(
        &self,
        update: &SpecsUpdate,
        hydration: &SpecsUpdateHydration,
    ) -> bool {
        self.enable_partial_blob_publication
            && self.enable_dcs_deltas
            && update.source == SpecsSource::Network
            && matches!(
                hydration.sync_trigger,
                Some(SpecsSyncTrigger::Background | SpecsSyncTrigger::Manual)
            )
    }

    fn hydration_options<'a>(
        &self,
        update: &SpecsUpdate,
        hydration: &'a SpecsUpdateHydration,
        base: &'a SpecStoreData,
    ) -> StoreHydrationOptions<'a> {
        let mut options = StoreHydrationOptions::new(&hydration.source_url, self.mmap_project_id)
            .with_sync_trigger(hydration.sync_trigger)
            .with_parse_options(SpecsResponseParseOptions::for_store(
                self.preserve_session_update_mode,
            ))
            .with_lazy_dynamic_configs(self.lazy_config_resolver.is_some())
            .with_data_store_capture(
                self.writable_data_store_for_update(&update.source, &update.data)
                    .is_some(),
            )
            .with_partial_full_response(self.enable_partial_blob_publication);
        options.json_snapshot = self.has_mmap_bootstrap().then_some(&base.snapshot);
        options.pending_proofs.full = base
            .partial_hydration()
            .and_then(|s| s.overlay.as_ref())
            .map(|overlay| &overlay.pending_proofs);
        options.pending_proofs.delta = base.partial_blobs().map(|s| s.incomplete.as_ref());
        options
    }

    pub(crate) async fn set_values_with_json_hydration_metrics(
        &self,
        update: SpecsUpdate,
        hydration: SpecsUpdateHydration,
        response_has_updates: &AtomicBool,
    ) -> Result<(), StatsigErr> {
        self.output_policy
            .scope(self.set_values_with_hydration(update, &hydration, Some(response_has_updates)))
            .await
    }

    async fn set_values_with_hydration(
        &self,
        update: SpecsUpdate,
        hydration: &SpecsUpdateHydration,
        response_has_updates: Option<&AtomicBool>,
    ) -> Result<(), StatsigErr> {
        let before = self
            .permits_pending_delta(&update, hydration)
            .then(|| self.data.load().partial_blobs().cloned())
            .flatten();
        match self.get_spec_response_format(&update) {
            SpecsFormat::Protobuf => {
                self.set_values_with_protobuf_hydration(update, hydration)
                    .await?
            }
            SpecsFormat::Json => {
                self.set_values_with_json_hydration(update, hydration, response_has_updates)
                    .await?
            }
        }
        // Materialized deltas have already retried carried targets; full responses supersede them.
        // Cursor-only and empty responses retain the pending set and still give it a retry.
        if let Some(before) = before {
            let current = self.load_data();
            if let Some(pending) = current.partial_blobs().filter(|p| Arc::ptr_eq(&before, p)) {
                self.retry_pending_configs(&current, pending, hydration)
                    .await?;
            }
        }
        Ok(())
    }

    async fn set_values_with_json_hydration(
        &self,
        mut specs_update: SpecsUpdate,
        hydration: &SpecsUpdateHydration,
        response_has_updates: Option<&AtomicBool>,
    ) -> Result<(), StatsigErr> {
        let update_started_at = Instant::now();
        if specs_update.has_updates == Some(false) {
            return self.set_values_reporting_response(specs_update, response_has_updates);
        }

        // Reuse proofs belong to this immutable snapshot. Downloads happen
        // outside the writer lock, and a changed base rejects the candidate.
        let parse_base = self.load_data();
        let options = self.hydration_options(&specs_update, hydration, &parse_base);
        let hydrated = match hydration
            .hydrator
            .prepare_json_store_update(
                &mut specs_update.data,
                options,
                &parse_base.verified_remote_values,
                response_has_updates,
            )
            .await
        {
            Ok(Some(hydrated)) => hydrated,
            Ok(None) => {
                return self.set_values_reporting_response(specs_update, response_has_updates);
            }
            Err(error) => {
                if let Some(response_has_updates) = response_has_updates {
                    response_has_updates.store(
                        response_body_has_updates(&mut specs_update.data),
                        Ordering::Relaxed,
                    );
                }
                return Err(error);
            }
        };

        let prep_result = if let Some(result) =
            self.prepare_cursor_update(&parse_base, &hydrated.values, false)
        {
            result
        } else if hydrated.values.has_updates {
            PrepResult::HasUpdates {
                field_checksums: SpecsFieldChecksums::from_specs(&hydrated.values),
                values: hydrated.values,
                response_format: SpecsFormat::Json,
                is_delta: false,
                spec_decode_stats: hydrated.spec_decode_stats,
                remote_values: RemoteValueState {
                    verified: hydrated.verified_remote_values,

                    partial_hydration: hydrated.partial_hydration,
                    pending_delta: None,
                },
            }
        } else {
            PrepResult::NoUpdates
        };

        let locked_result = self.apply_hydrated_prep_result(
            &parse_base,
            prep_result,
            &specs_update,
            SpecsFormat::Json,
            &hydration.hydrator,
            None,
        )?;

        self.finish_set_values(
            locked_result,
            specs_update,
            update_started_at,
            options.capture_data_store_bytes,
        )
    }

    async fn set_values_with_protobuf_hydration(
        &self,
        mut specs_update: SpecsUpdate,
        hydration: &SpecsUpdateHydration,
    ) -> Result<(), StatsigErr> {
        let update_started_at = Instant::now();

        if specs_update.has_updates == Some(false) {
            return self.set_values(specs_update);
        }

        // Capture the immutable parse base before touching the compressed
        // response. Parsing and remote downloads happen without the writer
        // lock; publish is allowed only if this base is still current.
        let parse_base = self.load_data();
        if proto_response_lcut(&specs_update.data)
            .is_some_and(|lcut| lcut < parse_base.published_lcut())
        {
            return self.finish_set_values(
                LockedSetValuesResult::CurrentValuesNewer,
                specs_update,
                update_started_at,
                true,
            );
        }
        if proto_response_matches_cursor(&specs_update.data, &parse_base)
            && (parse_base.partial_blobs().is_none()
                || specs_update
                    .data
                    .get_header_ref(DELTAS_USED_HEADER)
                    .is_some())
        {
            return self.finish_set_values(
                LockedSetValuesResult::Duplicate,
                specs_update,
                update_started_at,
                true,
            );
        }

        let mut next_values = Box::new(SpecsResponseFull::default());
        let partial = (self.permits_pending_delta(&specs_update, hydration)
            && parse_base.lcut() > 0
            && parse_base.partial_hydration().is_none())
        .then(|| {
            PartialBlobRefresh::new(parse_base.partial_blobs().map(|p| p.incomplete.as_ref()))
        });
        let mut base = parse_base.protobuf_parse_base(self.enable_dcs_deltas);
        base.partial_delta = partial.as_ref();
        // Repair and lazy reconciliation can replace configs outside the wire edits.
        // Only use a predecessor when the entire transition can be replayed.
        if parse_base.blob_repair.is_none() && self.lazy_config_resolver.is_none() {
            base.map_reuse = self
                .protobuf_map_reuse
                .as_ref()
                .map(|reuse| (reuse, &parse_base.snapshot));
        }
        let options = self.hydration_options(&specs_update, hydration, &parse_base);
        let hydrated = match prepare_protobuf_store_update(
            &self.ops_stats,
            base,
            next_values.as_mut(),
            &mut specs_update.data,
            &hydration.hydrator,
            options,
        )
        .await
        {
            Ok(result) => result,
            Err(first_error) => {
                // Preserve the legacy fallback for responses whose headers
                // identify protobuf but whose body is the JSON no-update
                // shape.
                if specs_update
                    .data
                    .deserialize_into::<SpecsResponseNoUpdates>()
                    .is_ok_and(|result| !result.has_updates)
                {
                    return self.finish_set_values(
                        LockedSetValuesResult::NoSemanticUpdate(
                            specs_update.source.clone(),
                            specs_update.source_api.clone(),
                            ConfigResponseType::NoUpdate,
                        ),
                        specs_update,
                        update_started_at,
                        true,
                    );
                }

                log_error_to_statsig_and_console!(self.ops_stats, TAG, first_error);
                return Err(first_error);
            }
        };

        if let Some(bytes) = hydrated.hydrated_data_store_bytes {
            specs_update.data.set_data_store_protobuf_bytes(bytes);
        }

        let prep_result = match hydrated.update {
            ProtobufUpdate::Materialized {
                field_checksums,
                is_delta,
            } => {
                if is_delta && parse_base.partial_blobs().is_some() && partial.is_none() {
                    return Err(StatsigErr::ChecksumFailure(
                        "Pending blobs require a hydrated refresh delta or full DCS".into(),
                    ));
                }
                if let Some(result) =
                    self.prepare_cursor_update(&parse_base, &next_values, is_delta)
                {
                    result
                } else if next_values.has_updates {
                    PrepResult::HasUpdates {
                        values: next_values,
                        field_checksums,
                        response_format: SpecsFormat::Protobuf,
                        is_delta,
                        spec_decode_stats: hydrated.spec_decode_stats,
                        remote_values: RemoteValueState {
                            verified: hydrated.verified_remote_values,

                            partial_hydration: hydrated.partial_hydration,
                            pending_delta: partial
                                .as_ref()
                                .filter(|_| is_delta)
                                .and_then(PartialBlobRefresh::take_incomplete),
                        },
                    }
                } else {
                    PrepResult::NoUpdates
                }
            }
            ProtobufUpdate::CursorOnly {
                lcut,
                checksum,
                field_checksums,
            } => {
                if cursor_is_stale_or_duplicate(&parse_base, lcut, &checksum) {
                    PrepResult::CurrentValuesNewer
                } else {
                    PrepResult::CursorOnly {
                        lcut,
                        checksum,
                        field_checksums,
                        response_type: ConfigResponseType::Delta,
                    }
                }
            }
        };

        let locked_result = self.apply_hydrated_prep_result(
            &parse_base,
            prep_result,
            &specs_update,
            SpecsFormat::Protobuf,
            &hydration.hydrator,
            hydrated.map_changes,
        )?;

        self.finish_set_values(
            locked_result,
            specs_update,
            update_started_at,
            options.capture_data_store_bytes,
        )
    }

    fn apply_hydrated_prep_result(
        &self,
        parse_base: &SpecStoreData,
        prep_result: PrepResult,
        specs_update: &SpecsUpdate,
        response_format: SpecsFormat,
        hydrator: &RemoteConfigValueHydrator,
        map_changes: Option<ProtobufMapChanges>,
    ) -> Result<LockedSetValuesResult, StatsigErr> {
        let (operation, format_label, metric_format) = match response_format {
            SpecsFormat::Json => ("set_values_with_json_hydration", "JSON", "json"),
            SpecsFormat::Protobuf => ("set_values_with_protobuf_hydration", "protobuf", "protobuf"),
        };
        let (result, reused_seed) = {
            let Some(_update_guard) = self.try_lock_for_update(operation) else {
                return Err(StatsigErr::LockFailure(format!(
                    "Failed to acquire spec store update lock for hydrated {format_label} set_values"
                )));
            };
            if !same_parse_base(parse_base, &self.load_data()) {
                return Err(StatsigErr::LockFailure(format!(
                    "Spec store base changed while hydrated {format_label} update was parsing"
                )));
            }
            let result = self.apply_prep_result(prep_result, specs_update);
            let reused_seed = match (&self.protobuf_map_reuse, map_changes, &result) {
                (
                    Some(reuse),
                    Some(changes),
                    Ok(LockedSetValuesResult::Applied(_, applied, ..)),
                ) if applied.blob_repair.is_none() => {
                    let reused_seed = changes.reused_seed;
                    reuse.publish(&parse_base.snapshot, &applied.notification.values, changes);
                    Some(reused_seed)
                }
                _ => None,
            };
            (result, reused_seed)
        };
        if let Some(reused) = reused_seed {
            let outcome = if reused { "reused" } else { "copied" };
            self.ops_stats_log_proto_count(CONFIG_PROTO_MAP_SEED_COUNT_METRIC, outcome);
        }
        // Scoped sources can supply their own hydration observer.
        if let Ok(LockedSetValuesResult::Applied(_, applied, ..)) = &result {
            if let Some(repair) = &applied.blob_repair {
                repair.log_new_failures(hydrator, parse_base, metric_format);
            }
        }
        result.map_err(|error: StatsigErr| {
            log_error_to_statsig_and_console!(self.ops_stats, TAG, error);
            error
        })
    }

    fn apply_prep_result(
        &self,
        prep_result: PrepResult,
        specs_update: &SpecsUpdate,
    ) -> Result<LockedSetValuesResult, StatsigErr> {
        if self.load_data().partial_hydration().is_some()
            && matches!(
                &prep_result,
                PrepResult::CursorOnly { .. } | PrepResult::HasUpdates { is_delta: true, .. }
            )
        {
            return Err(StatsigErr::InvalidOperation(
                "A full snapshot is required to repair missing remote config values".to_string(),
            ));
        }
        match prep_result {
            PrepResult::HasUpdates {
                values,
                field_checksums,
                response_format,
                is_delta,
                spec_decode_stats,
                remote_values,
            } => {
                Self::validate_scoped_expected_metadata(
                    specs_update,
                    values.checksum.as_deref(),
                    values.time,
                )?;
                if remote_values.should_keep_current_partial_snapshot(&self.load_data(), &values) {
                    return Ok(LockedSetValuesResult::NoSemanticUpdate(
                        specs_update.source.clone(),
                        specs_update.source_api.clone(),
                        ConfigResponseType::from_applied_response_data(&specs_update.data),
                    ));
                }
                let apply_result = self.specs_update_apply(
                    values,
                    field_checksums,
                    (&specs_update.source, &specs_update.source_api),
                    SpecUpdateOrigin::Response { is_delta },
                    spec_decode_stats,
                    remote_values,
                )?;
                Ok(LockedSetValuesResult::Applied(
                    response_format,
                    apply_result,
                    ConfigResponseType::from_applied_response_data(&specs_update.data),
                    is_delta,
                ))
            }
            PrepResult::CursorOnly {
                lcut,
                checksum,
                field_checksums,
                response_type,
            } => {
                Self::validate_scoped_expected_metadata(
                    specs_update,
                    Some(checksum.as_str()),
                    lcut,
                )?;
                self.specs_cursor_update_apply(
                    lcut,
                    checksum,
                    field_checksums,
                    specs_update.source.clone(),
                    specs_update.source_api.clone(),
                );
                Ok(LockedSetValuesResult::CursorOnly(
                    specs_update.source.clone(),
                    specs_update.source_api.clone(),
                    response_type,
                ))
            }
            PrepResult::CurrentValuesNewer => Ok(LockedSetValuesResult::CurrentValuesNewer),
            PrepResult::Duplicate => Ok(LockedSetValuesResult::Duplicate),
            PrepResult::NoUpdates => Ok(LockedSetValuesResult::NoSemanticUpdate(
                specs_update.source.clone(),
                specs_update.source_api.clone(),
                ConfigResponseType::NoUpdate,
            )),
        }
    }

    fn validate_scoped_expected_metadata(
        specs_update: &SpecsUpdate,
        actual_checksum: Option<&str>,
        actual_lcut: u64,
    ) -> Result<(), StatsigErr> {
        let is_scoped_update = matches!(
            &specs_update.source,
            SpecsSource::Adapter(name) if name == "ScopedConfigSource"
        ) && specs_update.source_api.as_deref()
            == Some("ScopedConfigSource");

        if is_scoped_update
            && specs_update
                .data
                .scoped_expected_checksum()
                .is_some_and(|expected| actual_checksum != Some(expected))
        {
            return Err(StatsigErr::ChecksumFailure(
                "Scoped configuration payload checksum does not match its metadata".to_string(),
            ));
        }

        if is_scoped_update
            && specs_update
                .data
                .scoped_expected_lcut()
                .is_some_and(|expected| actual_lcut > expected)
        {
            return Err(StatsigErr::ChecksumFailure(
                "Scoped configuration payload LCUT is newer than its metadata".to_string(),
            ));
        }

        Ok(())
    }

    fn finish_set_values(
        &self,
        locked_result: LockedSetValuesResult,
        specs_update: SpecsUpdate,
        update_started_at: Instant,
        allow_data_store_write: bool,
    ) -> Result<(), StatsigErr> {
        if matches!(
            &locked_result,
            LockedSetValuesResult::NoSemanticUpdate(..)
                | LockedSetValuesResult::Duplicate
                | LockedSetValuesResult::CurrentValuesNewer
        ) {
            self.ops_stats_refresh_remote_config_snapshot();
        }
        let (response_format, apply_result, response_type, is_delta) = match locked_result {
            LockedSetValuesResult::Applied(
                response_format,
                apply_result,
                response_type,
                is_delta,
            ) => {
                if is_delta {
                    self.ops_stats_log_proto_update(CONFIG_PROTO_UPDATE_MATERIALIZED);
                }
                (response_format, apply_result, response_type, is_delta)
            }
            LockedSetValuesResult::CursorOnly(source, source_api, response_type)
            | LockedSetValuesResult::NoSemanticUpdate(source, source_api, response_type) => {
                if matches!(response_type, ConfigResponseType::Delta) {
                    self.ops_stats_log_proto_update(CONFIG_PROTO_UPDATE_CURSOR_ONLY);
                    self.ops_stats_log_proto_update_latency(
                        CONFIG_PROTO_UPDATE_CURSOR_ONLY,
                        update_started_at.elapsed().as_secs_f64() * 1000.0,
                    );
                }
                self.ops_stats_log_no_update(source, source_api, response_type);
                return Ok(());
            }
            LockedSetValuesResult::CurrentValuesNewer => return Ok(()),
            LockedSetValuesResult::Duplicate => {
                self.ops_stats_log_proto_update(CONFIG_PROTO_UPDATE_DUPLICATE);
                return Ok(());
            }
        };

        self.ops_stats_log_interned_mmap_spec_decode(apply_result.spec_decode_stats);

        if self.release_unused_heap_memory_after_update {
            try_release_unused_heap_memory();
        }

        let notify_result = self
            .specs_update_notify(
                response_format,
                response_type,
                Some(specs_update.data),
                apply_result,
                allow_data_store_write && !is_delta,
            )
            .map_err(|e| {
                log_error_to_statsig_and_console!(self.ops_stats, TAG, e);
                e
            });

        if is_delta {
            self.ops_stats_log_proto_update_latency(
                CONFIG_PROTO_UPDATE_MATERIALIZED,
                update_started_at.elapsed().as_secs_f64() * 1000.0,
            );
        }

        notify_result
    }

    pub(crate) fn load_data(&self) -> Arc<SpecStoreData> {
        self.data.load_full()
    }

    pub(crate) fn use_snapshot_default_environment<T>(
        &self,
        f: impl FnOnce(Option<&HashMap<String, DynamicValue>>) -> T,
    ) -> T {
        let data = self.data.load();
        f(data.default_environment())
    }

    pub(crate) fn load_data_with_shared_id_lists(&self, source: &SpecStore) -> Arc<SpecStoreData> {
        let current = self.load_data();
        let shared = source.data.load();
        if Arc::ptr_eq(&current.id_lists, &shared.id_lists) {
            return current;
        }
        drop(shared);

        let Some(_update_guard) = self.update_lock.try_lock() else {
            let shared = source.data.load();
            if Arc::ptr_eq(&current.id_lists, &shared.id_lists) {
                return current;
            }
            let mut snapshot = current.as_ref().clone();
            snapshot.id_lists = Arc::clone(&shared.id_lists);
            return Arc::new(snapshot);
        };

        let current = self.load_data();
        let shared = source.data.load();
        if Arc::ptr_eq(&current.id_lists, &shared.id_lists) {
            return current;
        }

        let mut snapshot = current.as_ref().clone();
        snapshot.id_lists = Arc::clone(&shared.id_lists);
        let snapshot = Arc::new(snapshot);
        self.data.store(Arc::clone(&snapshot));
        self.config_updates.notify();
        snapshot
    }

    fn publish_data(&self, data: impl Into<Arc<SpecStoreData>>) {
        let mut data = data.into();
        // Material updates, lazy refreshes and V3 attachment all publish here.
        // A cursor or ID-list update can reuse the same immutable snapshot.
        if self.compile_evaluation
            && data
                .compiled
                .as_ref()
                .is_none_or(|p| !Arc::ptr_eq(p.source(), &data.snapshot))
        {
            let plan = crate::evaluation::compiled::ResolvedSpecCache::for_snapshot(&data.snapshot);
            Arc::make_mut(&mut data).compiled = Some(plan);
        }
        if let Some(reuse) = &self.protobuf_map_reuse {
            reuse.discard_stale(&data.snapshot);
        }
        if self.should_report_blob_snapshot_backing() {
            self.data.store(Arc::clone(&data));
            self.ops_stats_log_remote_config_snapshot(&data);
        } else {
            self.data.store(data);
        }
        self.config_updates.notify();
    }

    #[cfg(feature = "ffi-support")]
    pub(crate) fn config_updates(&self) -> Arc<crate::ConfigUpdates> {
        self.config_updates.clone()
    }

    pub(crate) fn close_config_updates(&self) {
        if let Some(resolver) = &self.lazy_config_resolver {
            resolver.shutdown();
        }
        self.config_updates.close();
    }

    fn try_lock_for_update(&self, operation: &str) -> Option<MutexGuard<'_, ()>> {
        match self.update_lock.try_lock_for(LOCK_TIMEOUT) {
            Some(guard) => Some(guard),
            None => {
                log_e!(
                    TAG,
                    "Failed to acquire spec store update lock for {}",
                    operation
                );
                None
            }
        }
    }

    fn specs_update_prep(
        &self,
        specs_update: &mut SpecsUpdate,
        decoded_has_updates: &mut Option<bool>,
    ) -> Result<PrepResult, StatsigErr> {
        if specs_update.has_updates == Some(false) {
            return Ok(PrepResult::NoUpdates);
        }

        let response_format = self.get_spec_response_format(specs_update);
        let read_data = self.load_data();
        if matches!(response_format, SpecsFormat::Protobuf)
            && proto_response_lcut(&specs_update.data)
                .is_some_and(|lcut| lcut < read_data.published_lcut())
        {
            return Ok(PrepResult::CurrentValuesNewer);
        }
        if read_data.partial_blobs().is_none()
            && matches!(response_format, SpecsFormat::Protobuf)
            && proto_response_matches_cursor(&specs_update.data, &read_data)
        {
            return Ok(PrepResult::Duplicate);
        }
        // First, try a full or delta specs response deserialization
        let first_deserialize_result =
            self.deserialize_specs_data(&read_data, &response_format, &mut specs_update.data);

        let first_deserialize_error = match first_deserialize_result {
            Ok((
                DeserializedSpecs::Materialized {
                    values: next_values,
                    is_delta,
                    field_checksums,
                },
                spec_decode_stats,
            )) => {
                if is_delta && read_data.partial_blobs().is_some() {
                    // This synchronous adapter has no hydrator. A full snapshot is required to
                    // supersede pending state without dropping outstanding targets.
                    return Err(StatsigErr::ChecksumFailure(
                        "Pending blobs require a hydrated delta or full DCS".into(),
                    ));
                }
                // A successful in-place decode need not validate trailing bytes. Only true
                // is conclusive here: the legacy metrics parser also calls invalid JSON full.
                if matches!(response_format, SpecsFormat::Json) && next_values.has_updates {
                    *decoded_has_updates = Some(true);
                }
                if let Some(result) = self.prepare_cursor_update(&read_data, &next_values, is_delta)
                {
                    return Ok(result);
                }

                if next_values.has_updates {
                    return Ok(PrepResult::HasUpdates {
                        values: next_values,
                        field_checksums,
                        response_format,
                        is_delta,
                        spec_decode_stats,
                        remote_values: RemoteValueState::default(),
                    });
                }

                None
            }
            Ok((
                DeserializedSpecs::CursorOnly {
                    lcut,
                    checksum,
                    field_checksums,
                },
                _,
            )) => {
                if cursor_is_stale_or_duplicate(&read_data, lcut, &checksum) {
                    return Ok(PrepResult::CurrentValuesNewer);
                }

                return Ok(PrepResult::CursorOnly {
                    lcut,
                    checksum,
                    field_checksums,
                    response_type: ConfigResponseType::Delta,
                });
            }
            Err(e) => Some(e),
        };

        // Second, try a No Updates deserialization
        let second_deserialize_result = specs_update
            .data
            .deserialize_into::<SpecsResponseNoUpdates>();

        *decoded_has_updates = Some(
            second_deserialize_result
                .as_ref()
                .map_or(true, |response| response.has_updates),
        );
        let second_deserialize_error = match second_deserialize_result {
            Ok(result) => {
                if !result.has_updates {
                    return Ok(PrepResult::NoUpdates);
                }

                None
            }
            Err(e) => Some(e),
        };

        let error = first_deserialize_error
            .or(second_deserialize_error)
            .unwrap_or_else(|| {
                StatsigErr::JsonParseError("SpecsResponse".to_string(), "Unknown error".to_string())
            });

        Err(error)
    }

    fn specs_update_apply(
        &self,
        mut next_values: Box<SpecsResponseFull>,
        field_checksums: SpecsFieldChecksums,
        (source, source_api): (&SpecsSource, &Option<String>),
        update: SpecUpdateOrigin,
        mut spec_decode_stats: SpecDecodeStats,
        mut remote_values: RemoteValueState,
    ) -> Result<ApplyResult, StatsigErr> {
        let data = self.load_data();
        let sync_cursor = ConfigSyncCursor {
            lcut: next_values.time,
            checksum: next_values.checksum.clone(),
        };
        // Propagation measures fully hydrated publications, even if the wire cursor advanced earlier.
        let (prev_lcut, prev_checksum) = if data.partial_blobs().is_some() {
            (data.snapshot.time, data.snapshot.checksum.clone())
        } else {
            (data.lcut(), data.checksum().map(str::to_string))
        };
        let partial_blobs = remote_values
            .pending_delta
            .take()
            .map(|incomplete| {
                restore_pending_configs(
                    &data,
                    &mut next_values,
                    &mut remote_values.verified,
                    incomplete,
                )
                .map(Arc::new)
            })
            .transpose()?;
        if partial_blobs.is_some() {
            // Evaluation subscribers may persist these bytes. Only the in-memory protocol
            // cursor can advance while we retain the missing targets for retry.
            next_values.time = prev_lcut;
        }
        if let Some(ref mut repair) = remote_values.partial_hydration {
            spec_decode_stats.with_mmap_project(self.mmap_project_id, || {
                restore_full_configs(&data, &mut next_values, &mut remote_values.verified, repair)
            })?;
        }
        let partial_hydration = remote_values.partial_hydration.map(Arc::new);
        if partial_blobs.is_some()
            || partial_hydration
                .as_ref()
                .is_some_and(|repair| !repair.failed_blobs.is_empty())
        {
            next_values.checksum = None;
        }
        self.reconcile_lazy_configs(&mut next_values, &mut remote_values.verified);
        let blob_repair = partial_blobs
            .map(BlobRepair::Delta)
            .or_else(|| partial_hydration.map(BlobRepair::Full));
        if let Some(configs) = &self.global_configs {
            let shared_update = if self.has_mmap_bootstrap() {
                SharedConfigUpdate::MmapRefresh
            } else {
                SharedConfigUpdate::Ordinary
            };
            configs.apply_specs(
                &next_values,
                sync_cursor.lcut,
                update.is_delta(),
                shared_update,
                self.ops_stats.remote_telemetry_disabled(),
            );
        }

        let prev_source = data.source.clone();
        let time_received_at = Utc::now().timestamp_millis() as u64;
        let values: Arc<SpecsResponseFull> = Arc::from(next_values);
        // Standard SDK instances skip this preparation and conservatively report unknown/true.
        // LCUT cannot prove unchanged results across conditions or scheduled override activations.
        // Inspect the complete post-delta snapshot and retain past activations for old clients.
        let conditions = || {
            effective_conditions(
                &values,
                blob_repair
                    .as_ref()
                    .and_then(BlobRepair::retained_conditions),
            )
        };
        let may_have_time_dependent_evaluations = !self.prepare_time_dependence_metadata
            || conditions().any(|condition| condition.condition_type.as_str() == "current_time")
            || values.overrides.as_ref().is_some_and(|overrides| {
                overrides.values().flatten().any(|mapping| {
                    mapping
                        .rules
                        .iter()
                        .any(|rule| rule.start_time.unwrap_or_default() > 0)
                })
            });
        let has_id_list_conditions = self.prepare_snapshot_evaluation_data
            && conditions().any(|condition| {
                matches!(
                    condition
                        .operator
                        .as_ref()
                        .map(|operator| operator.as_str()),
                    Some("in_segment_list" | "not_in_segment_list")
                )
            });
        let (auto_capture_settings_value, auto_capture_settings_hash) =
            if self.prepare_snapshot_evaluation_data {
                build_auto_capture_settings_projection(values.as_ref())
            } else {
                (None, 0)
            };
        let live_overlay_target_app_index = Arc::new(OnceLock::new());
        if self.prepare_snapshot_evaluation_data {
            live_overlay_target_app_index
                .get_or_init(|| build_live_overlay_target_app_index(values.as_ref()));
        }
        let notification = SpecUpdateNotification {
            source: source.clone(),
            source_api: source_api.clone(),
            values: Arc::clone(&values),
        };

        let gcir_evaluation_plan = Arc::new(OnceLock::new());
        if self.precompute_gcir_evaluation_plan {
            gcir_evaluation_plan
                .get_or_init(|| GcirEvaluationPlan::new(values.as_ref(), &HashUtil::new()));
        }

        self.publish_data(SpecStoreData {
            source: source.clone(),
            source_api: source_api.clone(),
            time_received_at: Some(time_received_at),
            compiled: None,
            snapshot: values,
            default_environment: OnceLock::new(),
            stop_after_rule_failure: OnceLock::new(),
            id_lists: data.id_lists.clone(),
            has_id_list_conditions,
            may_have_time_dependent_evaluations,
            id_list_lookup_conditions: Arc::new(OnceLock::new()),
            id_list_dependencies: Arc::new(Default::default()),
            auto_capture_settings_value,
            auto_capture_settings_hash,
            live_overlay_target_app_index,
            gcir_evaluation_plan,
            sync_cursor,
            spec_decode_stats,
            field_checksums,
            verified_remote_values: Arc::new(remote_values.verified),
            blob_repair: blob_repair.clone(),
            lazy_dynamic_configs_enabled: self.lazy_config_resolver.is_some(),
        });

        let deferred_public_event =
            self.pending_events
                .lock()
                .stage(&notification, update, blob_repair.is_none());

        Ok(ApplyResult {
            prev_source,
            prev_lcut,
            prev_checksum,
            time_received_at,
            notification,
            deferred_public_event,
            spec_decode_stats,
            blob_repair,
        })
    }

    fn specs_cursor_update_apply(
        &self,
        lcut: u64,
        checksum: String,
        field_checksums: SpecsFieldChecksums,
        source: SpecsSource,
        source_api: Option<String>,
    ) {
        if let Some(configs) = &self.global_configs {
            configs.advance_specs_time(lcut);
        }
        let data = self.load_data();
        let mut next_data = data.as_ref().clone();
        next_data.source = source;
        next_data.source_api = source_api;
        next_data.time_received_at = Some(Utc::now().timestamp_millis() as u64);
        next_data.sync_cursor = ConfigSyncCursor {
            lcut,
            checksum: Some(checksum),
        };
        next_data.field_checksums = field_checksums;
        self.publish_data(next_data);
    }

    fn specs_update_notify(
        &self,
        response_format: SpecsFormat,
        response_type: ConfigResponseType,
        response_data: Option<ResponseData>,
        apply_result: ApplyResult,
        allow_data_store_write: bool,
    ) -> Result<(), StatsigErr> {
        let notification = &apply_result.notification;
        // A subscriber can bootstrap another SDK from a complete snapshot.
        if apply_result.blob_repair.is_none() && !apply_result.deferred_public_event {
            notification.emit(&self.event_emitter);
        }
        if response_data.is_some() || apply_result.deferred_public_event {
            self.emit_pending_events();
        }

        // Store complete snapshots only. Reuse the original codec when the datastore supports it;
        // an HTTP-decoded protobuf has no compressed bytes to preserve.
        if apply_result.blob_repair.is_some() {
            // Propagation measures complete publications. This snapshot still serves older
            // values for pending configs and must not be persisted at its wire cursor.
            return Ok(());
        }
        if let Some(data) = response_data.filter(|_| allow_data_store_write) {
            // A failed capability check before hydration skips sidecar capture.
            // Do not let a later successful check persist the original protobuf.
            self.try_update_data_store(
                &notification.source,
                data,
                apply_result.time_received_at,
                notification.values.checksum.clone(),
            );
        }

        self.ops_stats_log_config_propagation_diff(&apply_result, response_format, response_type);

        Ok(())
    }

    fn deserialize_specs_data(
        &self,
        current_data: &SpecStoreData,
        response_format: &SpecsFormat,
        response_data: &mut ResponseData,
    ) -> Result<(DeserializedSpecs, SpecDecodeStats), StatsigErr> {
        let (result, spec_decode_stats) = track_spec_decodes(|| {
            InternedStore::with_mmap_project(self.mmap_project_id, || {
                let mut next_values = Box::new(SpecsResponseFull::default());

                match response_format {
                    SpecsFormat::Protobuf => {
                        let update = deserialize_protobuf_for_store_with_options(
                            &self.ops_stats,
                            current_data.protobuf_parse_base(self.enable_dcs_deltas),
                            next_values.as_mut(),
                            response_data,
                            SpecsResponseParseOptions::for_store(self.preserve_session_update_mode)
                                .with_lazy_dynamic_configs(self.lazy_config_resolver.is_some()),
                        )?;
                        match update {
                            ProtobufUpdate::Materialized {
                                field_checksums,
                                is_delta,
                            } => Ok(DeserializedSpecs::Materialized {
                                values: next_values,
                                field_checksums,
                                is_delta,
                            }),
                            ProtobufUpdate::CursorOnly {
                                lcut,
                                checksum,
                                field_checksums,
                            } => Ok(DeserializedSpecs::CursorOnly {
                                lcut,
                                checksum,
                                field_checksums,
                            }),
                        }
                    }
                    SpecsFormat::Json => {
                        let parse_options =
                            SpecsResponseParseOptions::for_store(self.preserve_session_update_mode)
                                .with_lazy_dynamic_configs(self.lazy_config_resolver.is_some());
                        let snapshot = self.has_mmap_bootstrap().then_some(&current_data.snapshot);
                        InternedStore::with_json_snapshot(snapshot, || {
                            with_parse_options(parse_options, || {
                                response_data.deserialize_in_place(next_values.as_mut())
                            })
                        })?;
                        let field_checksums = SpecsFieldChecksums::from_specs(&next_values);
                        Ok(DeserializedSpecs::Materialized {
                            values: next_values,
                            field_checksums,
                            is_delta: false,
                        })
                    }
                }
            })
        });

        Ok((result?, spec_decode_stats))
    }

    fn get_spec_response_format(&self, update: &SpecsUpdate) -> SpecsFormat {
        if is_protobuf_response(&update.data) {
            SpecsFormat::Protobuf
        } else {
            SpecsFormat::Json
        }
    }

    fn writable_data_store_for_update(
        &self,
        source: &SpecsSource,
        data: &ResponseData,
    ) -> Option<&Arc<dyn DataStoreTrait>> {
        if source != &SpecsSource::Network || data.get_header_ref("x-deltas-used").is_some() {
            return None;
        }
        self.data_store.as_ref().filter(|data_store| {
            !(data_store.is_read_only()
                || (data_store.write_once()
                    && self.data_store_write_claimed.load(Ordering::Acquire)))
        })
    }

    fn try_update_data_store(
        &self,
        source: &SpecsSource,
        data: ResponseData,
        now: u64,
        checksum: Option<String>,
    ) {
        let Some(data_store) = self.writable_data_store_for_update(source, &data) else {
            return;
        };
        let pending_publication = if data_store.write_once() {
            if self
                .data_store_write_claimed
                .compare_exchange(false, true, Ordering::AcqRel, Ordering::Acquire)
                .is_err()
            {
                return;
            }
            Some(Arc::clone(&self.data_store_write_claimed))
        } else {
            None
        };
        let mut write = DataStoreWrite {
            data_store: Arc::clone(data_store),
            pending_publication,
        };

        let stored_codec = ProtobufBody::from_response(&data).map(ProtobufBody::storage_codec);
        let data_store_key = match stored_codec {
            Some(ProtoCompression::Brotli) => self.data_store_keys.statsig_br.clone(),
            Some(ProtoCompression::Zstd) => self.data_store_keys.statsig_zstd.clone(),
            None => self.data_store_keys.plain_text.clone(),
        };
        let is_protobuf = stored_codec.is_some();

        let spawn_result = self.statsig_runtime.spawn(
            "spec_store_update_data_store",
            move |shutdown_notify| async move {
                let data_bytes = match prepare_data_store_bytes(data).await {
                    Ok(bytes) => bytes,
                    Err(error) => {
                        log_e!(TAG, "Failed to prepare data store snapshot: {}", error);
                        return;
                    }
                };

                // Retry the prepared snapshot directly: unchanged responses can be skipped
                // before this path, and later responses need no additional cache payload.
                let publish = async {
                    loop {
                        match write_specs_to_data_store(
                            write.data_store.as_ref(),
                            &data_store_key,
                            &data_bytes,
                            checksum.as_deref(),
                            now,
                            is_protobuf,
                        )
                        .await
                        {
                            DataStoreWriteOutcome::Published => {
                                write.pending_publication.take();
                                return;
                            }
                            DataStoreWriteOutcome::UnsupportedPayload => return,
                            DataStoreWriteOutcome::Failed => {}
                        }
                        if write.pending_publication.is_none() {
                            return;
                        }
                        tokio::time::sleep(Duration::from_secs(1)).await;
                    }
                };
                tokio::select! {
                    _ = shutdown_notify.notified() => {},
                    _ = publish => {},
                }
            },
        );

        if let Err(e) = spawn_result {
            log_e!(
                TAG,
                "Failed to spawn spec store update data store task: {e}"
            );
        }
    }

    fn prepare_cursor_update(
        &self,
        data: &SpecStoreData,
        next_values: &SpecsResponseFull,
        is_delta: bool,
    ) -> Option<PrepResult> {
        let curr_checksum = data.checksum().unwrap_or_default();
        let new_checksum = next_values.checksum.as_deref().unwrap_or_default();

        let published_time = data.published_lcut();
        if next_values.time < published_time {
            return Some(PrepResult::CurrentValuesNewer);
        }
        // A complete response at the same wire cursor can repair a partial evaluation.
        if data.partial_blobs().is_some() && next_values.has_updates {
            return None;
        }
        let checksums_match = !curr_checksum.is_empty() && curr_checksum == new_checksum;

        if checksums_match && next_values.has_updates && next_values.time > data.lcut() {
            // Identical content can have a newer cursor. Retaining the old cursor
            // can strand subsequent delta requests outside the server's cache window.
            return Some(PrepResult::CursorOnly {
                lcut: next_values.time,
                checksum: new_checksum.to_string(),
                field_checksums: data.field_checksums,
                response_type: if is_delta {
                    ConfigResponseType::Delta
                } else {
                    ConfigResponseType::Full
                },
            });
        }

        if checksums_match {
            log_d!(
                TAG,
                "Received values for [time: {}, checksum: {}], but currently has published values for [time: {}, checksum: {}] and request cursor [time: {}, checksum: {}]. Ignoring values.",
                next_values.time,
                new_checksum,
                published_time,
                data.snapshot.checksum.as_deref().unwrap_or_default(),
                data.lcut(),
                curr_checksum,
            );
            return Some(PrepResult::CurrentValuesNewer);
        }

        None
    }
}

pub(crate) fn build_live_overlay_target_app_index(
    snapshot: &SpecsResponseFull,
) -> LiveOverlayTargetAppIndex {
    let mut index = LiveOverlayTargetAppIndex::default();

    for specs in [
        &snapshot.feature_gates,
        &snapshot.dynamic_configs,
        &snapshot.layer_configs,
    ] {
        for (_, spec) in specs.iter() {
            if spec.session_update_mode() != Some("live") {
                continue;
            }

            index.has_live_entities = true;
            if let Some(target_app_ids) = spec.view().target_app_ids() {
                index.target_app_ids.extend(
                    target_app_ids
                        .into_iter()
                        .map(|target_app_id| target_app_id.as_str().to_string()),
                );
            }
        }
    }

    index
}

fn build_auto_capture_settings_projection(
    snapshot: &SpecsResponseFull,
) -> (Option<Arc<Value>>, u64) {
    let Some(settings) = snapshot.auto_capture_settings.as_ref() else {
        return (None, 0);
    };

    let value = serde_json::to_value(settings).ok().map(Arc::new);
    let disabled_events: BTreeMap<&str, &bool> = settings
        .disabled_events
        .iter()
        .map(|(event, disabled)| (event.as_str(), disabled))
        .collect();
    let serialized = serde_json::to_string(&disabled_events).unwrap_or_default();

    (value, hashing::hash_one(serialized.as_bytes()))
}

struct DataStoreWrite {
    data_store: Arc<dyn DataStoreTrait>,
    // Claimed before scheduling; successful publication leaves it claimed.
    pending_publication: Option<Arc<AtomicBool>>,
}

impl Drop for DataStoreWrite {
    fn drop(&mut self) {
        if let Some(claimed) = &self.pending_publication {
            claimed.store(false, Ordering::Release);
        }
    }
}

enum DataStoreWriteOutcome {
    Published,
    Failed,
    UnsupportedPayload,
}

async fn write_specs_to_data_store(
    data_store: &dyn DataStoreTrait,
    data_store_key: &str,
    data_bytes: &[u8],
    checksum: Option<&str>,
    now: u64,
    is_protobuf: bool,
) -> DataStoreWriteOutcome {
    match data_store
        .set_bytes(
            data_store_key,
            data_bytes,
            Some(now),
            checksum.map(str::to_owned),
        )
        .await
    {
        Ok(()) => return DataStoreWriteOutcome::Published,
        Err(e @ StatsigErr::BytesNotImplemented) if is_protobuf => {
            if data_store
                .support_polling_updates_for(RequestPath::RulesetsV2)
                .await
            {
                log_w!(
                    TAG,
                    "Failed to write protobuf specs to data store as bytes. Protobuf specs cannot fall back to string writes: {}",
                    e
                );
            }
            return DataStoreWriteOutcome::UnsupportedPayload;
        }
        Err(e @ StatsigErr::BytesNotImplemented) => {
            log_w!(
                TAG,
                "Data store bytes write is not implemented. Falling back to string write: {}",
                e
            );
        }
        Err(e) => {
            log_w!(TAG, "Failed to write specs to data store as bytes: {}", e);
            return DataStoreWriteOutcome::Failed;
        }
    }

    let data_string = match std::str::from_utf8(data_bytes) {
        Ok(s) => s,
        Err(e) => {
            log_w!(
                TAG,
                "Skipping data store string write because payload is not valid UTF-8: {}",
                e
            );
            return DataStoreWriteOutcome::UnsupportedPayload;
        }
    };

    match data_store.set(data_store_key, data_string, Some(now)).await {
        Ok(()) => DataStoreWriteOutcome::Published,
        Err(e) => {
            log_w!(TAG, "Failed to write specs to data store as string: {}", e);
            DataStoreWriteOutcome::Failed
        }
    }
}

// -------------------------------------------------------------------------------------------- [ OpsStats Helpers ]

impl SpecStore {
    fn should_report_blob_snapshot_backing(&self) -> bool {
        self.internal_observability_enabled && !self.output_policy.is_silent()
    }

    fn ops_stats_refresh_remote_config_snapshot(&self) {
        if !self.should_report_blob_snapshot_backing() {
            return;
        }
        // A no-update poll can finish after another writer publishes. Observe the
        // latest snapshot under the same lock as publication, or skip this refresh.
        let Some(_update_guard) = self.update_lock.try_lock() else {
            return;
        };
        self.ops_stats_log_remote_config_snapshot(&self.load_data());
    }

    fn ops_stats_log_remote_config_snapshot(&self, data: &SpecStoreData) {
        if !self.should_report_blob_snapshot_backing() {
            return;
        }

        // The registry already deduplicates by (config, SHA) and shares the actual
        // parsed values. Missing provenance is not evidence of an inline value.
        let mut mmap = 0usize;
        let mut non_mmap = 0usize;
        for values in data.verified_remote_values.values() {
            for value in values.values() {
                if value.value.get_json_archived_ref().is_some() {
                    mmap += 1;
                } else {
                    non_mmap += 1;
                }
            }
        }

        // Keep labels stable and emit zeros so a removed/replaced blob clears
        // its previous gauge. Do not attach a config, rule, SHA or update trigger.
        for (backing, count) in [("mmap", mmap), ("non_mmap", non_mmap)] {
            self.ops_stats.try_log(ObservabilityEvent::new_event(
                MetricType::Gauge,
                REMOTE_CONFIG_SNAPSHOT_VERIFIED_VALUES_METRIC.to_string(),
                count as f64,
                Some(HashMap::from([
                    ("backing".to_string(), backing.to_string()),
                    ("sdk_key".to_string(), self.loggable_sdk_key.clone()),
                ])),
            ));
        }
    }

    fn ops_stats_log_id_list_sizes(
        &self,
        previous: &HashMap<String, IdList>,
        installed: &HashMap<String, IdList>,
    ) {
        for (name, list) in installed {
            // Signed download URLs can rotate without changing the installed list.
            if previous.get(name).is_some_and(|old| {
                Arc::ptr_eq(&old.ids, &list.ids)
                    && old.metadata.size == list.metadata.size
                    && old.metadata.creation_time == list.metadata.creation_time
                    && old.metadata.file_id == list.metadata.file_id
            }) {
                continue;
            }
            self.ops_stats.try_log(ObservabilityEvent::new_event(
                MetricType::Gauge,
                "id_list_size".into(),
                list.ids.len() as f64,
                Some(HashMap::from([("id_list_name".into(), name.clone())])),
            ));
        }
    }

    fn ops_stats_log_interned_mmap_spec_decode(&self, stats: SpecDecodeStats) {
        if !self.internal_observability_enabled || stats.total == 0 {
            return;
        }

        let (source, reason) = if stats.mmap == stats.total {
            ("mmap", "preloaded")
        } else if stats.mmap > 0 {
            ("mixed", "partial_match")
        } else if self.has_mmap_bootstrap() || InternedStore::has_mapped_specs(self.mmap_project_id)
        {
            ("owned", "no_match")
        } else {
            ("owned", "spec_preload_unavailable")
        };

        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Increment,
            INTERNED_MMAP_SPEC_DECODE_COUNT_METRIC.to_string(),
            1.0,
            Some(HashMap::from([
                ("source".to_string(), source.to_string()),
                ("reason".to_string(), reason.to_string()),
                ("sdk_key".to_string(), self.loggable_sdk_key.clone()),
            ])),
        ));
    }

    fn ops_stats_log_no_update(
        &self,
        source: SpecsSource,
        source_api: Option<String>,
        response_type: ConfigResponseType,
    ) {
        if !self.internal_observability_enabled {
            return;
        }

        log_d!(TAG, "No Updates");
        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Increment,
            "config_no_update".to_string(),
            1.0,
            Some(HashMap::from([
                ("source".to_string(), source.to_string()),
                ("source_api".to_string(), source_api.unwrap_or_default()),
                (
                    RESPONSE_TYPE_TAG.to_string(),
                    response_type.as_str().to_string(),
                ),
            ])),
        ));
    }

    fn ops_stats_log_proto_update(&self, outcome: &str) {
        self.ops_stats_log_proto_count(CONFIG_PROTO_UPDATE_COUNT_METRIC, outcome);
    }

    fn ops_stats_log_proto_count(&self, metric: &str, outcome: &str) {
        if !self.internal_observability_enabled {
            return;
        }

        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Increment,
            metric.to_string(),
            1.0,
            Some(HashMap::from([(
                CONFIG_PROTO_UPDATE_OUTCOME_TAG.to_string(),
                outcome.to_string(),
            )])),
        ));
    }

    fn ops_stats_log_proto_update_latency(&self, outcome: &str, duration_ms: f64) {
        if !self.internal_observability_enabled {
            return;
        }

        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Dist,
            CONFIG_PROTO_UPDATE_LATENCY_METRIC.to_string(),
            duration_ms,
            Some(HashMap::from([(
                CONFIG_PROTO_UPDATE_OUTCOME_TAG.to_string(),
                outcome.to_string(),
            )])),
        ));
    }

    fn ops_stats_log_config_propagation_diff(
        &self,
        applied: &ApplyResult,
        response_format: SpecsFormat,
        response_type: ConfigResponseType,
    ) {
        if !self.internal_observability_enabled {
            return;
        }

        let notification = &applied.notification;
        let source = &notification.source;
        let lcut = notification.values.time;
        let prev_lcut = applied.prev_lcut;
        log_d!(TAG, "Updated ({:?})", source);

        if matches!(
            applied.prev_source,
            SpecsSource::Uninitialized | SpecsSource::Loading
        ) {
            return;
        }

        let cursor_changed = lcut > prev_lcut
            || (lcut == prev_lcut && notification.values.checksum != applied.prev_checksum);
        if !cursor_changed {
            return;
        }

        let delay = (Utc::now().timestamp_millis() as u64).saturating_sub(lcut);

        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Dist,
            "config_propagation_diff".to_string(),
            delay as f64,
            Some(HashMap::from([
                ("source".to_string(), source.to_string()),
                ("lcut".to_string(), lcut.to_string()),
                ("prev_lcut".to_string(), prev_lcut.to_string()),
                (
                    "source_api".to_string(),
                    notification.source_api.clone().unwrap_or_default(),
                ),
                ("sdk_key".to_string(), self.loggable_sdk_key.clone()),
                (
                    "response_format".to_string(),
                    Into::<&str>::into(&response_format).to_string(),
                ),
                (
                    RESPONSE_TYPE_TAG.to_string(),
                    response_type.as_str().to_string(),
                ),
            ])),
        ));
    }
}

// -------------------------------------------------------------------------------------------- [Impl SpecsUpdateListener]

#[async_trait]
impl SpecsUpdateListener for SpecStore {
    fn supports_bodyless_no_update(&self) -> bool {
        true
    }

    fn did_receive_specs_update(&self, update: SpecsUpdate) -> Result<(), StatsigErr> {
        self.set_values(update)
    }

    async fn did_receive_specs_update_async(
        &self,
        update: SpecsUpdate,
        hydration: Option<SpecsUpdateHydration>,
    ) -> Result<(), StatsigErr> {
        self.output_policy
            .scope(async {
                let Some(hydration) = hydration else {
                    return self.set_values(update);
                };

                self.set_values_with_hydration(update, &hydration, None)
                    .await
            })
            .await
    }

    fn did_advance_specs_cursor(&self, update: SpecsCursorUpdate) -> Result<(), StatsigErr> {
        let _output_scope = self.output_policy.enter();
        let Some(_update_guard) = self.try_lock_for_update("did_advance_specs_cursor") else {
            return Err(StatsigErr::LockFailure(
                "Failed to acquire spec store update lock for cursor update".to_string(),
            ));
        };

        let data = self.load_data();
        if data.checksum() != Some(update.checksum.as_str()) || update.lcut <= data.lcut() {
            return Ok(());
        }

        self.specs_cursor_update_apply(
            update.lcut,
            update.checksum,
            data.field_checksums,
            update.source,
            update.source_api,
        );
        Ok(())
    }

    fn needs_blob_hydration_repair(&self) -> bool {
        self.load_data().partial_hydration().is_some()
    }

    fn get_current_specs_info(&self) -> SpecsInfo {
        let data = self.load_data();
        data.specs_info(data.lcut(), data.checksum())
    }

    fn get_published_specs_info(&self) -> SpecsInfo {
        let data = self.load_data();
        data.specs_info(data.sync_cursor.lcut, data.sync_cursor.checksum.as_deref())
    }
}

// -------------------------------------------------------------------------------------------- [Impl IdListsUpdateListener]

impl IdListsUpdateListener for SpecStore {
    fn get_current_id_list_metadata(
        &self,
    ) -> HashMap<String, crate::id_lists_adapter::IdListMetadata> {
        let data = self.load_data();
        data.id_lists
            .iter()
            .map(|(key, list)| (key.clone(), list.metadata.clone()))
            .collect()
    }

    fn did_receive_id_list_updates(&self, updates: HashMap<String, IdListUpdate>) {
        self.did_receive_id_list_updates_with_propagation(updates, HashMap::new());
    }

    fn did_receive_id_list_updates_with_propagation(
        &self,
        updates: HashMap<String, IdListUpdate>,
        propagation: HashMap<String, IdListPropagationUpdate>,
    ) {
        if let Err(err) = self.try_receive_id_list_updates_with_propagation(updates, propagation) {
            let _scope = self.output_policy.enter();
            log_w!(TAG, "ID-list update was not published: {}", err);
        }
    }

    fn did_receive_partial_id_list_updates_with_propagation(
        &self,
        updates: HashMap<String, IdListUpdate>,
        propagation: HashMap<String, IdListPropagationUpdate>,
    ) {
        if let Err(err) =
            self.apply_id_list_updates(updates, propagation, IdListPublicationMode::Merge, 1)
        {
            let _scope = self.output_policy.enter();
            log_w!(TAG, "Partial ID-list update was not published: {}", err);
        }
    }

    fn try_receive_partial_id_list_updates_with_propagation(
        &self,
        updates: HashMap<String, IdListUpdate>,
        propagation: HashMap<String, IdListPropagationUpdate>,
    ) -> Result<(), StatsigErr> {
        let _output_scope = self.output_policy.enter();
        // Polling keeps the legacy skipped-update behavior. An on-demand load
        // must report the actual commit result, including a hash lock timeout.
        self.stage_id_list_updates(updates, None, propagation, IdListPublicationMode::Merge, 1)
    }

    fn try_receive_id_list_updates_with_propagation(
        &self,
        updates: HashMap<String, IdListUpdate>,
        propagation: HashMap<String, IdListPropagationUpdate>,
    ) -> Result<(), StatsigErr> {
        self.apply_id_list_updates(updates, propagation, IdListPublicationMode::Replace, 1)
    }

    fn try_receive_incomplete_id_list_refresh(
        &self,
        updates: HashMap<String, IdListUpdate>,
        propagation: HashMap<String, IdListPropagationUpdate>,
    ) -> Result<(), StatsigErr> {
        self.apply_id_list_updates(
            updates,
            propagation,
            IdListPublicationMode::IncompleteRefresh,
            1,
        )
    }

    fn uses_parallel_id_list_init(&self) -> bool {
        self.id_list_init_build_concurrency > 1
    }

    fn try_receive_eager_id_list_updates(
        &self,
        updates: HashMap<String, IdListUpdate>,
        propagation: HashMap<String, IdListPropagationUpdate>,
        incomplete: bool,
        successful_downloads: u64,
    ) -> Result<(), StatsigErr> {
        let workers = self.eager_id_list_workers(successful_downloads);
        let mode = if incomplete {
            IdListPublicationMode::IncompleteRefresh
        } else {
            IdListPublicationMode::Replace
        };
        self.apply_id_list_updates(updates, propagation, mode, workers)
    }

    fn supports_id_list_snapshot_updates(&self) -> bool {
        self.id_list_encoding == IdListEncoding::EliasFano
    }

    fn try_receive_id_list_snapshot_updates(
        &self,
        updates: HashMap<String, IdListUpdate>,
        bases: HashMap<String, IdListUpdateBase>,
        propagation: HashMap<String, IdListPropagationUpdate>,
        mode: IdListPublicationMode,
        eager_downloads: Option<u64>,
    ) -> Result<(), StatsigErr> {
        if !self.supports_id_list_snapshot_updates() {
            return Err(StatsigErr::InvalidOperation(
                "private Elias-Fano is disabled".into(),
            ));
        }
        let _output_scope = self.output_policy.enter();
        self.stage_id_list_updates(
            updates,
            Some(bases),
            propagation,
            mode,
            eager_downloads.map_or(1, |n| self.eager_id_list_workers(n)),
        )
    }

    fn requires_blocking_id_list_publication(&self) -> bool {
        self.id_list_encoding == IdListEncoding::EliasFano
    }

    fn supports_id_list_snapshots(&self) -> bool {
        true
    }

    fn did_receive_id_list_snapshot(
        &self,
        lists: HashMap<String, IdList>,
        propagation: HashMap<String, IdListPropagationUpdate>,
    ) -> Result<(), StatsigErr> {
        let _output_scope = self.output_policy.enter();
        self.commit_id_lists(
            None,
            Arc::new(lists),
            propagation,
            "shared_mmap",
            IdListPublicationMode::Replace,
            LOCK_TIMEOUT,
        )
    }
}

impl SpecStore {
    fn eager_id_list_workers(&self, successful_downloads: u64) -> usize {
        self.id_list_init_build_concurrency
            .min(successful_downloads) as usize
    }

    pub(crate) fn publish_prepared_id_lists(
        &self,
        batch: IdListUpdateBatch,
        eager_downloads: Option<u64>,
    ) -> Result<(), StatsigErr> {
        let concurrency = eager_downloads.map_or(1, |n| self.eager_id_list_workers(n));
        if batch.expected.is_none() && batch.mode != IdListPublicationMode::Merge {
            return self.apply_id_list_updates(
                batch.updates,
                batch.propagation,
                batch.mode,
                concurrency,
            );
        }
        let _output_scope = self.output_policy.enter();
        self.stage_id_list_updates(
            batch.updates,
            batch.expected,
            batch.propagation,
            batch.mode,
            concurrency,
        )
    }

    fn apply_id_list_updates(
        &self,
        updates: HashMap<String, impl Into<PreparedIdListUpdate> + Send>,
        propagation: HashMap<String, IdListPropagationUpdate>,
        mode: IdListPublicationMode,
        concurrency: usize,
    ) -> Result<(), StatsigErr> {
        let _output_scope = self.output_policy.enter();
        let result = self.stage_id_list_updates(updates, None, propagation, mode, concurrency);
        if self.id_list_encoding == IdListEncoding::Hash
            && matches!(result, Err(StatsigErr::LockFailure(_)))
        {
            // The legacy hash listener treats a timed-out changeset as a skipped poll.
            log_e!(TAG, "Failed to acquire ID-list update lock");
            return Ok(());
        }
        result
    }

    pub(crate) fn commit_lazy_id_list(
        &self,
        name: &str,
        expected: Option<&IdList>,
        list: IdList,
        propagation: HashMap<String, IdListPropagationUpdate>,
    ) -> Result<bool, StatsigErr> {
        let (_mutation, remaining) = self.lock_id_list_mutation()?;
        let base = Arc::clone(&self.data.load().id_lists);
        let base_is_current = match (expected, base.get(name)) {
            (None, None) => true,
            (Some(old), Some(current)) => old.same_membership(current),
            _ => false,
        };
        if !base_is_current {
            return Ok(false);
        }
        let started = id_list_load_timing::start_phase();
        let mut lists = base.as_ref().clone();
        lists.insert(name.to_owned(), list);
        id_list_load_timing::end_phase(Phase::Publication, started);
        self.commit_id_lists(
            Some(&base),
            Arc::new(lists),
            propagation,
            "Network",
            IdListPublicationMode::Merge,
            remaining,
        )?;
        Ok(true)
    }

    fn stage_id_list_updates(
        &self,
        updates: HashMap<String, impl Into<PreparedIdListUpdate> + Send>,
        bases: Option<HashMap<String, IdListUpdateBase>>,
        propagation: HashMap<String, IdListPropagationUpdate>,
        mode: IdListPublicationMode,
        concurrency: usize,
    ) -> Result<(), StatsigErr> {
        let (_mutation, remaining) = self.lock_id_list_mutation()?;
        let base = Arc::clone(&self.data.load().id_lists);
        if bases.as_ref().is_some_and(|expected| {
            (mode != IdListPublicationMode::Merge
                && base.keys().any(|name| !expected.contains_key(name)))
                || expected.iter().any(|(name, staged)| {
                    base.get(name).map(|list| &list.metadata) != staged.previous.as_ref()
                })
        }) {
            return Err(StatsigErr::InvalidOperation(
                "ID-list cursor changed during download".into(),
            ));
        }
        let started = id_list_load_timing::start_phase();
        let lists = self.updated_id_lists(&base, updates, mode, concurrency, bases);
        id_list_load_timing::end_phase(Phase::Processing, started);
        self.commit_id_lists(Some(&base), lists, propagation, "Network", mode, remaining)
    }

    fn lock_id_list_mutation(&self) -> Result<(MutexGuard<'_, ()>, Duration), StatsigErr> {
        // Serialize deltas without holding up config writers during parsing or copying.
        // Only time queued behind other writers counts against the hash listener's timeout.
        Ok(match self.id_list_encoding {
            IdListEncoding::EliasFano => {
                let started = id_list_load_timing::start_phase();
                let guard = self.id_list_mutation.lock();
                id_list_load_timing::end_phase(Phase::StoreLockWait, started);
                (guard, LOCK_TIMEOUT)
            }
            IdListEncoding::Hash => {
                let start = Instant::now();
                let started = id_list_load_timing::start_phase();
                let guard = self.id_list_mutation.try_lock_for(LOCK_TIMEOUT);
                id_list_load_timing::end_phase(Phase::StoreLockWait, started);
                let guard = guard.ok_or_else(Self::id_list_lock_timeout)?;
                (guard, LOCK_TIMEOUT.saturating_sub(start.elapsed()))
            }
        })
    }

    fn updated_id_lists(
        &self,
        base: &Arc<HashMap<String, IdList>>,
        updates: HashMap<String, impl Into<PreparedIdListUpdate> + Send>,
        mode: IdListPublicationMode,
        concurrency: usize,
        mut bases: Option<HashMap<String, IdListUpdateBase>>,
    ) -> Arc<HashMap<String, IdList>> {
        // A complete manifest removes omitted names; lazy loads merge only the
        // requested materialized lists into the currently published snapshot.
        let replace_all = mode != IdListPublicationMode::Merge;
        let mut changed = replace_all && updates.len() != base.len();
        let mut lists = if replace_all {
            HashMap::with_capacity(updates.len())
        } else {
            base.as_ref().clone()
        };
        let updates = updates.into_iter().map(|(name, update)| {
            let image = bases.as_mut().and_then(|bases| bases.remove(&name)?.list);
            (name, update.into(), image)
        });
        let build = |(name, update, image): (String, PreparedIdListUpdate, Option<Box<IdList>>)| {
            #[cfg(test)]
            if let Some(hook) = &self.before_id_list_build {
                hook();
            }
            let previous = base.get(&name);
            let list =
                self.updated_id_list(IdList::select_base(previous, image.as_deref()), update);
            let changed = previous.is_none_or(|old| !old.same_membership(&list));
            (name, list, changed)
        };
        let install = |(name, list, list_changed)| {
            changed |= list_changed;
            lists.insert(name, list);
        };

        if concurrency > 1 {
            // The calling thread participates. Helpers only build from the immutable base;
            // they never acquire store locks or wait for another Tokio blocking worker.
            let pending = parking_lot::Mutex::new(updates);
            let install = parking_lot::Mutex::new(install);
            let drain = || {
                let _scope = self.output_policy.enter();
                loop {
                    let Some(update) = pending.lock().next() else {
                        break;
                    };
                    let built = build(update);
                    install.lock()(built);
                }
            };
            std::thread::scope(|scope| {
                for _ in 1..concurrency {
                    if std::thread::Builder::new()
                        .spawn_scoped(scope, drain)
                        .is_err()
                    {
                        break; // The remaining workers can finish the batch.
                    }
                }
                drain();
            });
        } else {
            updates.map(build).for_each(install);
        }
        if !changed {
            // A metadata-only poll can carry propagation without invalidating a staged append.
            Arc::clone(base)
        } else {
            Arc::new(lists)
        }
    }

    pub(crate) fn updated_id_list(
        &self,
        previous: Option<&IdList>,
        update: PreparedIdListUpdate,
    ) -> IdList {
        IdList::build(previous, update, self.id_list_encoding)
    }

    fn id_list_lock_timeout() -> StatsigErr {
        StatsigErr::LockFailure("ID-list update lock timed out".into())
    }

    fn commit_id_lists(
        &self,
        expected: Option<&Arc<HashMap<String, IdList>>>,
        lists: Arc<HashMap<String, IdList>>,
        propagation: HashMap<String, IdListPropagationUpdate>,
        source: &str,
        mode: IdListPublicationMode,
        remaining: Duration,
    ) -> Result<(), StatsigErr> {
        let report_sizes = !self.output_policy.is_silent()
            && !expected.is_some_and(|base| Arc::ptr_eq(base, &lists))
            && self
                .observability_client
                .as_ref()
                .is_some_and(|client| client.strong_count() > 0)
            && self
                .global_configs
                .as_ref()
                .is_some_and(|configs| configs.is_id_list_access_metrics_enabled());
        // Keep observations ordered with list commits without making config
        // writers wait for propagation bookkeeping or old membership teardown.
        let deadline = Instant::now() + remaining;
        let started = id_list_load_timing::start_phase();
        let states = self.id_list_propagation.try_lock_until(deadline);
        id_list_load_timing::end_phase(Phase::StoreLockWait, started);
        let mut states = states.ok_or_else(Self::id_list_lock_timeout)?;
        let started = id_list_load_timing::start_phase();
        let guard = self.update_lock.try_lock_until(deadline);
        id_list_load_timing::end_phase(Phase::StoreLockWait, started);
        let guard = guard.ok_or_else(Self::id_list_lock_timeout)?;
        let current = self.load_data();
        if expected.is_some_and(|base| !Arc::ptr_eq(base, &current.id_lists)) {
            // A shared snapshot won the race. Replaying these bytes on it could
            // double-advance its cursor. The next poll reads the committed offset.
            return Err(StatsigErr::InvalidOperation(
                "ID-list snapshot changed during publication; refresh from the current cursor"
                    .into(),
            ));
        }
        let started = id_list_load_timing::start_phase();
        self.publish_data(SpecStoreData {
            id_lists: Arc::clone(&lists),
            ..current.as_ref().clone()
        });
        drop(guard);
        let now = Utc::now().timestamp_millis() as u64;
        if report_sizes && !Arc::ptr_eq(&current.id_lists, &lists) {
            self.ops_stats_log_id_list_sizes(&current.id_lists, &lists);
        }
        match mode {
            IdListPublicationMode::Replace => {
                states.retain(|name, _| propagation.contains_key(name))
            }
            IdListPublicationMode::IncompleteRefresh => {
                states.retain(|name, _| lists.contains_key(name))
            }
            IdListPublicationMode::Merge => {}
        }
        for (name, observation) in propagation {
            // apply_update may reject an older generation. Never attribute it to the installed file.
            let Some(list) = lists.get(&name) else {
                continue;
            };
            if list.metadata.file_id != observation.file_id
                || observation.creation_time < list.metadata.creation_time
            {
                continue;
            }
            let initialized = states.contains_key(&name) && current.id_lists.contains_key(&name);
            if let Some((lcut, prev_lcut, applied_at)) = states
                .entry(name.clone())
                .or_default()
                .apply(observation, list.metadata.size, initialized, now)
            {
                self.ops_stats.log(ObservabilityEvent::new_event(
                    MetricType::Dist,
                    "id_list_propagation_diff".to_string(),
                    applied_at.saturating_sub(lcut) as f64,
                    Some(HashMap::from([
                        ("source".to_string(), source.to_string()),
                        ("id_list_name".to_string(), name),
                        ("lcut".to_string(), lcut.to_string()),
                        ("prev_lcut".to_string(), prev_lcut.to_string()),
                        ("sdk_key".to_string(), self.loggable_sdk_key.clone()),
                    ])),
                ));
            }
        }
        id_list_load_timing::end_phase(Phase::Publication, started);
        Ok(())
    }
}

#[cfg(test)]
#[path = "__tests__/spec_store_private_id_list_tests.rs"]
mod private_id_list_tests;

#[cfg(test)]
#[path = "__tests__/spec_store_snapshot_backing_tests.rs"]
mod snapshot_backing_tests;

#[cfg(test)]
#[path = "__tests__/spec_store_internal_tests.rs"]
mod tests;
