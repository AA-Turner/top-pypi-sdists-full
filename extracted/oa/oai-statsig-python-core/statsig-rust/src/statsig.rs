use crate::console_capture::console_capture_handler::ConsoleCaptureHandler;
use crate::console_capture::console_capture_instances::{
    CONSOLE_CAPTURE_REGISTRY, ConsoleCaptureInstance,
};
use crate::console_capture::console_log_line_levels::StatsigLogLineLevel;
use crate::data_store_interface::{RequestPath, get_data_store_key};
use crate::evaluation::cmab_evaluator::{CMABRankedGroup, get_cmab_ranked_list};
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

const MAX_LAZY_DYNAMIC_CONFIG_RESOLUTION_ATTEMPTS: usize = 16;

#[derive(Default)]
struct DynamicConfigEvaluationState {
    required_targets: Vec<InternedString>,
    local_wait: local_id_lists::LocalIdListWait,
    remote_answers: remote_id_lists::RemoteIdListAnswers,
}

struct DynamicConfigEvaluationOutcome {
    details: EvaluationDetails,
    evaluation: Option<EvaluatorResult>,
    // Retain the snapshot until the returnable has been consumed by the caller.
    data: Arc<SpecStoreData>,
}

const ERROR_SDK_KEY: &str = "__STATSIG_ERROR_SDK_KEY__";
const INIT_IP_TAG: &str = "INIT_COUNTRY_LOOKUP";
const INIT_UA_TAG: &str = "INIT_UA";
lazy_static::lazy_static! {
    static ref SHARED_INSTANCE: Mutex<Option<Arc<Statsig>>> = Mutex::new(None);
}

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

impl Drop for Statsig {
    fn drop(&mut self) {
        if let Some(client) = &self.remote_id_list_resolver {
            client.shutdown();
        }
        self.spec_store.close_config_updates();
        let _output_scope = self.output_policy.enter();
        #[cfg(feature = "ffi-support")]
        self.delayed_exposure_store.clear();

        self.event_logger.force_shutdown();

        self.id_lists_adapter.force_shutdown();

        if let SpecsAdapterHandle::DefaultHttp(adapter) = &self.specs_adapter {
            adapter.force_shutdown();
        }

        shutdown_output_logger();

        log_d!(TAG, "Statsig instance dropped");
    }
}

impl Statsig {
    /// Construct an SDK, attaching a compatible V3 snapshot if
    /// [`MmapSpecs::preload_keys`] registered one for this key.
    ///
    /// In a prefork server, construct the SDK in the child. Call
    /// [`Self::initialize`] whether or not the SDK attached a snapshot.
    pub fn new(sdk_key: &str, options: Option<Arc<StatsigOptions>>) -> Self {
        let instance = Self::new_unattached(sdk_key, options);
        if let Some(specs) = instance.spec_store.worker_bootstrap_specs() {
            instance.attach_mmap_specs(Some(specs), None);
        }
        instance
    }

    fn new_unattached(sdk_key: &str, options: Option<Arc<StatsigOptions>>) -> Self {
        let output_policy = crate::output_policy::OutputPolicy::from_options(options.as_deref());
        let _output_scope = output_policy.enter();
        let options = options.map(|o| o.validate_and_fix()).unwrap_or_default();
        // Lazy ID-list loads are awaited from synchronous evaluation APIs. Keep
        // that work on an SDK-owned runtime so a caller already running inside
        // Tokio cannot deadlock its own executor while waiting.
        let statsig_runtime = StatsigRuntime::get_runtime_with_options_and_owned_preference(
            options.sdk_runtime_thread_count,
            options.runtime_thread_start_callback.clone(),
            options.lazy_load_id_lists == Some(true),
        );

        initialize_output_logger(
            &options.output_log_level,
            options.output_logger_provider.clone(),
        );

        let hashing = Arc::new(HashUtil::new());
        let sdk_instance_id = options.get_sdk_instance_id(sdk_key).to_string();
        let _ops_stats_instance_scope = OPS_STATS.enter_instance_scope(&sdk_instance_id, None);
        // Keep the existing console-capture bus alive until its registry instance owns it.
        let console_capture_ops_stats = OPS_STATS.get_for_instance(&sdk_instance_id);

        let data_store_key =
            get_data_store_key(RequestPath::RulesetsV2, sdk_key, &hashing, &options);

        let specs_adapter = initialize_specs_adapter(sdk_key, &data_store_key, &options);
        let event_logging_adapter = initialize_event_logging_adapter(sdk_key, &options);
        let override_adapter = match options.override_adapter.as_ref() {
            Some(adapter) => Some(Arc::clone(adapter)),
            None => Some(Arc::new(StatsigLocalOverrideAdapter::new()) as Arc<dyn OverrideAdapter>),
        };

        let event_logger =
            EventLogger::new(sdk_key, &options, &event_logging_adapter, &statsig_runtime);

        let diagnostics = Arc::new(Diagnostics::new(
            event_logger.clone(),
            sdk_instance_id.as_str(),
        ));
        let diagnostics_observer: Arc<dyn OpsStatsEventObserver> =
            Arc::new(DiagnosticsObserver::new(diagnostics));
        let error_observer: Arc<dyn OpsStatsEventObserver> =
            Arc::new(SDKErrorsObserver::new(sdk_key, &options));
        let console_capture = Arc::new(ConsoleCaptureHandler::new(event_logger.clone()));
        let console_capture_observer: Arc<dyn OpsStatsEventObserver> =
            Arc::new(ConsoleCaptureObserver::new(console_capture));

        let ops_stats = setup_ops_stats(
            sdk_instance_id.as_str(),
            statsig_runtime.clone(),
            &error_observer,
            &diagnostics_observer,
            &console_capture_observer,
            &console_capture_ops_stats,
            &options,
        );

        let event_emitter = Arc::new(SdkEventEmitter::with_output_policy(output_policy));

        let spec_store = Arc::new(SpecStore::new(
            sdk_key,
            data_store_key,
            statsig_runtime.clone(),
            event_emitter.clone(),
            Some(&options),
        ));

        spec_store.bind_lazy_refresh_store();

        let (id_lists_adapter, remote_id_list_resolver) = LocalIdLists::initialize(
            sdk_key,
            &options,
            specs_adapter.clone_adapter().as_ref(),
            &spec_store,
            &statsig_runtime,
            &ops_stats,
        );

        let environment = options
            .environment
            .as_ref()
            .map(|env| HashMap::from([("tier".into(), dyn_value!(env.as_str()))]));

        let persistent_values_manager = options.persistent_storage.clone().map(|storage| {
            Arc::new(PersistentValuesManager {
                persistent_storage: storage,
            })
        });

        StatsigMetadata::update_service_name(options.service_name.clone());

        let console_capture =
            CONSOLE_CAPTURE_REGISTRY.get_for_instance(sdk_key, &options, &environment);

        Statsig {
            remote_id_list_resolver,
            output_policy,
            dynamic_config_getter_timing: DynamicConfigGetterTiming::from_options(&options),
            sdk_key: sdk_key.to_string(),
            user_agent_cache: OnceLock::new(),
            reuse_default_only_layer_values: options
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains("reuse_default_only_layer_values")),
            native_layer_values: options
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains("native_layer_values")),
            skip_pure_failed_rule_conditions: options
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains("skip_pure_failed_rule_conditions")),
            stop_after_rule_failure: options
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains("stop_after_rule_failure")),
            options,
            hashing,
            statsig_environment: environment,
            fallback_environment: Mutex::new(None),
            override_adapter,
            spec_store,
            specs_adapter,
            event_logging_adapter,
            event_logger,
            #[cfg(feature = "ffi-support")]
            delayed_exposure_store: Arc::new(DelayedExposureStore::new(ops_stats.clone())),
            id_lists_adapter,
            statsig_runtime,
            ops_stats,
            console_capture,
            error_observer,
            diagnostics_observer,
            console_capture_observer,
            background_tasks: OnceLock::new(),
            persistent_values_manager,
            initialize_details: Mutex::new(InitializeDetails::default()),
            event_emitter,
        }
    }

    /// Attach the registered snapshot or open a V3 archive of any age from disk.
    /// The archive supplies specs immediately. For eager ID-list rules, wait until
    /// `initialize_with_details` reports `is_id_list_ready == Some(true)`.
    /// Reading is enabled only by `STATSIG_ENABLE_MMAP_SPECS=1`. Missing,
    /// unreadable, or incompatible publications fall back to ordinary initialization.
    pub fn new_from_mmap(sdk_key: &str, options: Option<Arc<StatsigOptions>>) -> Self {
        Self::new_with_mmap_specs(sdk_key, options, None)
    }

    /// Like [`Self::new_from_mmap`], with an optional worker age limit.
    /// A worker can shorten the limit set at preload but cannot extend it.
    pub fn new_with_mmap_specs(
        sdk_key: &str,
        options: Option<Arc<StatsigOptions>>,
        max_age: impl Into<Option<Duration>>,
    ) -> Self {
        let instance = Self::new_unattached(sdk_key, options);
        instance.attach_mmap_specs(instance.spec_store.preloaded_mmap_specs(), max_age.into());
        instance
    }

    /// Constructs a worker SDK from an archive indexed by [`MmapSpecs::load`].
    /// A disabled, expired, or mismatched handle falls back to ordinary initialization.
    /// Call `initialize` in each worker to start its refresh, ID list, and logging services.
    /// For eager ID-list rules, wait until `initialize_with_details` reports
    /// `is_id_list_ready == Some(true)` before serving those evaluations.
    pub fn new_with_preloaded_mmap_specs(
        sdk_key: &str,
        options: Option<Arc<StatsigOptions>>,
        specs: &MmapSpecs,
    ) -> Self {
        let instance = Self::new_unattached(sdk_key, options);
        instance.attach_mmap_specs(Some(specs), None);
        instance
    }

    #[doc(hidden)]
    pub fn has_mmap_bootstrap(&self) -> bool {
        self.spec_store.has_mmap_bootstrap()
    }

    fn attach_mmap_specs(&self, specs: Option<&MmapSpecs>, max_age: Option<Duration>) {
        let result = self.check_mmap_bootstrap().and_then(|()| {
            self.spec_store
                .attach_mmap_specs(&self.sdk_key, specs, max_age)
        });
        let _scope = self.output_policy.enter();
        if let Err(reason) = result {
            crate::log_i!(
                TAG,
                "V3 mmap bootstrap skipped pid={} reason={reason}",
                std::process::id()
            );
        } else {
            crate::log_i!(
                TAG,
                "event=mmap_bootstrap attached=true pid={}",
                std::process::id()
            );
        }
    }

    fn check_mmap_bootstrap(&self) -> Result<(), &'static str> {
        if !MmapSpecs::enabled() {
            return Err("reads_disabled");
        }
        if self.options.disable_disk_access == Some(true) {
            return Err("disk_access_disabled");
        }
        if matches!(self.specs_adapter, SpecsAdapterHandle::Provided(_)) {
            // A supplied adapter owns its transport, even when SDK networking is disabled.
            return Ok(());
        }
        if self.options.disable_network == Some(true) {
            return Err("network_disabled");
        }
        StatsigCustomizedSpecsAdapter::check_mmap_bootstrap(&self.options)
    }

    /// Start background services and wait for the initial specs check.
    /// Workers with a preloaded evaluator still check for updates.
    ///
    /// For eager ID-list loading, check `is_id_list_ready` with
    /// [`Self::initialize_with_details`] before serving list-dependent rules.
    ///
    /// # Errors
    ///
    /// A failed first refresh is recoverable if preloaded specs are ready and
    /// background services started with specs retries scheduled. See [`Self::get_initialize_details`]
    /// for the refresh error. An overall initialization timeout still fails.
    pub async fn initialize(&self) -> Result<(), StatsigErr> {
        let details = self.initialize_with_details().await?;

        if self.recovered_initial_refresh(&details) {
            return Ok(());
        }
        if let Some(failure_details) = details.failure_details {
            Err(failure_details
                .error
                .unwrap_or(StatsigErr::InitializationError(failure_details.reason)))
        } else {
            Ok(())
        }
    }

    /// Initializes the Statsig client and returns detailed information about the process.
    ///
    /// [`InitializeDetails::is_config_spec_ready`] reports whether a complete snapshot loaded.
    /// Independent inline and verified blob-backed configs can evaluate while this is false.
    /// A rejected update populates `failure_details`. `init_success` can be true once background tasks start.
    pub async fn initialize_with_details(&self) -> Result<InitializeDetails, StatsigErr> {
        self.output_policy
            .scope(async {
                if !self.ops_stats.remote_telemetry_disabled() {
                    self.ops_stats.add_marker(
                        Marker::new(KeyType::Overall, ActionType::Start, None),
                        Some(ContextType::Initialize),
                    );
                }

                // Listener registration must survive cancellation of initialization fetches.
                let mmap_attached = self.has_mmap_bootstrap();
                if !mmap_attached {
                    self.spec_store.set_source(SpecsSource::Loading);
                }
                self.specs_adapter.initialize(self.spec_store.clone());
                if mmap_attached {
                    self.spec_store.announce_mmap_bootstrap();
                }

                let mut background_tasks = self
                    .background_tasks
                    .get_or_init(|| {
                        Self::start_background_tasks(
                            self.statsig_runtime.clone(),
                            self.id_lists_adapter.adapter(),
                            self.specs_adapter.clone_adapter(),
                            self.ops_stats.clone(),
                        )
                        .boxed()
                        .shared()
                    })
                    .clone();
                let init_details =
                    init_failures::report_if_unready(&self.spec_store, &self.ops_stats, async {
                        if let Some(timeout_ms) = self.options.init_timeout_ms {
                            self.apply_timeout_to_init(timeout_ms, background_tasks)
                                .await
                        } else {
                            self.initialize_impl_with_details(&mut background_tasks)
                                .await
                        }
                    })
                    .await;
                self.log_init_details(&init_details);
                if let Ok(details) = &init_details {
                    match self.initialize_details.try_lock_for(Duration::from_secs(5)) {
                        Some(mut curr_init_details) => {
                            *curr_init_details = details.clone();
                        }
                        None => {
                            log_e!(TAG, "Failed to lock initialize_details");
                        }
                    }
                }
                init_details
            })
            .await
    }

    pub fn get_initialize_details(&self) -> InitializeDetails {
        let _output_scope = self.output_policy.enter();
        match self.initialize_details.try_lock_for(Duration::from_secs(5)) {
            Some(details) => details.clone(),
            None => InitializeDetails::from_error(
                "Failed to lock initialize_details",
                Some(StatsigErr::LockFailure(
                    "Failed to lock initialize_details".to_string(),
                )),
            ),
        }
    }

    pub fn is_initialized(&self) -> bool {
        let _output_scope = self.output_policy.enter();
        match self.initialize_details.try_lock_for(Duration::from_secs(5)) {
            Some(details) => details.init_success,
            None => false,
        }
    }

    /// Returns whether the SDK has a complete config snapshot. Services can
    /// evaluate independent inline and verified blob-backed configs while missing blobs are repaired.
    pub fn is_config_spec_ready(&self) -> bool {
        let _output_scope = self.output_policy.enter();
        let specs_info = self.spec_store.readiness_specs_info();
        matches!(specs_info.lcut, Some(lcut) if lcut != 0)
    }

    pub async fn shutdown(&self) -> Result<(), StatsigErr> {
        self.shutdown_with_timeout(Duration::from_secs(3)).await
    }

    pub async fn shutdown_with_timeout(&self, timeout: Duration) -> Result<(), StatsigErr> {
        if let Some(client) = &self.remote_id_list_resolver {
            client.shutdown();
        }
        self.spec_store.close_config_updates();
        self.output_policy.scope(async {
        log_d!(
            TAG,
            "Shutting down Statsig with timeout {}ms",
            timeout.as_millis()
        );

        let start = Instant::now();
        let shutdown_result = tokio::select! {
            () = tokio::time::sleep(timeout) => {
                log_w!(TAG, "Statsig shutdown timed out. {}", start.elapsed().as_millis());
                Err(StatsigErr::ShutdownFailure(
                    "Shutdown timed out".to_string()
                ))
            }
            sub_result = async {
                let id_list_adapter = self.id_lists_adapter.adapter();
                let id_list_shutdown: Pin<Box<_>> = if let Some(adapter) = &id_list_adapter {
                    adapter.shutdown(timeout)
                } else {
                    Box::pin(async { Ok(()) })
                };

                shutdown_output_logger();

                let specs_adapter = self.specs_adapter.clone_adapter();
                try_join!(
                    id_list_shutdown,
                    self.event_logger.shutdown(),
                    specs_adapter.shutdown(timeout, &self.statsig_runtime),
                )
            } => {
                match sub_result {
                    Ok(_) => {
                        log_d!(TAG, "All Statsig tasks shutdown successfully");
                        Ok(())
                    }
                    Err(e) => {
                        log_w!(TAG, "Error during shutdown: {:?}", e);
                        Err(e)
                    }
                }
            }
        };

        #[cfg(feature = "ffi-support")]
        self.delayed_exposure_store.clear();

        self.statsig_runtime.shutdown();
        shutdown_result
            }).await
    }

    pub fn get_context(&self) -> StatsigContext {
        let _output_scope = self.output_policy.enter();
        StatsigContext {
            sdk_key: self.sdk_key.clone(),
            options: self.options.clone(),
            local_override_adapter: self.override_adapter.clone(),
            error_observer: self.error_observer.clone(),
            diagnostics_observer: self.diagnostics_observer.clone(),
            console_capture_observer: self.console_capture_observer.clone(),
            spec_store: self.spec_store.clone(),
            console_capture: self.console_capture.clone(),
        }
    }
}

