use crate::console_capture::console_capture_handler::ConsoleCaptureHandler;
use crate::console_capture::console_capture_instances::{
    CONSOLE_CAPTURE_REGISTRY, ConsoleCaptureInstance,
};
use crate::console_capture::console_log_line_levels::StatsigLogLineLevel;
use crate::data_store_interface::{RequestPath, get_data_store_key};
use crate::evaluation::cmab_evaluator::{CMABRankedGroup, get_cmab_ranked_list};
use crate::evaluation::cmab_hydration::HydrationCmabDraws;
use crate::evaluation::country_lookup::CountryLookup;
use crate::evaluation::dynamic_value::DynamicValue;
use crate::evaluation::evaluation_data::{RuleRef, SpecView};
use crate::evaluation::evaluation_details::EvaluationDetails;
use crate::evaluation::evaluation_types::{GateEvaluation, SharedControlLayerExposure};
use crate::evaluation::evaluator::{Evaluator, Recognition, SpecType};
use crate::evaluation::evaluator_context::{EvaluatorContext, IdListResolution, MissingIdList};
use crate::evaluation::evaluator_result::{
    EvaluatorResult, result_to_dynamic_config_eval, result_to_experiment_eval,
    result_to_extra_exposure_info, result_to_gate_eval, result_to_layer_eval,
};
use crate::evaluation::lazy_config_continuation::LazyConfigContinuation;
use crate::evaluation::user_agent_parsing::first_party_ua_parser::UserAgentCache;
use crate::evaluation::user_agent_parsing::{ParsedUserAgentValue, UserAgentParser};
#[cfg(feature = "ffi-support")]
use crate::event_logging::delayed_exposure_store::DelayedExposureStore;
use crate::event_logging::event_logger::{EventLogger, ExposureTrigger};
use crate::event_logging::event_queue::queued_config_expo::EnqueueConfigExpoOp;
use crate::event_logging::event_queue::queued_experiment_expo::EnqueueExperimentExpoOp;
use crate::event_logging::event_queue::queued_expo::EnqueueExposureOp;
use crate::event_logging::event_queue::queued_gate_expo::EnqueueGateExpoOp;
use crate::event_logging::event_queue::queued_layer_param_expo::EnqueueLayerParamExpoOp;
use crate::event_logging::event_queue::queued_passthrough::EnqueuePassthroughOp;
use crate::event_logging::statsig_event_internal::StatsigEventInternal;
use crate::event_logging_adapter::EventLoggingAdapter;
use crate::event_logging_adapter::StatsigHttpEventLoggingAdapter;
use crate::gcir::gcir_formatter::GCIRFormatter;
use crate::gcir::target_app_id_utils::select_app_id_for_gcir;
use crate::hashing::HashUtil;
use crate::initialize_evaluations_response::InitializeEvaluationsResponse;
use crate::initialize_response::InitializeResponse;
use crate::initialize_v2_response::InitializeV2Response;
use crate::interned_string::InternedString;
use crate::observability::console_capture_observer::ConsoleCaptureObserver;
use crate::observability::diagnostics_observer::DiagnosticsObserver;
use crate::observability::dynamic_config_getter_timing::{
    AsyncDynamicConfigTimer, DynamicConfigGetterTiming,
};
use crate::observability::observability_client_adapter::{MetricType, ObservabilityEvent};
use crate::observability::ops_stats::{OPS_STATS, OpsStatsForInstance};
use crate::observability::sdk_errors_observer::{ErrorBoundaryEvent, SDKErrorsObserver};
use crate::output_logger::{initialize_output_logger, shutdown_output_logger};
use crate::persistent_storage::persistent_values_manager::PersistentValuesManager;
use crate::sdk_diagnostics::diagnostics::{ContextType, Diagnostics};
use crate::sdk_diagnostics::marker::{ActionType, KeyType, Marker};
use crate::sdk_event_emitter::{SdkEvent, SdkEventEmitter};
#[cfg(test)]
use crate::snapshot_evaluation_session::SnapshotEvaluationSession;
use crate::spec_store::{MmapSpecs, SpecStore, SpecStoreData};
use crate::specs_adapter::remote_config_value_hydrator::init_failures;
use crate::specs_adapter::{StatsigCustomizedSpecsAdapter, StatsigHttpSpecsAdapter};
use crate::specs_response::{param_store_types::Parameter, spec_types::SpecsResponseFull};
use crate::statsig_err::StatsigErr;
use crate::statsig_metadata::StatsigMetadata;
use crate::statsig_options::StatsigOptions;
use crate::statsig_runtime::StatsigRuntime;
use crate::statsig_type_factories::{
    make_dynamic_config, make_experiment, make_feature_gate, make_layer,
};
use crate::statsig_types::{DynamicConfig, Experiment, FeatureGate, Layer, ParameterStore};
use crate::user::StatsigUserInternal;
use crate::utils::get_loggable_sdk_key;
use crate::{
    ClientInitResponseOptions, FailureDetails, GCIRResponseFormat, IdListsAdapter,
    InitializeDetails, OpsStatsEventObserver, OverrideAdapter, PreparedUser, SpecsAdapter,
    SpecsSource, StatsigLocalOverrideAdapter, StatsigUser, dyn_value, log_d, log_e, log_w,
};
use crate::{
    log_error_to_statsig_and_console,
    statsig_core_api_options::{
        DynamicConfigEvaluationOptions, ExperimentEvaluationOptions, FeatureGateEvaluationOptions,
        LayerEvaluationOptions, ParameterStoreEvaluationOptions,
    },
};
use chrono::Utc;
use futures::{
    FutureExt,
    future::{BoxFuture, Shared},
};
use local_id_lists::{
    LazyIdListLoadOutcome, LazyIdListLoadStatus, LocalIdLists, mark_partial_id_list_evaluation,
};
use parking_lot::Mutex;
use serde::Serialize;
use serde::de::DeserializeOwned;
use serde_json::Value;
use serde_json::json;
use std::borrow::Cow;
use std::collections::HashMap;
use std::sync::{Arc, OnceLock};
use std::time::{Duration, Instant};

