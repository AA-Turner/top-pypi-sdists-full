//! Construction, initialization, shutdown, and shared SDK instances.

#[cfg(feature = "ffi-support")]
use super::DelayedExposureStore;
use super::{
    ActionType, Arc, BackgroundTaskStartup, CONSOLE_CAPTURE_REGISTRY, ConsoleCaptureHandler,
    ConsoleCaptureObserver, ContextType, CountryLookup, Diagnostics, DiagnosticsObserver, Duration,
    DynamicConfigGetterTiming, ErrorBoundaryEvent, EventLogger, EventLoggingAdapter,
    FailureDetails, FutureExt, HashMap, HashUtil, IdListsAdapter, InitializeDetails, Instant,
    KeyType, LocalIdLists, Marker, MetricType, MmapSpecs, Mutex, OPS_STATS, ObservabilityEvent,
    OnceLock, OpsStatsEventObserver, OpsStatsForInstance, OverrideAdapter, PersistentValuesManager,
    RequestPath, SDKErrorsObserver, SdkEventEmitter, SpecStore, SpecsAdapter, SpecsSource, Statsig,
    StatsigContext, StatsigCustomizedSpecsAdapter, StatsigErr, StatsigHttpEventLoggingAdapter,
    StatsigHttpSpecsAdapter, StatsigLocalOverrideAdapter, StatsigMetadata, StatsigOptions,
    StatsigRuntime, TAG, UserAgentParser, dyn_value, get_data_store_key, get_loggable_sdk_key,
    init_failures, initialize_output_logger, local_id_lists, log_d, log_e,
    log_error_to_statsig_and_console, log_w, shutdown_output_logger, try_join,
};

const ERROR_SDK_KEY: &str = "__STATSIG_ERROR_SDK_KEY__";
const INIT_IP_TAG: &str = "INIT_COUNTRY_LOOKUP";
const INIT_UA_TAG: &str = "INIT_UA";

lazy_static::lazy_static! {
    static ref SHARED_INSTANCE: Mutex<Option<Arc<Statsig>>> = Mutex::new(None);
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

    pub(super) fn new_unattached(sdk_key: &str, options: Option<Arc<StatsigOptions>>) -> Self {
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
            lazy_id_list_load_timeout: local_id_lists::lazy_id_list_load_timeout(&options),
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
            runtime_stop_after_rule_failure: options
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains("runtime_stop_after_rule_failure")),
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

    pub(super) fn attach_mmap_specs(&self, specs: Option<&MmapSpecs>, max_age: Option<Duration>) {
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

    pub(super) fn check_mmap_bootstrap(&self) -> Result<(), &'static str> {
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

    pub(super) async fn start_background_tasks(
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

    pub(super) fn timeout_details(&self, timeout_ms: u64) -> InitializeDetails {
        let mut details = InitializeDetails::from_timeout_failure(timeout_ms);
        if self.has_mmap_bootstrap() {
            let info = self.spec_store.readiness_specs_info();
            details.is_config_spec_ready = info.lcut.is_some_and(|lcut| lcut != 0);
            details.source = info.source;
            details.spec_source_api = info.source_api;
        }
        details
    }

    pub(super) async fn apply_timeout_to_init(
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

    pub(super) async fn initialize_impl_with_details(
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
    pub(super) fn recovered_initial_refresh(&self, details: &InitializeDetails) -> bool {
        details.failure_details.is_some() && details.init_success && self.has_mmap_bootstrap()
    }

    pub(super) fn log_init_details(&self, init_details: &Result<InitializeDetails, StatsigErr>) {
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

    pub(super) fn log_init_finish(&self, details: &InitializeDetails) {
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

pub(super) enum SpecsAdapterHandle {
    DefaultHttp(Arc<StatsigHttpSpecsAdapter>),
    Configured(Arc<StatsigCustomizedSpecsAdapter>),
    Provided(Arc<dyn SpecsAdapter>),
}

impl SpecsAdapterHandle {
    pub(super) fn initialize(&self, store: Arc<SpecStore>) {
        match self {
            Self::DefaultHttp(adapter) => adapter.initialize_spec_store(store),
            Self::Configured(adapter) => adapter.initialize_spec_store(store),
            Self::Provided(adapter) => adapter.initialize(store),
        }
    }

    pub(super) fn clone_adapter(&self) -> Arc<dyn SpecsAdapter> {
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