// ------------------------------------------------------------------------------- [ Shared Instance ]

impl Statsig {
    pub fn shared() -> Arc<Statsig> {
        let lock = match SHARED_INSTANCE.try_lock_for(Duration::from_secs(5)) {
            Some(lock) => lock,
            None => {
                log_e!(
                    TAG,
                    "Statsig::shared() mutex error: Failed to lock SHARED_INSTANCE"
                );
                return Arc::new(Statsig::new(ERROR_SDK_KEY, None));
            }
        };

        match lock.as_ref() {
            Some(statsig) => statsig.clone(),
            None => {
                log_e!(
                    TAG,
                    "Statsig::shared() called, but no instance has been set with Statsig::new_shared(...)"
                );
                Arc::new(Statsig::new(ERROR_SDK_KEY, None))
            }
        }
    }

    pub fn new_shared(
        sdk_key: &str,
        options: Option<Arc<StatsigOptions>>,
    ) -> Result<Arc<Statsig>, StatsigErr> {
        match SHARED_INSTANCE.try_lock_for(Duration::from_secs(5)) {
            Some(mut lock) => {
                if lock.is_some() {
                    let message = "Statsig shared instance already exists. Call Statsig::remove_shared() before creating a new instance.";
                    log_e!(TAG, "{}", message);
                    return Err(StatsigErr::SharedInstanceFailure(message.to_string()));
                }

                let statsig = Arc::new(Statsig::new(sdk_key, options));
                *lock = Some(statsig.clone());
                Ok(statsig)
            }
            None => {
                let message = "Statsig::new_shared() mutex error: Failed to lock SHARED_INSTANCE";
                log_e!(TAG, "{}", message);
                Err(StatsigErr::SharedInstanceFailure(message.to_string()))
            }
        }
    }

    pub fn remove_shared() {
        match SHARED_INSTANCE.try_lock_for(Duration::from_secs(5)) {
            Some(mut lock) => {
                *lock = None;
            }
            None => {
                log_e!(
                    TAG,
                    "Statsig::remove_shared() mutex error: Failed to lock SHARED_INSTANCE"
                );
            }
        }
    }

    pub fn has_shared_instance() -> bool {
        match SHARED_INSTANCE.try_lock_for(Duration::from_secs(5)) {
            Some(lock) => lock.is_some(),
            None => false,
        }
    }
}

// ------------------------------------------------------------------------------- [ Client Init Response ]

impl Statsig {
    pub fn get_client_init_response(&self, user: &StatsigUser) -> InitializeResponse {
        let _output_scope = self.output_policy.enter();
        self.get_client_init_response_with_options(user, &ClientInitResponseOptions::default())
    }

    pub fn get_client_init_response_with_options(
        &self,
        user: &StatsigUser,
        options: &ClientInitResponseOptions,
    ) -> InitializeResponse {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.get_client_init_response_with_options_for_internal_user(&user_internal, options)
    }

    #[doc(hidden)]
    pub fn get_client_init_response_with_options_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        options: &ClientInitResponseOptions,
    ) -> InitializeResponse {
        let _output_scope = self.output_policy.enter();
        let data = self.spec_store.load_data();
        let plan = data.gcir_evaluation_plan(&self.hashing);

        let mut context = self.create_gcir_eval_context(user_internal, &data, options);
        // Capture freshness before a concurrent lazy load can finish after its
        // config was omitted from this response.
        let response_lcut = data.bootstrap_lcut();

        match GCIRFormatter::generate_v1_format_with_plan(&mut context, options, plan) {
            Ok(mut response) => {
                if response.has_updates {
                    response.time = response_lcut;
                }
                response
            }
            Err(e) => {
                log_error_to_statsig_and_console!(
                    &self.ops_stats,
                    TAG,
                    StatsigErr::GCIRError(e.to_string())
                );
                InitializeResponse::blank(user_internal.with_snapshot(&data.snapshot))
            }
        }
    }

    pub fn get_client_init_response_as_string(&self, user: &StatsigUser) -> String {
        let _output_scope = self.output_policy.enter();
        serde_json::to_string(&self.get_client_init_response(user)).unwrap_or_default()
    }

    pub fn get_client_init_response_with_options_as_string(
        &self,
        user: &StatsigUser,
        options: &ClientInitResponseOptions,
    ) -> String {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.get_client_init_response_with_options_as_string_for_internal_user(
            &user_internal,
            options,
        )
    }

    #[doc(hidden)]
    pub fn get_client_init_response_with_options_as_string_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        options: &ClientInitResponseOptions,
    ) -> String {
        let _output_scope = self.output_policy.enter();
        let data = self.spec_store.load_data();

        let mut context = self.create_gcir_eval_context(user_internal, &data, options);
        let response_lcut = data.bootstrap_lcut();

        match options.response_format {
            Some(GCIRResponseFormat::InitializeWithSecondaryExposureMapping) => self
                .stringify_gcir_response(
                    GCIRFormatter::generate_v2_format(&mut context, options).map(|mut response| {
                        if response.has_updates {
                            response.time = response_lcut;
                        }
                        response
                    }),
                    || {
                        InitializeEvaluationsResponse::blank(
                            user_internal.with_snapshot(&data.snapshot),
                        )
                    },
                ),
            Some(GCIRResponseFormat::InitializeV2) => self.stringify_gcir_response(
                GCIRFormatter::generate_init_v2_format(&mut context, options).map(
                    |mut response| {
                        if response.has_updates {
                            response.time = response_lcut;
                        }
                        response
                    },
                ),
                || InitializeV2Response::blank(user_internal.with_snapshot(&data.snapshot)),
            ),
            _ => {
                let plan = data.gcir_evaluation_plan(&self.hashing);

                self.stringify_gcir_response(
                    GCIRFormatter::generate_v1_format_with_plan(&mut context, options, plan).map(
                        |mut response| {
                            if response.has_updates {
                                response.time = response_lcut;
                            }
                            response
                        },
                    ),
                    || InitializeResponse::blank(user_internal.with_snapshot(&data.snapshot)),
                )
            }
        }
    }
}