#[cfg(feature = "ffi-support")]
mod raw_evaluation;
#[cfg(feature = "ffi-support")]
mod saved_experiment_exposure;

#[cfg(test)]
#[path = "__tests__/state_read_initialization_tests.rs"]
mod state_read_initialization_tests;
use tokio::try_join;

const TAG: &str = stringify!(Statsig);

mod client_init;
mod dynamic_configs;
mod evaluation;
mod event_logging;
mod experiments;
mod feature_gates;
mod layers;
mod lifecycle;
mod overrides;
mod parameter_store;

pub(crate) use dynamic_configs::LAZY_DYNAMIC_CONFIG_SYNC_TIMEOUT;

#[cfg(feature = "ffi-support")]
use dynamic_configs::DynamicConfigEvaluationOutcome;
#[cfg(test)]
use dynamic_configs::DynamicConfigEvaluationState;
use lifecycle::SpecsAdapterHandle;

mod local_id_lists;
mod remote_id_list_metrics;
mod remote_id_list_revisions;
pub(crate) mod remote_id_lists;

type BackgroundTaskStartup = Shared<BoxFuture<'static, bool>>;

pub struct Statsig {
    remote_id_list_resolver: Option<Arc<remote_id_lists::RemoteIdListResolver>>,
    output_policy: crate::output_policy::OutputPolicy,
    reuse_default_only_layer_values: bool,
    dynamic_config_getter_timing: DynamicConfigGetterTiming,
    native_layer_values: bool,
    skip_pure_failed_rule_conditions: bool,
    stop_after_rule_failure: bool,
    runtime_stop_after_rule_failure: bool,
    pub(crate) user_agent_cache: OnceLock<UserAgentCache>,
    pub statsig_runtime: Arc<StatsigRuntime>,
    pub options: Arc<StatsigOptions>,
    pub event_emitter: Arc<SdkEventEmitter>,