// ------------------------------------------------------------------------------- [ Logging ]

impl Statsig {
    pub fn log_event(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, String>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);

        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
            ),
        });
    }

    pub fn log_event_with_number(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, String>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
            ),
        });
    }

    pub fn log_event_with_typed_metadata(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.log_event_with_typed_metadata_for_internal_user(
            &user_internal,
            event_name,
            value,
            metadata,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_typed_metadata_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.log_event_with_typed_metadata_and_timestamp_for_internal_user(
            user_internal,
            event_name,
            value,
            metadata,
            None,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_typed_metadata_and_timestamp_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<String>,
        metadata: Option<HashMap<String, Value>>,
        timestamp_override: Option<u64>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event_with_typed_metadata_and_timestamp(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
                timestamp_override,
            ),
        });
    }

    pub fn log_event_with_number_and_typed_metadata(
        &self,
        user: &StatsigUser,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.log_event_with_number_and_typed_metadata_for_internal_user(
            &user_internal,
            event_name,
            value,
            metadata,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_number_and_typed_metadata_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.log_event_with_number_and_typed_metadata_and_timestamp_for_internal_user(
            user_internal,
            event_name,
            value,
            metadata,
            None,
        );
    }

    #[doc(hidden)]
    pub fn log_event_with_number_and_typed_metadata_and_timestamp_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        event_name: &str,
        value: Option<f64>,
        metadata: Option<HashMap<String, Value>>,
        timestamp_override: Option<u64>,
    ) {
        let _output_scope = self.output_policy.enter();
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event_with_typed_metadata_and_timestamp(
                user_internal.to_loggable(),
                event_name.to_string(),
                value.map(|v| json!(v)),
                metadata,
                timestamp_override,
            ),
        });
    }

    pub fn forward_log_line_event(
        &self,
        user: &StatsigUser,
        log_level: StatsigLogLineLevel,
        value: Option<String>,
        metadata: Option<HashMap<String, String>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_statsig_log_line_event(
                user_internal.to_loggable(),
                log_level,
                value,
                metadata,
                None,
            ),
        });
    }

    pub fn log_layer_param_exposure_with_layer_json(
        &self,
        layer_json: String,
        parameter_name: String,
    ) {
        let _output_scope = self.output_policy.enter();
        let layer = match serde_json::from_str::<Layer>(&layer_json) {
            Ok(layer) => layer,
            Err(e) => {
                log_error_to_statsig_and_console!(
                    self.ops_stats.clone(),
                    TAG,
                    StatsigErr::ShutdownFailure(e.to_string())
                );
                return;
            }
        };

        self.log_layer_param_exposure_with_layer(layer, parameter_name);
    }

    pub fn log_layer_param_exposure_with_layer(&self, layer: Layer, parameter_name: String) {
        let _output_scope = self.output_policy.enter();
        if layer.__disable_exposure {
            self.event_logger.increment_non_exposure_checks(&layer.name);
            return;
        }

        if layer.__shared_control_exposures.is_empty() {
            self.event_logger
                .enqueue(EnqueueLayerParamExpoOp::LayerOwned(
                    Utc::now().timestamp_millis() as u64,
                    Box::new(layer),
                    parameter_name,
                    ExposureTrigger::Auto,
                ));
            return;
        }

        let exposure_time = Utc::now().timestamp_millis() as u64;
        self.event_logger.enqueue(EnqueueLayerParamExpoOp::LayerRef(
            exposure_time,
            &layer,
            parameter_name.as_str(),
            ExposureTrigger::Auto,
        ));
        for shared_control_exposure in &layer.__shared_control_exposures {
            if shared_control_exposure
                .explicit_parameters
                .contains(parameter_name.as_str())
            {
                self.event_logger
                    .enqueue(EnqueueLayerParamExpoOp::SharedControlRef(
                        exposure_time,
                        &layer,
                        parameter_name.as_str(),
                        shared_control_exposure,
                        ExposureTrigger::Auto,
                    ));
            }
        }
    }

    pub async fn flush_events(&self) {
        self.output_policy
            .scope(async {
                let _ = self.event_logger.flush_all_pending_events().await;
            })
            .await
    }
}

// ------------------------------------------------------------------------------- [ Parameter Store ]

impl Statsig {
    pub fn get_string_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<String>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<String> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_boolean_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<bool>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<bool> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_float_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<f64>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<f64> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_integer_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<i64>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<i64> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_array_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<Vec<Value>>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<Vec<Value>> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_object_parameter_from_store(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<HashMap<String, Value>>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<HashMap<String, Value>> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_from_store(
            user,
            parameter_store_name,
            parameter_name,
            fallback,
            options,
        )
    }

    pub fn get_parameter_from_store<T: DeserializeOwned>(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
        parameter_name: &str,
        fallback: Option<T>,
        options: Option<ParameterStoreEvaluationOptions>,
    ) -> Option<T> {
        let _output_scope = self.output_policy.enter();
        let store = self.get_parameter_store_with_user_and_options(
            Some(user),
            parameter_store_name,
            options.unwrap_or_default(),
        );
        match fallback {
            Some(fallback) => Some(store.get(user, parameter_name, fallback)),
            None => store.get_opt(user, parameter_name),
        }
    }

    pub fn get_parameter_store(&self, parameter_store_name: &str) -> ParameterStore<'_> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_store_with_options(
            parameter_store_name,
            ParameterStoreEvaluationOptions::default(),
        )
    }

    pub fn get_parameter_store_for_user(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
    ) -> ParameterStore<'_> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_store_with_user_and_options(
            Some(user),
            parameter_store_name,
            ParameterStoreEvaluationOptions::default(),
        )
    }

    pub fn get_parameter_store_with_options(
        &self,
        parameter_store_name: &str,
        options: ParameterStoreEvaluationOptions,
    ) -> ParameterStore<'_> {
        let _output_scope = self.output_policy.enter();
        self.get_parameter_store_with_user_and_options(None, parameter_store_name, options)
    }

    fn get_parameter_store_with_user_and_options(
        &self,
        user: Option<&StatsigUser>,
        parameter_store_name: &str,
        options: ParameterStoreEvaluationOptions,
    ) -> ParameterStore<'_> {
        let store_name_intern = InternedString::from_str_ref(parameter_store_name);

        self.event_logger
            .increment_non_exposure_checks(parameter_store_name);

        let data = self.spec_store.load_data();

        if let Some(user) = user {
            if let Some((override_result, parameters)) =
                self.get_parameter_store_override(user, parameter_store_name)
            {
                let details = EvaluationDetails::recognized_but_overridden(
                    data.published_lcut(),
                    data.time_received_at,
                    override_result.override_reason.unwrap_or("Override"),
                    override_result.version,
                );

                return ParameterStore {
                    name: parameter_store_name.to_string(),
                    parameters,
                    details,
                    options,
                    _statsig_ref: self,
                };
            }
        }

        let stores = &data.snapshot.param_stores;
        let store = match stores {
            Some(stores) => stores.get(&store_name_intern),
            None => {
                return ParameterStore {
                    name: parameter_store_name.to_string(),
                    parameters: HashMap::new(),
                    details: data.unrecognized_details(),
                    options,
                    _statsig_ref: self,
                };
            }
        };
        match store {
            Some(store) => ParameterStore {
                name: parameter_store_name.to_string(),
                parameters: store.parameters.clone(),
                details: EvaluationDetails::recognized(
                    &data.source,
                    data.published_lcut(),
                    data.time_received_at,
                    &EvaluatorResult::default(),
                ),
                options,
                _statsig_ref: self,
            },
            None => ParameterStore {
                name: parameter_store_name.to_string(),
                parameters: HashMap::new(),
                details: data.unrecognized_details(),
                options,
                _statsig_ref: self,
            },
        }
    }

    pub(crate) fn get_parameter_store_override(
        &self,
        user: &StatsigUser,
        parameter_store_name: &str,
    ) -> Option<(EvaluatorResult, HashMap<String, Parameter>)> {
        let adapter = self.override_adapter.as_ref()?;

        let mut result = EvaluatorResult::default();
        if !adapter.get_parameter_store_override(user, parameter_store_name, &mut result) {
            return None;
        }

        let mut parameters = HashMap::new();
        if let Some(json_value) = &result.json_value {
            if let Some(map) = json_value.get_json() {
                for (param_name, param_value) in map {
                    if let Ok(parameter) = serde_json::from_value::<Parameter>(param_value) {
                        parameters.insert(param_name, parameter);
                    }
                }
            }
        }

        Some((result, parameters))
    }
}

// ------------------------------------------------------------------------------- [ User Store ]

impl Statsig {
    pub fn identify(&self, user: &StatsigUser) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.identify_internal_user(&user_internal);
    }

    #[doc(hidden)]
    pub fn identify_internal_user(&self, user_internal: &StatsigUserInternal<'_, '_>) {
        let _output_scope = self.output_policy.enter();
        self.event_logger.enqueue(EnqueuePassthroughOp {
            event: StatsigEventInternal::new_custom_event(
                user_internal.to_loggable(),
                "statsig::identify".to_string(),
                None,
                None,
            ),
        });
    }
}

// ------------------------------------------------------------------------------- [ CMAB ]

impl Statsig {
    pub fn get_cmab_ranked_groups(
        &self,
        user: &StatsigUser,
        cmab_name: &str,
    ) -> Vec<CMABRankedGroup> {
        let _output_scope = self.output_policy.enter();
        self.event_logger.increment_non_exposure_checks(cmab_name);

        let data = self.spec_store.load_data();
        let user_internal = self.internalize_user(user);
        let mut context = self.create_standard_eval_context(&user_internal, &data, true, false);
        get_cmab_ranked_list(&mut context, cmab_name)
    }

    pub fn log_cmab_exposure_for_group(
        &self,
        user: &StatsigUser,
        cmab_name: &str,
        group_id: String,
    ) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);

        let (mut experiment, _, data) =
            self.get_experiment_impl(&user_internal, cmab_name, None, None);
        let user_internal = user_internal.with_snapshot(&data.snapshot);
        experiment.rule_id = group_id;

        self.event_logger.enqueue(EnqueueExperimentExpoOp {
            exposure_time: Utc::now().timestamp_millis() as u64,
            user: &user_internal,
            experiment: &experiment,
            trigger: ExposureTrigger::Manual,
        });
    }
}

// ------------------------------------------------------------------------------- [ Override ]

impl Statsig {
    pub fn override_gate(&self, gate_name: &str, value: bool, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_gate(gate_name, value, id);
        }
    }

    pub fn override_dynamic_config(
        &self,
        config_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_dynamic_config(config_name, value, id);
        }
    }

    pub fn override_layer(
        &self,
        layer_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_layer(layer_name, value, id);
        }
    }

    pub fn override_parameter_store(
        &self,
        param_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_parameter_store(param_name, value, id);
        }
    }

    pub fn override_experiment(
        &self,
        experiment_name: &str,
        value: HashMap<String, serde_json::Value>,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_experiment(experiment_name, value, id);
        }
    }

    pub fn override_experiment_by_group_name(
        &self,
        experiment_name: &str,
        group_name: &str,
        id: Option<&str>,
    ) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.override_experiment_by_group_name(experiment_name, group_name, id);
        }
    }

    pub fn remove_gate_override(&self, gate_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_gate_override(gate_name, id);
        }
    }

    pub fn remove_dynamic_config_override(&self, config_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_dynamic_config_override(config_name, id);
        }
    }

    pub fn remove_experiment_override(&self, experiment_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_experiment_override(experiment_name, id);
        }
    }

    pub fn remove_layer_override(&self, layer_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_layer_override(layer_name, id);
        }
    }

    pub fn remove_parameter_store_override(&self, parameter_store_name: &str, id: Option<&str>) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_parameter_store_override(parameter_store_name, id);
        }
    }

    pub fn remove_all_overrides(&self) {
        let _output_scope = self.output_policy.enter();
        if let Some(adapter) = &self.override_adapter {
            adapter.remove_all_overrides();
        }
    }
}

// ------------------------------------------------------------------------------- [ Debugging ]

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

// ------------------------------------------------------------------------------- [ Feature Gate ]

impl Statsig {
    pub fn check_gate(&self, user: &StatsigUser, gate_name: &str) -> bool {
        let _output_scope = self.output_policy.enter();
        self.check_gate_with_options(user, gate_name, FeatureGateEvaluationOptions::default())
    }

    pub fn check_gate_with_options(
        &self,
        user: &StatsigUser,
        gate_name: &str,
        options: FeatureGateEvaluationOptions,
    ) -> bool {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.check_gate_with_options_for_internal_user(&user_internal, gate_name, options)
    }

    /// Checks a gate using the prepared user's shared and request attributes.
    pub fn check_gate_prepared(
        &self,
        user: &PreparedUser,
        gate_name: &str,
        options: FeatureGateEvaluationOptions,
    ) -> bool {
        let user_internal = StatsigUserInternal::from_prepared_user(user, Some(self));
        self.check_gate_with_options_for_internal_user(&user_internal, gate_name, options)
    }

    #[doc(hidden)]
    pub fn check_gate_with_options_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        gate_name: &str,
        options: FeatureGateEvaluationOptions,
    ) -> bool {
        let _output_scope = self.output_policy.enter();
        let disable_exposure_logging = options.disable_exposure_logging;
        let load = self.ensure_spec_id_lists(gate_name, &SpecType::Gate);
        let (details, evaluation, data) = self.get_gate_evaluation(
            user_internal,
            gate_name,
            Some(options.disable_exposure_logging),
            Some(load),
        );
        let user_internal = &user_internal.with_snapshot(&data.snapshot);

        let value = evaluation.as_ref().map(|e| e.value).unwrap_or_default();
        let rule_id = evaluation
            .as_ref()
            .map(|e| e.base.rule_id.clone())
            .unwrap_or_default();

        if disable_exposure_logging {
            log_d!(TAG, "Exposure logging is disabled for gate {}", gate_name);
            self.event_logger.increment_non_exposure_checks(gate_name);
        } else {
            self.event_logger.enqueue(EnqueueGateExpoOp {
                exposure_time: Utc::now().timestamp_millis() as u64,
                user: user_internal,
                queried_gate_name: gate_name,
                evaluation: evaluation.map(Cow::Owned),
                details: details.clone(),
                trigger: ExposureTrigger::Auto,
            });
        }

        self.emit_gate_evaluated(gate_name, rule_id.as_str(), value, &details.reason);

        value
    }

    pub fn get_feature_gate(&self, user: &StatsigUser, gate_name: &str) -> FeatureGate {
        let _output_scope = self.output_policy.enter();
        self.get_feature_gate_with_options(user, gate_name, FeatureGateEvaluationOptions::default())
    }

    pub fn get_feature_gate_with_options(
        &self,
        user: &StatsigUser,
        gate_name: &str,
        options: FeatureGateEvaluationOptions,
    ) -> FeatureGate {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        let disable_exposure_logging = options.disable_exposure_logging;
        let load = self.ensure_spec_id_lists(gate_name, &SpecType::Gate);
        let (details, evaluation, data) = self.get_gate_evaluation(
            &user_internal,
            gate_name,
            Some(options.disable_exposure_logging),
            Some(load),
        );
        let user_internal = user_internal.with_snapshot(&data.snapshot);

        if disable_exposure_logging {
            log_d!(TAG, "Exposure logging is disabled for gate {}", gate_name);
            self.event_logger.increment_non_exposure_checks(gate_name);
        } else {
            self.event_logger.enqueue(EnqueueGateExpoOp {
                exposure_time: Utc::now().timestamp_millis() as u64,
                user: &user_internal,
                queried_gate_name: gate_name,
                evaluation: evaluation.as_ref().map(Cow::Borrowed),
                details: details.clone(),
                trigger: ExposureTrigger::Auto,
            });
        }

        let gate = make_feature_gate(gate_name, evaluation, details);
        self.emit_gate_evaluated(gate_name, &gate.rule_id, gate.value, &gate.details.reason);
        gate
    }

    pub fn manually_log_gate_exposure(&self, user: &StatsigUser, gate_name: &str) {
        let _output_scope = self.output_policy.enter();
        let interned_gate_name = InternedString::from_str_ref(gate_name);
        let user_internal = self.internalize_user(user);
        self.manually_log_gate_exposure_for_internal_user(&user_internal, &interned_gate_name);
    }

    #[doc(hidden)]
    pub fn manually_log_gate_exposure_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        gate_name: &InternedString,
    ) {
        let _output_scope = self.output_policy.enter();
        let (details, evaluation, _, data) = self.evaluate_spec_raw::<true>(
            user_internal,
            gate_name.as_str(),
            &SpecType::Gate,
            None,
            None,
        );
        let user_internal = &user_internal.with_snapshot(&data.snapshot);

        self.event_logger.enqueue(EnqueueExposureOp::gate_exposure(
            user_internal,
            gate_name,
            ExposureTrigger::Manual,
            details,
            evaluation,
        ));
    }

    pub fn get_fields_needed_for_gate(&self, gate_name: &str) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .get_fields_used_for_entity(gate_name, SpecType::Gate)
    }
}

// ------------------------------------------------------------------------------- [ Dynamic Config ]

impl Statsig {
    pub fn get_dynamic_config(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
    ) -> DynamicConfig {
        let _output_scope = self.output_policy.enter();
        self.get_dynamic_config_with_options(
            user,
            dynamic_config_name,
            DynamicConfigEvaluationOptions::default(),
        )
    }

    pub fn get_dynamic_config_with_options(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
    ) -> DynamicConfig {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.get_dynamic_config_for_internal_user(&user_internal, dynamic_config_name, options)
    }

    /// Resolves the lazy config selected by this evaluation before returning its value.
    /// Cached values need no network request. Failure or removal returns an unavailable
    /// result with normal exposure controls; local disable preserves eager behavior.
    pub async fn get_dynamic_config_async(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
    ) -> DynamicConfig {
        self.get_dynamic_config_with_options_async(
            user,
            dynamic_config_name,
            DynamicConfigEvaluationOptions::default(),
        )
        .await
    }

    /// Scope binding task registration and failures to this client's diagnostic policy.
    /// Runtime tasks scheduled by the callback inherit the same policy.
    #[doc(hidden)]
    pub fn with_diagnostic_output_policy<T>(&self, operation: impl FnOnce() -> T) -> T {
        self.output_policy.run(operation)
    }

    /// Async dynamic config evaluation with the same exposure options as the sync getter.
    pub async fn get_dynamic_config_with_options_async(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
    ) -> DynamicConfig {
        self.output_policy
            .scope(async {
                let mut timing = self.dynamic_config_getter_timing.start(&self.ops_stats);
                let user_internal = self.internalize_user(user);
                let dynamic_config = if !self.options.lazy_dynamic_configs_enabled()
                    && self.remote_id_list_resolver.is_none()
                    && self.options.lazy_load_id_lists != Some(true)
                {
                    self.get_dynamic_config_for_internal_user(
                        &user_internal,
                        dynamic_config_name,
                        options,
                    )
                } else {
                    let outcome = self
                        .resolve_dynamic_config_evaluation(
                            &user_internal,
                            dynamic_config_name,
                            options.disable_exposure_logging,
                            true,
                            &mut timing,
                        )
                        .await;
                    let data = Arc::clone(&outcome.data);
                    let user_internal = user_internal.with_snapshot(&data.snapshot);
                    let dynamic_config =
                        Self::dynamic_config_from_outcome(dynamic_config_name, outcome);
                    self.finish_dynamic_config_evaluation(
                        &user_internal,
                        dynamic_config_name,
                        options.disable_exposure_logging,
                        dynamic_config,
                    )
                };
                if let Some(timing) = timing.as_mut() {
                    timing.set_evaluation_details(&dynamic_config.details);
                    timing.complete();
                }
                dynamic_config
            })
            .await
    }

    /// Gets a dynamic config using the prepared user's shared and request attributes.
    pub fn get_dynamic_config_prepared(
        &self,
        user: &PreparedUser,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
    ) -> DynamicConfig {
        let _output_scope = self.output_policy.enter();
        let user_internal = StatsigUserInternal::from_prepared_user(user, Some(self));
        self.get_dynamic_config_for_internal_user(&user_internal, dynamic_config_name, options)
    }

    fn get_dynamic_config_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
    ) -> DynamicConfig {
        let disable_exposure_logging = options.disable_exposure_logging;
        let load = self.ensure_spec_id_lists(dynamic_config_name, &SpecType::DynamicConfig);
        let (dynamic_config, data) = self.get_dynamic_config_impl(
            user_internal,
            dynamic_config_name,
            Some(options.disable_exposure_logging),
            Some(load),
        );
        self.finish_dynamic_config_evaluation(
            &user_internal.with_snapshot(&data.snapshot),
            dynamic_config_name,
            disable_exposure_logging,
            dynamic_config,
        )
    }

    fn finish_dynamic_config_evaluation(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        disable_exposure_logging: bool,
        dynamic_config: DynamicConfig,
    ) -> DynamicConfig {
        if disable_exposure_logging {
            log_d!(
                TAG,
                "Exposure logging is disabled for Dynamic Config {}",
                dynamic_config_name
            );
            self.event_logger
                .increment_non_exposure_checks(dynamic_config_name);
        } else {
            self.event_logger.enqueue(EnqueueConfigExpoOp {
                exposure_time: Utc::now().timestamp_millis() as u64,
                user: user_internal,
                config: &dynamic_config,
                trigger: ExposureTrigger::Auto,
            });
        }

        self.emit_dynamic_config_evaluated(&dynamic_config);

        dynamic_config
    }

    pub fn manually_log_dynamic_config_exposure(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
    ) {
        let _output_scope = self.output_policy.enter();
        let interned_dynamic_config_name = InternedString::from_str_ref(dynamic_config_name);
        let user_internal = self.internalize_user(user);
        self.manually_log_dynamic_config_exposure_for_internal_user(
            &user_internal,
            &interned_dynamic_config_name,
        );
    }

    #[doc(hidden)]
    pub fn manually_log_dynamic_config_exposure_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &InternedString,
    ) {
        let _output_scope = self.output_policy.enter();
        let (details, evaluation, _, data) = self.evaluate_spec_raw::<true>(
            user_internal,
            dynamic_config_name.as_str(),
            &SpecType::DynamicConfig,
            None,
            None,
        );
        let user_internal = &user_internal.with_snapshot(&data.snapshot);

        self.event_logger
            .enqueue(EnqueueExposureOp::dynamic_config_exposure(
                user_internal,
                dynamic_config_name,
                ExposureTrigger::Manual,
                details,
                evaluation,
            ));
    }

    pub fn get_fields_needed_for_dynamic_config(&self, config_name: &str) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .get_fields_used_for_entity(config_name, SpecType::DynamicConfig)
    }
}