    sdk_key: String,
    event_logger: Arc<EventLogger>,
    #[cfg(feature = "ffi-support")]
    delayed_exposure_store: Arc<DelayedExposureStore>,
    specs_adapter: SpecsAdapterHandle,
    event_logging_adapter: Arc<dyn EventLoggingAdapter>,
    id_lists_adapter: LocalIdLists,
    lazy_id_list_load_timeout: Duration,
    override_adapter: Option<Arc<dyn OverrideAdapter>>,
    spec_store: Arc<SpecStore>,
    hashing: Arc<HashUtil>,
    statsig_environment: Option<HashMap<String, DynamicValue>>,
    fallback_environment: Mutex<Option<HashMap<String, DynamicValue>>>,
    ops_stats: Arc<OpsStatsForInstance>,
    console_capture: Arc<ConsoleCaptureInstance>,
    error_observer: Arc<dyn OpsStatsEventObserver>,
    diagnostics_observer: Arc<dyn OpsStatsEventObserver>,
    console_capture_observer: Arc<dyn OpsStatsEventObserver>,
    background_tasks: OnceLock<BackgroundTaskStartup>,
    persistent_values_manager: Option<Arc<PersistentValuesManager>>,
    initialize_details: Mutex<InitializeDetails>,
}

pub struct StatsigContext {
    pub sdk_key: String,
    pub options: Arc<StatsigOptions>,
    pub local_override_adapter: Option<Arc<dyn OverrideAdapter>>,
    pub error_observer: Arc<dyn OpsStatsEventObserver>,
    pub diagnostics_observer: Arc<dyn OpsStatsEventObserver>,
    pub console_capture_observer: Arc<dyn OpsStatsEventObserver>,
    pub spec_store: Arc<SpecStore>,
    pub console_capture: Arc<ConsoleCaptureInstance>,
}

impl Statsig {
    /// Returns the current diagnostic config-spec snapshot without cloning it.
    /// Lazy configs may remain unresolved; check
    /// [`SpecPointer::has_pending_lazy_values`](crate::specs_response::specs_hash_map::SpecPointer::has_pending_lazy_values).
    /// Use the evaluation APIs to retrieve config values. Snapshot serialization fails
    /// while lazy configs are pending, so unresolved references cannot be exported as values.
    #[doc(hidden)]
    pub fn specs_snapshot(&self) -> Arc<SpecsResponseFull> {
        let _output_scope = self.output_policy.enter();
        Arc::clone(&self.spec_store.load_data().snapshot)
    }

    /// Serialize the installed values for replay. Incomplete snapshots cannot be exported.
    #[cfg(feature = "ffi-support")]
    #[doc(hidden)]
    pub fn specs_snapshot_json(&self) -> Option<String> {
        let _output_scope = self.output_policy.enter();
        let data = self.spec_store.load_data();
        if data.snapshot.time == 0 {
            return None;
        }
        data.snapshot_json()
    }

    #[cfg(test)]
    pub(crate) fn snapshot_evaluation_session(&self) -> SnapshotEvaluationSession<'_> {
        self.snapshot_evaluation_session_with_data(self.snapshot_evaluation_data())
    }

    #[cfg(test)]
    pub(crate) fn snapshot_evaluation_data(&self) -> Arc<SpecStoreData> {
        self.spec_store.load_data()
    }

    #[cfg(test)]
    pub(crate) fn snapshot_evaluation_session_with_data(
        &self,
        data: Arc<SpecStoreData>,
    ) -> SnapshotEvaluationSession<'_> {
        SnapshotEvaluationSession::new_with_statsig(
            data,
            self.hashing.as_ref(),
            self.should_user_third_party_parser(),
            Some(self),
            self.override_adapter.as_ref(),
        )
    }

    pub fn get_feature_gate_list(&self) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .unperformant_keys_entity_filter("feature_gates", "feature_gate")
    }

    pub fn get_dynamic_config_list(&self) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .unperformant_keys_entity_filter("dynamic_configs", "dynamic_config")
    }

    pub fn get_experiment_list(&self) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .unperformant_keys_entity_filter("dynamic_configs", "experiment")
    }

    pub fn get_autotune_list(&self) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .unperformant_keys_entity_filter("dynamic_configs", "autotune")
    }

    pub fn get_parameter_store_list(&self) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .unperformant_keys_entity_filter("param_stores", "*")
    }

    pub fn get_layer_list(&self) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .unperformant_keys_entity_filter("layer_configs", "*")
    }

    pub fn __get_parsed_user_agent_value(
        &self,
        user: &StatsigUser,
    ) -> Option<ParsedUserAgentValue> {
        let _output_scope = self.output_policy.enter();
        UserAgentParser::get_parsed_user_agent_value_for_user(user, &self.options)
    }
}