// ------------------------------------------------------------------------------- [ Experiment ]

impl Statsig {
    pub fn get_experiment(&self, user: &StatsigUser, experiment_name: &str) -> Experiment {
        let _output_scope = self.output_policy.enter();
        self.get_experiment_with_options(
            user,
            experiment_name,
            ExperimentEvaluationOptions::default(),
        )
    }

    pub fn get_experiment_with_options(
        &self,
        user: &StatsigUser,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
    ) -> Experiment {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        let disable_exposure_logging = options.disable_exposure_logging;
        let load = self.ensure_spec_id_lists(experiment_name, &SpecType::Experiment);
        let (mut experiment, saw_unlisted_id_list, data) = self.get_experiment_impl(
            &user_internal,
            experiment_name,
            Some(options.disable_exposure_logging),
            Some(load),
        );
        let user_internal = user_internal.with_snapshot(&data.snapshot);

        experiment = PersistentValuesManager::try_apply_sticky_value_to_experiment(
            &self.persistent_values_manager,
            &user_internal,
            &options,
            !saw_unlisted_id_list,
            experiment,
        );

        if disable_exposure_logging {
            log_d!(
                TAG,
                "Exposure logging is disabled for experiment {}",
                experiment_name
            );
            self.event_logger
                .increment_non_exposure_checks(experiment_name);
        } else {
            self.event_logger.enqueue(EnqueueExperimentExpoOp {
                exposure_time: Utc::now().timestamp_millis() as u64,
                user: &user_internal,
                experiment: &experiment,
                trigger: ExposureTrigger::Auto,
            });
        }

        self.emit_experiment_evaluated(&experiment);

        experiment
    }

    pub fn manually_log_experiment_exposure(&self, user: &StatsigUser, experiment_name: &str) {
        let _output_scope = self.output_policy.enter();
        let interned_experiment_name = InternedString::from_str_ref(experiment_name);
        let user_internal = self.internalize_user(user);
        self.manually_log_experiment_exposure_for_internal_user(
            &user_internal,
            &interned_experiment_name,
        );
    }

    #[doc(hidden)]
    pub fn manually_log_experiment_exposure_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        experiment_name: &InternedString,
    ) {
        let _output_scope = self.output_policy.enter();
        self.manually_log_experiment_exposure_for_internal_user_with_metadata(
            user_internal,
            experiment_name,
            None,
        );
    }

    #[doc(hidden)]
    pub fn manually_log_experiment_exposure_for_internal_user_with_metadata(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        experiment_name: &InternedString,
        exposure_metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let (details, evaluation, _, data) = self.evaluate_spec_raw::<true>(
            user_internal,
            experiment_name.as_str(),
            &SpecType::Experiment,
            None,
            None,
        );
        let user_internal = &user_internal.with_snapshot(&data.snapshot);

        self.event_logger.enqueue(
            EnqueueExposureOp::experiment_exposure(
                user_internal,
                experiment_name,
                ExposureTrigger::Manual,
                details,
                evaluation,
            )
            .with_extra_metadata(exposure_metadata),
        );
    }

    pub fn get_fields_needed_for_experiment(&self, experiment_name: &str) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .get_fields_used_for_entity(experiment_name, SpecType::Experiment)
    }

    pub fn get_experiment_by_group_name(
        &self,
        experiment_name: &str,
        group_name: &str,
    ) -> Experiment {
        let _output_scope = self.output_policy.enter();
        self.get_experiment_by_group_name_impl(
            experiment_name,
            group_name,
            |spec, rule, details| {
                if let (Some(spec), Some(rule)) = (spec, rule) {
                    let value = rule.return_value().json_value().unwrap_or_default();
                    let rule_id = rule.id().as_str().to_string();
                    let id_type = rule.id_type().value().to_string();
                    let group_name = rule.group_name().map(|name| name.as_str().to_string());

                    return Experiment {
                        name: experiment_name.to_string(),
                        value,
                        rule_id,
                        id_type,
                        group_name,
                        details,
                        is_experiment_active: spec.is_active().unwrap_or(false),
                        __evaluation: None,
                    };
                }

                make_experiment(experiment_name, None, details)
            },
        )
    }

    pub fn get_experiment_by_group_id_advanced(
        &self,
        experiment_name: &str,
        group_id: &str,
    ) -> Experiment {
        let _output_scope = self.output_policy.enter();
        self.get_experiment_by_group_id_advanced_impl(
            experiment_name,
            group_id,
            |spec, rule, details| {
                if let (Some(spec), Some(rule)) = (spec, rule) {
                    let value = rule.return_value().json_value().unwrap_or_default();
                    let rule_id = rule.id().as_str().to_string();
                    let id_type = rule.id_type().value().to_string();
                    let group_name = rule.group_name().map(|name| name.as_str().to_string());

                    return Experiment {
                        name: experiment_name.to_string(),
                        value,
                        rule_id,
                        id_type,
                        group_name,
                        details,
                        is_experiment_active: spec.is_active().unwrap_or(false),
                        __evaluation: None,
                    };
                }

                make_experiment(experiment_name, None, details)
            },
        )
    }

    fn get_experiment_by_group_name_impl<T>(
        &self,
        experiment_name: &str,
        group_name: &str,
        result_factory: impl FnOnce(Option<SpecView<'_>>, Option<RuleRef<'_>>, EvaluationDetails) -> T,
    ) -> T {
        self.get_experiment_by_rule_match_impl(
            experiment_name,
            |rule| {
                rule.group_name()
                    .is_some_and(|name| name.as_str() == group_name)
            },
            result_factory,
        )
    }

    fn get_experiment_by_group_id_advanced_impl<T>(
        &self,
        experiment_name: &str,
        rule_id: &str,
        result_factory: impl FnOnce(Option<SpecView<'_>>, Option<RuleRef<'_>>, EvaluationDetails) -> T,
    ) -> T {
        self.get_experiment_by_rule_match_impl(
            experiment_name,
            |rule| rule.id().as_str() == rule_id,
            result_factory,
        )
    }

    fn get_experiment_by_rule_match_impl<T, P>(
        &self,
        experiment_name: &str,
        rule_predicate: P,
        result_factory: impl FnOnce(Option<SpecView<'_>>, Option<RuleRef<'_>>, EvaluationDetails) -> T,
    ) -> T
    where
        P: Fn(RuleRef<'_>) -> bool,
    {
        let data = self.spec_store.load_data();

        let experiment_name = InternedString::from_str_ref(experiment_name);
        let experiment = data.snapshot.dynamic_configs.get(&experiment_name);

        let unavailable = data
            .unavailable_values()
            .and_then(|values| values.get(&experiment_name));
        let Some(exp) = experiment else {
            let details = if unavailable.is_some() {
                data.unavailable_details()
            } else {
                data.unrecognized_details()
            };
            return result_factory(None, None, details);
        };

        let spec = exp.view();
        for index in 0..spec.rules_len() {
            let rule = spec.rule(index);
            if rule_predicate(rule) {
                if unavailable.is_some_and(|slots| slots.contains(&Some(index))) {
                    return result_factory(None, None, data.unavailable_details());
                }
                return result_factory(
                    Some(spec),
                    Some(rule),
                    EvaluationDetails::recognized_without_eval_result(
                        &data.source,
                        data.published_lcut(),
                        data.time_received_at,
                    ),
                );
            }
        }

        result_factory(None, None, data.unrecognized_details())
    }
}

// ------------------------------------------------------------------------------- [ Layer ]

impl Statsig {
    pub fn get_layer(&self, user: &StatsigUser, layer_name: &str) -> Layer {
        let _output_scope = self.output_policy.enter();
        self.get_layer_with_options(user, layer_name, LayerEvaluationOptions::default())
    }

    pub fn get_layer_with_options(
        &self,
        user: &StatsigUser,
        layer_name: &str,
        options: LayerEvaluationOptions,
    ) -> Layer {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        let load = self.ensure_spec_id_lists(layer_name, &SpecType::Layer);
        self.get_layer_impl(user_internal, layer_name, options, load)
    }

    pub fn manually_log_layer_parameter_exposure(
        &self,
        user: &StatsigUser,
        layer_name: &str,
        parameter_name: String,
    ) {
        let _output_scope = self.output_policy.enter();
        let interned_layer_name = InternedString::from_str_ref(layer_name);
        let interned_parameter_name = InternedString::from_string(parameter_name);
        let user_internal = self.internalize_user(user);
        self.manually_log_layer_parameter_exposure_for_internal_user(
            &user_internal,
            &interned_layer_name,
            interned_parameter_name,
        );
    }

    #[doc(hidden)]
    pub fn manually_log_layer_parameter_exposure_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        layer_name: &InternedString,
        parameter_name: InternedString,
    ) {
        let _output_scope = self.output_policy.enter();
        self.manually_log_layer_parameter_exposure_for_internal_user_with_metadata(
            user_internal,
            layer_name,
            parameter_name,
            None,
        );
    }

    #[doc(hidden)]
    pub fn manually_log_layer_parameter_exposure_for_internal_user_with_metadata(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        layer_name: &InternedString,
        parameter_name: InternedString,
        exposure_metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        let scoped_user = user_internal.clone().with_membership_deadline(self);
        let load = self.ensure_spec_id_lists(layer_name.as_str(), &SpecType::Layer);
        let load_status = load.status;
        let (details, evaluation, _, data) = self.evaluate_spec_raw::<true>(
            &scoped_user,
            layer_name.as_str(),
            &SpecType::Layer,
            None,
            Some(load),
        );
        let user_internal = &scoped_user.with_snapshot(&data.snapshot);
        let shared_control_exposures = self.build_shared_control_layer_exposures(
            &data,
            load_status,
            user_internal,
            evaluation
                .as_ref()
                .and_then(|result| result.shared_control_experiments.as_deref()),
            true,
        );

        if shared_control_exposures.is_empty() {
            self.event_logger.enqueue(
                EnqueueExposureOp::layer_param_exposure(
                    user_internal,
                    layer_name,
                    parameter_name,
                    ExposureTrigger::Manual,
                    details,
                    evaluation,
                )
                .with_extra_metadata(exposure_metadata),
            );
            return;
        }

        self.event_logger.enqueue(
            EnqueueExposureOp::layer_param_exposure(
                user_internal,
                layer_name,
                parameter_name.clone(),
                ExposureTrigger::Manual,
                details.clone(),
                evaluation,
            )
            .with_extra_metadata(exposure_metadata.clone()),
        );

        for shared_control_exposure in shared_control_exposures {
            if shared_control_exposure
                .explicit_parameters
                .contains(parameter_name.as_str())
            {
                self.event_logger.enqueue(
                    EnqueueExposureOp::shared_control_layer_param_exposure(
                        user_internal,
                        layer_name,
                        parameter_name.clone(),
                        ExposureTrigger::Manual,
                        details.clone(),
                        shared_control_exposure,
                    )
                    .with_extra_metadata(exposure_metadata.clone()),
                );
            }
        }
    }

    pub fn get_fields_needed_for_layer(&self, layer_name: &str) -> Vec<String> {
        let _output_scope = self.output_policy.enter();
        self.spec_store
            .get_fields_used_for_entity(layer_name, SpecType::Layer)
    }
}

// ------------------------------------------------------------------------------- [ Internal ]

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

// ------------------------------------------------------------------------------- [ Private ]

impl Statsig {
    async fn start_background_tasks(
        statsig_runtime: Arc<StatsigRuntime>,
        id_lists_adapter: Option<Arc<dyn IdListsAdapter>>,
        specs_adapter: Arc<dyn SpecsAdapter>,
        ops_stats: Arc<OpsStatsForInstance>,
    ) -> bool {
        let mut success = true;

        if let Some(adapter) = &id_lists_adapter {
            if let Err(e) = adapter
                .clone()
                .schedule_background_sync(&statsig_runtime)
                .await
            {
                success = false;
                log_w!(TAG, "Failed to schedule idlist background job {}", e);
            }
        }

        if let Err(e) = specs_adapter
            .schedule_background_sync(&statsig_runtime)
            .await
        {
            success = false;
            log_error_to_statsig_and_console!(
                ops_stats,
                TAG,
                StatsigErr::SpecsAdapterSkipPoll(format!(
                    "Failed to schedule specs adapter background job: {e}"
                ))
            );
        }

        success
    }

    fn timeout_details(&self, timeout_ms: u64) -> InitializeDetails {
        let mut details = InitializeDetails::from_timeout_failure(timeout_ms);
        if self.has_mmap_bootstrap() {
            let info = self.spec_store.readiness_specs_info();
            details.is_config_spec_ready = info.lcut.is_some_and(|lcut| lcut != 0);
            details.source = info.source;
            details.spec_source_api = info.source_api;
        }
        details
    }

    async fn apply_timeout_to_init(
        &self,
        timeout_ms: u64,
        mut background_tasks: BackgroundTaskStartup,
    ) -> Result<InitializeDetails, StatsigErr> {
        let timeout = Duration::from_millis(timeout_ms);

        let deadline = tokio::time::Instant::now() + timeout;
        // The timeout handler takes over the same future if scheduling has already begun.
        let init_future = crate::networking::retry::INITIALIZATION_DEADLINE.scope(
            deadline,
            self.initialize_impl_with_details(&mut background_tasks),
        );
        let timeout_future = tokio::time::sleep_until(deadline);

        tokio::select! {
            biased;
            _ = timeout_future => {
                self.statsig_runtime.spawn("start_background_tasks", move |_| async move {
                    background_tasks.await;
                })?;
                Ok(self.timeout_details(timeout_ms))
            },
            result = init_future => {
                if tokio::time::Instant::now() >= deadline {
                    Ok(self.timeout_details(timeout_ms))
                } else {
                    result
                }
            },
        }
    }

    async fn initialize_impl_with_details(
        &self,
        background_tasks: &mut BackgroundTaskStartup,
    ) -> Result<InitializeDetails, StatsigErr> {
        let start_time = Instant::now();
        let use_third_party_ua_parser = self.should_user_third_party_parser();

        let init_country_lookup = if !self.options.disable_country_lookup.unwrap_or_default()
            && !CountryLookup::is_loaded()
        {
            Some(self.statsig_runtime.spawn(INIT_IP_TAG, |_| async {
                CountryLookup::load_country_lookup();
            }))
        } else {
            None
        };

        let init_ua = if use_third_party_ua_parser {
            Some(self.statsig_runtime.spawn(INIT_UA_TAG, |_| async {
                UserAgentParser::load_parser();
            }))
        } else {
            None
        };

        let init_res = self
            .specs_adapter
            .clone_adapter()
            .start(&self.statsig_runtime)
            .await
            .inspect_err(|_| {
                if !self.has_mmap_bootstrap() {
                    self.spec_store.set_source(SpecsSource::NoValues);
                }
            });
        init_failures::record_start_result(&init_res);

        let id_list_ready = if let Some(adapter) = self.id_lists_adapter.adapter() {
            Some(
                adapter
                    .start(&self.statsig_runtime, self.spec_store.clone())
                    .await
                    .is_ok(),
            )
        } else {
            None
        };

        if let Err(e) = self
            .event_logging_adapter
            .clone()
            .start(&self.statsig_runtime)
            .await
        {
            log_error_to_statsig_and_console!(
                self.ops_stats.clone(),
                TAG,
                StatsigErr::UnstartedAdapter(format!("Failed to start event logging adapter: {e}"))
            );
        }

        let spec_info = {
            let data = self.spec_store.load_data();
            init_failures::record_readiness(&data);
            data.readiness_specs_info()
        };
        let duration = start_time.elapsed().as_millis() as u64;

        if !self.has_mmap_bootstrap() {
            self.set_default_environment_from_server();
        }

        if self.options.wait_for_country_lookup_init.unwrap_or(false) {
            match init_country_lookup {
                Some(Ok(task_id)) => {
                    let _ = self
                        .statsig_runtime
                        .await_join_handle(INIT_IP_TAG, &task_id)
                        .await;
                }
                Some(Err(e)) => {
                    log_error_to_statsig_and_console!(
                        self.ops_stats.clone(),
                        TAG,
                        StatsigErr::UnstartedAdapter(format!(
                            "Failed to spawn country lookup task: {e}"
                        ))
                    );
                }
                _ => {}
            }
        }
        if self.options.wait_for_user_agent_init.unwrap_or(false) {
            match init_ua {
                Some(Ok(task_id)) => {
                    let _ = self
                        .statsig_runtime
                        .await_join_handle(INIT_UA_TAG, &task_id)
                        .await;
                }
                Some(Err(e)) => {
                    log_error_to_statsig_and_console!(
                        self.ops_stats.clone(),
                        TAG,
                        StatsigErr::UnstartedAdapter(format!(
                            "Failed to spawn user agent parser task: {e}"
                        ))
                    );
                }
                _ => {}
            }
        }

        let background_started = background_tasks.await;
        let mut details = InitializeDetails::new(
            background_started,
            duration,
            spec_info,
            id_list_ready,
            init_res.err(),
        );
        if self.has_mmap_bootstrap() {
            details.init_success = background_started
                && details.is_config_spec_ready
                && (details.failure_details.is_none()
                    || self.specs_adapter.clone_adapter().retries_failed_start());
            if !background_started {
                details.failure_details = Some(FailureDetails::initialization_error(
                    "Failed to start background sync",
                ));
            } else if !details.is_config_spec_ready && details.failure_details.is_none() {
                details.failure_details = Some(FailureDetails::initialization_error(
                    "No complete config specs after initial refresh",
                ));
            }
        }
        Ok(details)
    }

    // Older initialization paths can report success without usable specs.
    // Only a preloaded evaluator can turn a refresh error into a warning.
    fn recovered_initial_refresh(&self, details: &InitializeDetails) -> bool {
        details.failure_details.is_some() && details.init_success && self.has_mmap_bootstrap()
    }

    fn log_init_details(&self, init_details: &Result<InitializeDetails, StatsigErr>) {
        match init_details {
            Ok(details) => {
                self.log_init_finish(details);
                if self.recovered_initial_refresh(details) {
                    log_w!(TAG, "First refresh failed. Serving preloaded specs.");
                    self.ops_stats.log(ObservabilityEvent::new_event(
                        MetricType::Increment,
                        "initialization.mmap_refresh_failed".to_owned(),
                        1.0,
                        None,
                    ));
                } else if let Some(failure) = &details.failure_details {
                    log_error_to_statsig_and_console!(
                        self.ops_stats,
                        TAG,
                        StatsigErr::InitializationError(failure.reason.clone())
                    );
                }
            }
            Err(err) => {
                log_w!(TAG, "Initialization error: {:?}", err);
            }
        }
    }