impl Statsig {
    pub(crate) fn uses_snapshot_default_environment(&self) -> bool {
        self.has_mmap_bootstrap() && self.statsig_environment.is_none()
    }

    pub(crate) fn get_from_statsig_env(
        &self,
        key: &str,
        snapshot: Option<&SpecsResponseFull>,
    ) -> Option<DynamicValue> {
        if let Some(snapshot) = snapshot.filter(|_| self.uses_snapshot_default_environment()) {
            return match key {
                "tier" => snapshot
                    .default_environment
                    .as_deref()
                    .map(DynamicValue::from),
                _ => None,
            };
        }
        self.use_statsig_env(|env| env?.get(key).cloned())
    }

    pub(crate) fn get_value_from_global_custom_fields(&self, key: &str) -> Option<&DynamicValue> {
        if let Some(env) = &self.options.global_custom_fields {
            return env.get(key);
        }

        None
    }

    pub(crate) fn use_global_custom_fields<T>(
        &self,
        f: impl FnOnce(Option<&HashMap<String, DynamicValue>>) -> T,
    ) -> T {
        f(self.options.global_custom_fields.as_ref())
    }

    pub(crate) fn use_statsig_env<T>(
        &self,
        f: impl FnOnce(Option<&HashMap<String, DynamicValue>>) -> T,
    ) -> T {
        if let Some(env) = &self.statsig_environment {
            return f(Some(env));
        }

        if self.has_mmap_bootstrap() {
            return self.spec_store.use_snapshot_default_environment(f);
        }

        if let Some(fallback_env) = self
            .fallback_environment
            .try_lock_for(Duration::from_secs(5))
        {
            if let Some(env) = &*fallback_env {
                return f(Some(env));
            }
        }

        f(None)
    }
}

impl Statsig {
    fn internalize_user<'s, 'u>(&'s self, user: &'u StatsigUser) -> StatsigUserInternal<'s, 'u> {
        StatsigUserInternal::new(user, Some(self))
    }

    fn set_default_environment_from_server(&self) {
        let data = self.spec_store.load_data();

        if let Some(default_env) = data.snapshot.default_environment.as_ref() {
            let env_map = HashMap::from([("tier".to_string(), dyn_value!(default_env.as_str()))]);

            match self
                .fallback_environment
                .try_lock_for(Duration::from_secs(5))
            {
                Some(mut fallback_env) => {
                    *fallback_env = Some(env_map);
                }
                None => {
                    log_e!(TAG, "Failed to lock fallback_environment");
                }
            }
        }
    }

    fn should_user_third_party_parser(&self) -> bool {
        self.options.use_third_party_ua_parser.unwrap_or(false)
    }
}

#[cfg(test)]
#[path = "__tests__/default_layer_value_reuse_tests.rs"]
mod default_layer_value_reuse_tests;
#[cfg(all(test, feature = "ffi-support"))]
#[path = "__tests__/typed_config_tests.rs"]
mod typed_config_tests;

#[cfg(test)]
#[path = "__tests__/statsig_tests.rs"]
mod tests;

#[cfg(test)]
#[path = "statsig/lazy_dynamic_config_evaluation_tests.rs"]
mod lazy_dynamic_config_evaluation_tests;

#[cfg(test)]
#[path = "__tests__/lazy_id_list_timing_tests.rs"]
mod lazy_id_list_timing_tests;