    fn create_standard_eval_context<'a>(
        &'a self,
        user_internal: &'a StatsigUserInternal,
        data: &'a SpecStoreData,
        include_local_override: bool,
        unresolved_lazy_id_lists: bool,
    ) -> EvaluatorContext<'a> {
        let mut context = EvaluatorContext::new(
            user_internal,
            &data.snapshot,
            IdListResolution::MapLookup(data.id_lists.as_ref()),
            &self.hashing,
            data.snapshot.app_id.as_ref(),
            self.override_adapter
                .as_ref()
                .filter(|_| include_local_override),
            self.should_user_third_party_parser(),
            true,
        );
        context.unavailable_values = data.unavailable_values();
        context.retained_conditions = data.retained_conditions();
        context.id_list_access_recorder = self
            .event_logger
            .id_list_access_recorder(self.output_policy);
        context.unresolved_missing_id_lists = unresolved_lazy_id_lists;
        context.remote_id_lists = self.remote_id_list_session(user_internal.membership_deadline);
        context.compiled = data.compiled.as_deref();
        // GCIR v2 hashes the original assembled returnable. Keep its context on that path.
        context.reuse_default_only_layer_values = self.reuse_default_only_layer_values;
        context.native_layer_values = self.native_layer_values;
        context.skip_pure_failed_rule_conditions = self.skip_pure_failed_rule_conditions;
        context.stop_after_rule_failure = self.stop_after_rule_failure;
        context
    }

    fn create_gcir_eval_context<'a>(
        &'a self,
        user_internal: &'a StatsigUserInternal,
        data: &'a SpecStoreData,
        options: &'a ClientInitResponseOptions,
    ) -> EvaluatorContext<'a> {
        let app_id = select_app_id_for_gcir(options, &data.snapshot, &self.hashing);
        let override_adapter = match options.include_local_overrides {
            Some(true) => self.override_adapter.as_ref(),
            _ => None,
        };

        let mut context = EvaluatorContext::new(
            user_internal,
            &data.snapshot,
            IdListResolution::MapLookup(data.id_lists.as_ref()),
            &self.hashing,
            app_id,
            override_adapter,
            self.should_user_third_party_parser(),
            // GCIR is side-effect free, so it does not retain nested experiment
            // exposures after evaluating them on the pinned snapshot.
            false,
        );
        context.unavailable_values = data.unavailable_values();
        context.retained_conditions = data.retained_conditions();
        context.id_list_access_recorder = self
            .event_logger
            .id_list_access_recorder(self.output_policy);
        context.remote_id_lists = self.remote_id_list_session(user_internal.membership_deadline);
        context
    }

    fn evaluate_spec_raw<const MANUAL_EXPOSURE: bool>(
        &self,
        user_internal: &StatsigUserInternal,
        spec_name: &str,
        spec_type: &SpecType,
        disable_exposure_logging: Option<bool>,
        load: Option<LazyIdListLoadOutcome>,
    ) -> (
        EvaluationDetails,
        Option<EvaluatorResult>,
        bool,
        Arc<SpecStoreData>,
    ) {
        self.evaluate_spec_raw_with_include_local_override::<MANUAL_EXPOSURE>(
            user_internal,
            spec_name,
            spec_type,
            disable_exposure_logging,
            true,
            load,
        )
    }

    fn evaluate_spec_raw_with_include_local_override<const MANUAL_EXPOSURE: bool>(
        &self,
        user_internal: &StatsigUserInternal,
        spec_name: &str,
        spec_type: &SpecType,
        disable_exposure_logging: Option<bool>,
        include_local_override: bool,
        load: Option<LazyIdListLoadOutcome>,
    ) -> (
        EvaluationDetails,
        Option<EvaluatorResult>,
        bool,
        Arc<SpecStoreData>,
    ) {
        let LazyIdListLoadOutcome { data, status } =
            load.unwrap_or_else(|| LazyIdListLoadOutcome {
                data: self.spec_store.load_data(),
                status: LazyIdListLoadStatus::Ready,
            });

        let context = self.create_standard_eval_context(
            user_internal,
            &data,
            include_local_override,
            status.has_unresolved_lists(),
        );
        let (mut details, result, saw_unlisted_id_list) = self
            .evaluate_in_context::<MANUAL_EXPOSURE>(
                context,
                &data,
                spec_name,
                spec_type,
                disable_exposure_logging,
                status,
            );
        if matches!(spec_type, SpecType::Experiment | SpecType::Layer) {
            mark_partial_id_list_evaluation(&mut details, status);
        }
        (details, result, saw_unlisted_id_list, data)
    }

    fn evaluate_in_context<const MANUAL_EXPOSURE: bool>(
        &self,
        mut context: EvaluatorContext,
        data: &SpecStoreData,
        spec_name: &str,
        spec_type: &SpecType,
        disable_exposure_logging: Option<bool>,
        list_status: LazyIdListLoadStatus,
    ) -> (EvaluationDetails, Option<EvaluatorResult>, bool) {
        context.manual_layer_exposure_only =
            MANUAL_EXPOSURE && matches!(spec_type, SpecType::Layer);
        let evaluation =
            Self::evaluate_with_details(&mut context, data, spec_name, spec_type, list_status);
        self.report_nested_experiment_evaluations(
            data,
            &mut context,
            disable_exposure_logging.unwrap_or(false),
        );

        match evaluation {
            Ok(eval_details) => (
                eval_details,
                Some(context.result),
                context.saw_unlisted_id_list,
            ),
            Err(e) => {
                log_error_to_statsig_and_console!(
                    &self.ops_stats,
                    TAG,
                    StatsigErr::EvaluationError(e.to_string())
                );
                (EvaluationDetails::error(&e.to_string()), None, false)
            }
        }
    }

    fn report_nested_experiment_evaluations(
        &self,
        data: &SpecStoreData,
        context: &mut EvaluatorContext,
        disable_exposure_logging: bool,
    ) {
        for mut nested in std::mem::take(&mut context.nested_experiment_exposures) {
            let details = Self::evaluation_details(data, nested.recognized, &nested.result);

            let evaluation = if nested.recognized && !nested.result.blob_unavailable {
                Some(result_to_experiment_eval(
                    nested.experiment_name.as_str(),
                    None,
                    &mut nested.result,
                ))
            } else {
                None
            };
            // Targeting must not log an experiment exposure, even when the parent logs.
            if disable_exposure_logging {
                self.event_logger
                    .increment_non_exposure_checks(nested.experiment_name.as_str());
            }

            // As with raw evaluation events, borrow the returnable for listeners. A
            // public Experiment also decodes its parameters into an owned JSON map,
            // which is unused here: the event reads the internal evaluation value.
            // Keep the normalized evaluation so default values and suffixed rule IDs
            // retain the public Experiment event's shape.
            self.emit(SdkEvent::ExperimentEvaluated {
                experiment_name: nested.experiment_name.as_str(),
                reason: details.reason.as_str(),
                rule_id: Some(
                    evaluation
                        .as_ref()
                        .map(|evaluation| evaluation.base.rule_id.as_str())
                        .unwrap_or_else(|| InternedString::default_rule_id_ref().as_str()),
                ),
                value: evaluation.as_ref().map(|evaluation| &evaluation.value),
                group_name: evaluation
                    .as_ref()
                    .and_then(|evaluation| evaluation.group_name.as_ref())
                    .map(|group_name| group_name.as_str()),
            });
        }
    }

    fn evaluate_with_details(
        ctx: &mut EvaluatorContext,
        spec_store_data: &SpecStoreData,
        spec_name: &str,
        spec_type: &SpecType,
        list_status: LazyIdListLoadStatus,
    ) -> Result<EvaluationDetails, StatsigErr> {
        // Only these direct getters return the caller's declared default. Client
        // initialization payloads use a separate evaluation path.
        if matches!(spec_type, SpecType::Gate | SpecType::DynamicConfig) {
            ctx.missing_id_list = MissingIdList::UseSpecDefault;
        }
        let recognized = Evaluator::evaluate(ctx, spec_name, spec_type)? == Recognition::Recognized;
        let mut details = Self::evaluation_details(spec_store_data, recognized, &ctx.result);
        if ctx.result.blob_unavailable {
            ctx.result.clear_for_reuse();
        } else if ctx.missing_id_list == MissingIdList::Required {
            let reason = list_status
                .partial_evaluation_reason()
                .unwrap_or(EvaluationDetails::ID_LIST_UNAVAILABLE);
            details.reason.push_str(":PartialEvaluation:");
            details.reason.push_str(reason);
        }
        Ok(details)
    }

    fn evaluation_details(
        data: &SpecStoreData,
        recognized: bool,
        result: &EvaluatorResult,
    ) -> EvaluationDetails {
        if result.blob_unavailable {
            data.unavailable_details()
        } else if !recognized {
            data.unrecognized_details()
        } else if let Some(reason) = result.override_reason {
            EvaluationDetails::recognized_but_overridden(
                data.published_lcut(),
                data.time_received_at,
                reason,
                result.version,
            )
        } else {
            EvaluationDetails::recognized(
                &data.source,
                data.published_lcut(),
                data.time_received_at,
                result,
            )
        }
    }

    fn stringify_gcir_response<T: Serialize>(
        &self,
        input: Result<T, StatsigErr>,
        fallback: impl FnOnce() -> T,
    ) -> String {
        match input {
            Ok(value) => serde_json::to_string(&value).unwrap_or_default(),
            Err(e) => {
                log_error_to_statsig_and_console!(
                    &self.ops_stats,
                    TAG,
                    StatsigErr::GCIRError(e.to_string())
                );
                serde_json::to_string(&fallback()).unwrap_or_default()
            }
        }
    }

    fn get_gate_evaluation(
        &self,
        user_internal: &StatsigUserInternal,
        gate_name: &str,
        disable_exposure_logging: Option<bool>,
        load: Option<LazyIdListLoadOutcome>,
    ) -> (
        EvaluationDetails,
        Option<GateEvaluation>,
        Arc<SpecStoreData>,
    ) {
        let (details, result, _, data) = self.evaluate_spec_raw::<false>(
            user_internal,
            gate_name,
            &SpecType::Gate,
            disable_exposure_logging,
            load,
        );
        let evaluation = result.map(|mut r| result_to_gate_eval(gate_name, &mut r));
        (details, evaluation, data)
    }

    fn dynamic_config_from_outcome(
        config_name: &str,
        outcome: DynamicConfigEvaluationOutcome,
    ) -> DynamicConfig {
        let _data = outcome.data;
        let evaluation = outcome
            .evaluation
            .map(|mut result| result_to_dynamic_config_eval(config_name, &mut result));
        make_dynamic_config(config_name, evaluation, outcome.details)
    }

    fn unavailable_dynamic_config_outcome(&self) -> DynamicConfigEvaluationOutcome {
        let data = self.spec_store.load_data();
        DynamicConfigEvaluationOutcome {
            details: data.unavailable_details(),
            evaluation: None,
            data,
        }
    }

    async fn resolve_dynamic_config_evaluation(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        config_name: &str,
        disable_exposure_logging: bool,
        include_local_override: bool,
        timing: &mut Option<AsyncDynamicConfigTimer<'_>>,
    ) -> DynamicConfigEvaluationOutcome {
        let mut state = DynamicConfigEvaluationState::default();
        for attempt in 0..=MAX_LAZY_DYNAMIC_CONFIG_RESOLUTION_ATTEMPTS {
            let (outcome, pending) = self
                .evaluate_lazy_dynamic_config_attempt(
                    user_internal,
                    config_name,
                    disable_exposure_logging,
                    include_local_override,
                    &mut state,
                )
                .await;
            let Some(pending) = pending else {
                return outcome;
            };
            if let Some(timing) = timing.as_mut() {
                timing.mark_waited();
            }
            // Resolve only the target actually reached by the user's evaluation.
            // Re-evaluate after loading so mappings and refreshed versions remain authoritative.
            if attempt == MAX_LAZY_DYNAMIC_CONFIG_RESOLUTION_ATTEMPTS {
                return self.unavailable_dynamic_config_outcome();
            }
            if self
                .spec_store
                .resolve_dynamic_config(pending.as_str())
                .await
                .is_err()
            {
                return self.unavailable_dynamic_config_outcome();
            }
        }
        // Bound retries if updates or targeting repeatedly change the required config.
        self.unavailable_dynamic_config_outcome()
    }

    async fn evaluate_lazy_dynamic_config_attempt(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        config_name: &str,
        disable_exposure_logging: bool,
        include_local_override: bool,
        state: &mut DynamicConfigEvaluationState,
    ) -> (DynamicConfigEvaluationOutcome, Option<InternedString>) {
        let load = self
            .ensure_spec_id_lists_async(
                config_name,
                &SpecType::DynamicConfig,
                &mut state.local_wait,
            )
            .await;
        let data = load.data;
        if state
            .required_targets
            .iter()
            .any(|name| data.snapshot.dynamic_configs.get(name).is_none())
        {
            return (
                DynamicConfigEvaluationOutcome {
                    details: data.unavailable_details(),
                    evaluation: None,
                    data,
                },
                None,
            );
        }
        let mut remote = self.remote_id_list_session(None);
        if let Some(session) = remote.as_mut() {
            session.enable_async_wait();
            session.restore_answers(std::mem::take(&mut state.remote_answers));
        }
        loop {
            // Keep evaluator callbacks and other non-Send context state inside
            // this synchronous scope; only the membership session crosses await.
            remote = {
                let mut context = self.create_standard_eval_context(
                    user_internal,
                    &data,
                    include_local_override,
                    load.status.has_unresolved_lists(),
                );
                context.remote_id_lists = remote.take();
                context.lazy_dynamic_config_targets =
                    self.options.lazy_dynamic_configs_enabled().then(Vec::new);
                context.missing_id_list = MissingIdList::UseSpecDefault;
                let recognition =
                    Evaluator::evaluate(&mut context, config_name, &SpecType::DynamicConfig);
                if recognition.is_ok()
                    && context
                        .remote_id_lists
                        .as_ref()
                        .is_some_and(|session| session.has_pending())
                {
                    context.remote_id_lists.take()
                } else {
                    // Do not report evaluation callbacks or exposures for incomplete attempts.
                    let recognized = match recognition {
                        Ok(recognized) => recognized == Recognition::Recognized,
                        Err(error) => {
                            self.report_nested_experiment_evaluations(
                                &data,
                                &mut context,
                                disable_exposure_logging,
                            );
                            log_error_to_statsig_and_console!(
                                &self.ops_stats,
                                TAG,
                                StatsigErr::EvaluationError(error.to_string())
                            );
                            let details = EvaluationDetails::error(&error.to_string());
                            return (
                                DynamicConfigEvaluationOutcome {
                                    details,
                                    evaluation: None,
                                    data,
                                },
                                None,
                            );
                        }
                    };
                    if let Some(pending) = context.result.pending_lazy_dynamic_config.clone() {
                        if let Some(session) = context.remote_id_lists.take() {
                            state.remote_answers = session.into_answers();
                        }
                        if !state.required_targets.contains(&pending) {
                            state.required_targets.push(pending.clone());
                        }
                        // Retain the full selected chain, including inline delegates;
                        // losing any dependency during hydration must stay unavailable.
                        for name in context
                            .lazy_dynamic_config_targets
                            .take()
                            .unwrap_or_default()
                        {
                            if !state.required_targets.contains(&name) {
                                state.required_targets.push(name);
                            }
                        }
                        return (
                            DynamicConfigEvaluationOutcome {
                                details: data.unavailable_details(),
                                evaluation: None,
                                data,
                            },
                            Some(pending),
                        );
                    }
                    let mut details = Self::evaluation_details(&data, recognized, &context.result);
                    if context.result.blob_unavailable {
                        context.result.clear_for_reuse();
                    } else if context.missing_id_list == MissingIdList::Required {
                        let reason = load
                            .status
                            .partial_evaluation_reason()
                            .unwrap_or(EvaluationDetails::ID_LIST_UNAVAILABLE);
                        details.reason.push_str(":PartialEvaluation:");
                        details.reason.push_str(reason);
                    }
                    self.report_nested_experiment_evaluations(
                        &data,
                        &mut context,
                        disable_exposure_logging,
                    );
                    return (
                        DynamicConfigEvaluationOutcome {
                            details,
                            evaluation: Some(context.result),
                            data,
                        },
                        None,
                    );
                }
            };
            if let Some(session) = remote.as_mut() {
                session.resolve_pending().await;
            }
        }
    }

    fn get_dynamic_config_impl(
        &self,
        user_internal: &StatsigUserInternal,
        config_name: &str,
        disable_exposure_logging: Option<bool>,
        load: Option<LazyIdListLoadOutcome>,
    ) -> (DynamicConfig, Arc<SpecStoreData>) {
        let (details, result, _, data) = self.evaluate_spec_raw::<false>(
            user_internal,
            config_name,
            &SpecType::DynamicConfig,
            disable_exposure_logging,
            load,
        );
        let evaluation = result.map(|mut r| result_to_dynamic_config_eval(config_name, &mut r));
        (make_dynamic_config(config_name, evaluation, details), data)
    }

    fn get_experiment_impl(
        &self,
        user_internal: &StatsigUserInternal,
        experiment_name: &str,
        disable_exposure_logging: Option<bool>,
        load: Option<LazyIdListLoadOutcome>,
    ) -> (Experiment, bool, Arc<SpecStoreData>) {
        let (details, result, saw_unlisted_id_list, data) = self.evaluate_spec_raw::<false>(
            user_internal,
            experiment_name,
            &SpecType::Experiment,
            disable_exposure_logging,
            load,
        );
        let evaluation =
            result.map(|mut r| result_to_experiment_eval(experiment_name, None, &mut r));
        (
            make_experiment(experiment_name, evaluation, details),
            saw_unlisted_id_list,
            data,
        )
    }

    fn get_layer_impl(
        &self,
        user_internal: StatsigUserInternal,
        layer_name: &str,
        evaluation_options: LayerEvaluationOptions,
        load: LazyIdListLoadOutcome,
    ) -> Layer {
        let user_internal = user_internal.with_membership_deadline(self);
        let disable_exposure_logging = evaluation_options.disable_exposure_logging;

        if disable_exposure_logging {
            self.event_logger.increment_non_exposure_checks(layer_name);
        }

        let load_status = load.status;
        let (details, result, saw_unlisted_id_list, data) = self.evaluate_spec_raw::<false>(
            &user_internal,
            layer_name,
            &SpecType::Layer,
            Some(evaluation_options.disable_exposure_logging),
            Some(load),
        );
        let evaluation = result.map(|mut r| result_to_layer_eval(layer_name, &mut r));
        let logger = evaluation
            .as_ref()
            .map(|_| Arc::downgrade(&self.event_logger));
        let mut layer = make_layer(
            user_internal.with_snapshot(&data.snapshot).to_loggable(),
            layer_name,
            evaluation,
            details,
            logger,
            disable_exposure_logging,
        );

        layer = PersistentValuesManager::try_apply_sticky_value_to_layer(
            &self.persistent_values_manager,
            &user_internal,
            &evaluation_options,
            &data,
            !saw_unlisted_id_list,
            layer,
        );

        layer.__shared_control_exposures = self.build_shared_control_layer_exposures(
            &data,
            load_status,
            &user_internal,
            layer
                .__evaluation
                .as_ref()
                .and_then(|evaluation| evaluation.shared_control_experiments.as_deref()),
            true,
        );

        self.emit_layer_evaluated(&layer);

        layer
    }

    fn build_shared_control_layer_exposures(
        &self,
        data: &SpecStoreData,
        load_status: LazyIdListLoadStatus,
        user_internal: &StatsigUserInternal<'_, '_>,
        shared_control_experiments: Option<
            &[crate::specs_response::spec_types::SharedControlExperiment],
        >,
        include_local_override: bool,
    ) -> Vec<SharedControlLayerExposure> {
        let Some(shared_control_experiments) = shared_control_experiments else {
            return Vec::new();
        };

        shared_control_experiments
            .iter()
            .filter_map(|shared_control_experiment| {
                let context = self.create_standard_eval_context(
                    user_internal,
                    data,
                    include_local_override,
                    self.options.lazy_load_id_lists == Some(true),
                );
                let (_, result, _) = self.evaluate_in_context::<false>(
                    context,
                    data,
                    shared_control_experiment.name.as_str(),
                    &SpecType::Experiment,
                    None,
                    load_status,
                );
                let mut result = result?;
                if !result.is_experiment_group
                    || result.rule_id.as_ref() != Some(&shared_control_experiment.control_group_id)
                {
                    return None;
                }

                // A missing local list can make an override fall back to the base
                // experiment's control. Remote membership is resolved during evaluation.
                if load_status.has_unresolved_lists()
                    && data
                        .id_list_dependencies(
                            shared_control_experiment.name.as_str(),
                            &SpecType::Experiment,
                        )
                        .iter()
                        .any(|name| self.needs_id_list_body(data, name))
                {
                    return None;
                }

                let exposure_info = result_to_extra_exposure_info(&result);
                Some(SharedControlLayerExposure {
                    allocated_experiment_name: shared_control_experiment.name.clone(),
                    control_group_id: shared_control_experiment.control_group_id.clone(),
                    secondary_exposures: std::mem::take(&mut result.secondary_exposures),
                    explicit_parameters: result.explicit_parameters.unwrap_or_default(),
                    exposure_info,
                })
            })
            .collect()
    }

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

    fn log_init_finish(&self, details: &InitializeDetails) {
        let is_store_populated = self.spec_store.load_data().time_received_at.is_some();
        let source_str = details.source.to_string();
        let event = ObservabilityEvent::new_event(
            MetricType::Dist,
            "initialization".to_string(),
            details.duration_ms as f64,
            Some(HashMap::from([
                ("init_success".to_owned(), details.init_success.to_string()),
                ("source".to_owned(), source_str.clone()),
                ("store_populated".to_owned(), is_store_populated.to_string()),
                (
                    "sdk_key".to_owned(),
                    get_loggable_sdk_key(self.sdk_key.as_str()),
                ),
                (
                    "init_source_api".to_owned(),
                    details.spec_source_api.clone().unwrap_or_default(),
                ),
            ])),
        );

        self.ops_stats.log(event);
        if self.ops_stats.remote_telemetry_disabled() {
            return;
        }
        self.ops_stats.add_marker(
            Marker::new(KeyType::Overall, ActionType::End, None)
                .with_is_success(details.init_success)
                .with_config_spec_ready(details.is_config_spec_ready)
                .with_source(source_str),
            Some(ContextType::Initialize),
        );
        self.ops_stats
            .enqueue_diagnostics_event(None, Some(ContextType::Initialize));
    }

    fn should_user_third_party_parser(&self) -> bool {
        self.options.use_third_party_ua_parser.unwrap_or(false)
    }
}

fn initialize_event_logging_adapter(
    sdk_key: &str,
    options: &StatsigOptions,
) -> Arc<dyn EventLoggingAdapter> {
    options
        .event_logging_adapter
        .clone()
        .unwrap_or_else(|| Arc::new(StatsigHttpEventLoggingAdapter::new(sdk_key, Some(options))))
}

fn initialize_specs_adapter(
    sdk_key: &str,
    data_store_key: &str,
    options: &StatsigOptions,
) -> SpecsAdapterHandle {
    if let Some(adapter) = options.specs_adapter.clone() {
        log_d!(TAG, "Using provided SpecsAdapter: {}", sdk_key);
        return SpecsAdapterHandle::Provided(adapter);
    }

    let configured = if let Some(adapter_config) = options.spec_adapters_config.clone() {
        StatsigCustomizedSpecsAdapter::new_from_config(
            sdk_key,
            data_store_key,
            adapter_config,
            options,
        )
    } else if let Some(data_store) = options.data_store.clone() {
        StatsigCustomizedSpecsAdapter::new_from_data_store(
            sdk_key,
            data_store_key,
            data_store,
            options,
        )
    } else {
        return SpecsAdapterHandle::DefaultHttp(Arc::new(StatsigHttpSpecsAdapter::new(
            sdk_key,
            Some(options),
            None,
        )));
    };
    SpecsAdapterHandle::Configured(Arc::new(configured))
}

enum SpecsAdapterHandle {
    DefaultHttp(Arc<StatsigHttpSpecsAdapter>),
    Configured(Arc<StatsigCustomizedSpecsAdapter>),
    Provided(Arc<dyn SpecsAdapter>),
}

impl SpecsAdapterHandle {
    fn initialize(&self, store: Arc<SpecStore>) {
        match self {
            Self::DefaultHttp(adapter) => adapter.initialize_spec_store(store),
            Self::Configured(adapter) => adapter.initialize_spec_store(store),
            Self::Provided(adapter) => adapter.initialize(store),
        }
    }

    fn clone_adapter(&self) -> Arc<dyn SpecsAdapter> {
        match self {
            Self::DefaultHttp(adapter) => adapter.clone(),
            Self::Configured(adapter) => adapter.clone(),
            Self::Provided(adapter) => adapter.clone(),
        }
    }
}

fn setup_ops_stats(
    sdk_instance_id: &str,
    statsig_runtime: Arc<StatsigRuntime>,
    error_observer: &Arc<dyn OpsStatsEventObserver>,
    diagnostics_observer: &Arc<dyn OpsStatsEventObserver>,
    console_capture_observer: &Arc<dyn OpsStatsEventObserver>,
    console_capture_ops_stats: &Arc<OpsStatsForInstance>,
    options: &StatsigOptions,
) -> Arc<OpsStatsForInstance> {
    let ops_stat = OPS_STATS.get_for_instance_with_options(sdk_instance_id, Some(options));
    if crate::output_policy::OutputPolicy::current().is_silent() {
        return ops_stat;
    }
    if !ops_stat.remote_telemetry_disabled() {
        ops_stat.subscribe(statsig_runtime.clone(), Arc::downgrade(error_observer));
        ops_stat.subscribe(
            statsig_runtime.clone(),
            Arc::downgrade(diagnostics_observer),
        );
    }
    // Console capture has an existing SDK-key-based registry. Preserve its shared
    // delivery bus while keeping opted-out errors/metrics on their isolated bus.
    console_capture_ops_stats.subscribe(
        statsig_runtime.clone(),
        Arc::downgrade(console_capture_observer),
    );
    if let Some(client) = options.active_observability_client() {
        client.init();
        let as_observer = client.to_ops_stats_event_observer();
        ops_stat.subscribe_observability(statsig_runtime, Arc::downgrade(&as_observer));
    }

    ops_stat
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
