//! Dynamic-config getters and lazy dependency hydration.

use super::{
    Arc, AsyncDynamicConfigTimer, Duration, DynamicConfig, DynamicConfigEvaluationOptions,
    EnqueueConfigExpoOp, EnqueueExposureOp, ErrorBoundaryEvent, EvaluationDetails, Evaluator,
    EvaluatorContext, EvaluatorResult, ExposureTrigger, HashMap, HydrationCmabDraws, Instant,
    InternedString, LazyConfigContinuation, LazyIdListLoadOutcome, LazyIdListLoadStatus,
    MetricType, MissingIdList, ObservabilityEvent, PreparedUser, Recognition, SpecStoreData,
    SpecType, Statsig, StatsigErr, StatsigUser, StatsigUserInternal, TAG, Utc, local_id_lists,
    log_d, log_error_to_statsig_and_console, make_dynamic_config, remote_id_lists,
    result_to_dynamic_config_eval,
};

pub(crate) const LAZY_DYNAMIC_CONFIG_SYNC_TIMEOUT: Duration = Duration::from_millis(30);

const MAX_LAZY_DYNAMIC_CONFIG_RESOLUTION_ATTEMPTS: usize = 16;

pub(super) struct DynamicConfigEvaluationState {
    pub(super) required_targets: Vec<InternedString>,
    pub(super) local_wait: local_id_lists::LocalIdListWait,
    pub(super) remote_answers: remote_id_lists::RemoteIdListAnswers,
    pub(super) cmab_draws: Option<HydrationCmabDraws>,
    pub(super) continuation: Option<DynamicConfigEvaluationContinuation>,
}

type RemoteRevisionSnapshot = Option<Arc<HashMap<String, remote_id_lists::ObservedList>>>;

pub(super) struct DynamicConfigEvaluationContinuation {
    pub(super) data: Arc<SpecStoreData>,
    pub(super) status: LazyIdListLoadStatus,
    pub(super) remote_revisions: RemoteRevisionSnapshot,
    pub(super) evaluator: LazyConfigContinuation,
}

impl DynamicConfigEvaluationState {
    pub(super) fn new(can_hydrate: bool, local_wait_timeout: Duration) -> Self {
        Self {
            required_targets: Vec::new(),
            remote_answers: Default::default(),
            cmab_draws: can_hydrate.then(HydrationCmabDraws::default),
            continuation: None,
            local_wait: if can_hydrate {
                local_id_lists::LocalIdListWait::for_hydration(local_wait_timeout)
            } else {
                local_id_lists::LocalIdListWait::new(local_wait_timeout)
            },
        }
    }

    pub(super) fn take_continuation(
        &mut self,
        load: &mut LazyIdListLoadOutcome,
        remote_revisions: &RemoteRevisionSnapshot,
    ) -> Option<LazyConfigContinuation> {
        let saved = self.continuation.take()?;
        // Hydration fills the pinned snapshot's deferred slot. A new snapshot
        // or list revision may change an earlier decision, so restart then.
        let same_remote = match (&saved.remote_revisions, remote_revisions) {
            (Some(previous), Some(current)) => Arc::ptr_eq(previous, current),
            (None, None) => true,
            _ => false,
        };
        if !Arc::ptr_eq(&saved.data.snapshot, &load.data.snapshot)
            || std::mem::discriminant(&saved.status) != std::mem::discriminant(&load.status)
            || !same_remote
        {
            return None;
        }
        let same_local = Arc::ptr_eq(&saved.data.id_lists, &load.data.id_lists)
            || (saved.data.id_lists.len() == load.data.id_lists.len()
                && saved.data.id_lists.iter().all(|(name, previous)| {
                    load.data.id_lists.get(name).is_some_and(|current| {
                        Arc::ptr_eq(&previous.ids, &current.ids)
                            && previous.metadata.file_version() == current.metadata.file_version()
                    })
                }));
        if !same_local {
            return None;
        }
        // Retain the metadata that belongs to the completed prefix as well.
        load.data = saved.data;
        Some(saved.evaluator)
    }

    pub(super) fn save_continuation(
        &mut self,
        load: &LazyIdListLoadOutcome,
        context: &mut EvaluatorContext<'_>,
        remote_revisions: RemoteRevisionSnapshot,
    ) {
        self.continuation = context.lazy_config_continuation.take().map(|evaluator| {
            DynamicConfigEvaluationContinuation {
                data: Arc::clone(&load.data),
                status: load.status,
                remote_revisions,
                evaluator,
            }
        });
        // Retain the full selected chain, including inline delegates. Removing
        // any dependency while a getter is waiting must remain unavailable.
        for name in context
            .lazy_dynamic_config_targets
            .take()
            .unwrap_or_default()
        {
            if !self.required_targets.contains(&name) {
                self.required_targets.push(name);
            }
        }
    }
}

pub(super) struct DynamicConfigEvaluationOutcome {
    pub(super) details: EvaluationDetails,
    pub(super) evaluation: Option<EvaluatorResult>,
    // Retain the snapshot until the returnable has been consumed by the caller.
    pub(super) data: Arc<SpecStoreData>,
}

impl DynamicConfigEvaluationOutcome {
    fn unavailable(data: Arc<SpecStoreData>) -> Self {
        Self {
            details: data.unavailable_details(),
            evaluation: None,
            data,
        }
    }
}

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

    pub(super) fn get_dynamic_config_for_internal_user(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
    ) -> DynamicConfig {
        if self.options.lazy_dynamic_configs_enabled() {
            let outcome = self.wait_for_dynamic_config_evaluation(
                user_internal,
                dynamic_config_name,
                options.disable_exposure_logging,
                true,
            );
            let data = Arc::clone(&outcome.data);
            return self.finish_dynamic_config_evaluation(
                &user_internal.with_snapshot(&data.snapshot),
                dynamic_config_name,
                options.disable_exposure_logging,
                Self::dynamic_config_from_outcome(dynamic_config_name, outcome),
            );
        }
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

    pub(super) fn finish_dynamic_config_evaluation(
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

    pub(super) fn dynamic_config_from_outcome(
        config_name: &str,
        outcome: DynamicConfigEvaluationOutcome,
    ) -> DynamicConfig {
        let _data = outcome.data;
        let evaluation = outcome
            .evaluation
            .map(|mut result| result_to_dynamic_config_eval(config_name, &mut result));
        make_dynamic_config(config_name, evaluation, outcome.details)
    }

    pub(super) fn unavailable_dynamic_config_outcome(&self) -> DynamicConfigEvaluationOutcome {
        DynamicConfigEvaluationOutcome::unavailable(self.spec_store.load_data())
    }

    pub(super) fn wait_for_dynamic_config_evaluation(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        config_name: &str,
        disable_exposure_logging: bool,
        include_local_override: bool,
    ) -> DynamicConfigEvaluationOutcome {
        let mut state = DynamicConfigEvaluationState::new(
            self.options.lazy_dynamic_configs_enabled(),
            self.lazy_id_list_load_timeout,
        );
        let (outcome, pending) = self.evaluate_lazy_dynamic_config_sync_attempt(
            user_internal,
            config_name,
            disable_exposure_logging,
            include_local_override,
            &mut state,
        );
        let Some(mut pending) = pending else {
            // Ready values keep the ordinary evaluation fast path: no clock,
            // background task, wait handle, or wait telemetry.
            return outcome;
        };
        let started = Instant::now();
        let deadline = user_internal
            .dynamic_config_deadline
            .unwrap_or(started + LAZY_DYNAMIC_CONFIG_SYNC_TIMEOUT);
        drop(outcome);
        for _ in 0..MAX_LAZY_DYNAMIC_CONFIG_RESOLUTION_ATTEMPTS {
            // The version owns this shared job; this caller only waits on its
            // completion and never spawns a waiter.
            match self
                .spec_store
                .wait_for_dynamic_config_load_sync(pending.as_str(), deadline)
            {
                Ok(Some(())) => {}
                Err(_) => {
                    self.record_dynamic_config_sync_wait("unavailable", started.elapsed());
                    return self.unavailable_dynamic_config_outcome();
                }
                Ok(None) => {
                    self.record_dynamic_config_sync_wait("timeout", started.elapsed());
                    return self.unavailable_dynamic_config_outcome();
                }
            }
            let (outcome, next) = self.evaluate_lazy_dynamic_config_sync_attempt(
                user_internal,
                config_name,
                disable_exposure_logging,
                include_local_override,
                &mut state,
            );
            let Some(next) = next else {
                let label = if outcome.details.is_blob_unavailable() {
                    "unavailable"
                } else {
                    "loaded"
                };
                self.record_dynamic_config_sync_wait(label, started.elapsed());
                return outcome;
            };
            pending = next;
        }
        self.record_dynamic_config_sync_wait("unavailable", started.elapsed());
        self.unavailable_dynamic_config_outcome()
    }

    pub(super) fn record_dynamic_config_sync_wait(&self, outcome: &str, elapsed: Duration) {
        let tags = Some(HashMap::from([("outcome".to_owned(), outcome.to_owned())]));
        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Increment,
            "lazy_dynamic_config_sync.count".to_owned(),
            1.0,
            tags.clone(),
        ));
        self.ops_stats.log(ObservabilityEvent::new_event(
            MetricType::Dist,
            "lazy_dynamic_config_sync.latency".to_owned(),
            elapsed.as_secs_f64() * 1000.0,
            tags,
        ));
    }

    pub(super) fn evaluate_lazy_dynamic_config_sync_attempt(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        config_name: &str,
        disable_exposure_logging: bool,
        include_local_override: bool,
        state: &mut DynamicConfigEvaluationState,
    ) -> (DynamicConfigEvaluationOutcome, Option<InternedString>) {
        let mut load = self.ensure_spec_id_lists_with_wait(
            config_name,
            &SpecType::DynamicConfig,
            &mut state.local_wait,
        );
        let (remote_revisions, continuation) =
            match self.prepare_lazy_dynamic_config_attempt(&mut load, state) {
                Ok(prepared) => prepared,
                Err(data) => return (DynamicConfigEvaluationOutcome::unavailable(data), None),
            };
        let data = &load.data;
        let mut context = self.create_standard_eval_context(
            user_internal,
            data,
            include_local_override,
            load.status.has_unresolved_lists(),
        );
        context.lazy_dynamic_config_targets = Some(Vec::new());
        let recognition = Self::evaluate_lazy_dynamic_config_step(
            &mut context,
            &load,
            config_name,
            state,
            continuation,
        );
        self.finish_lazy_dynamic_config_attempt(
            &load,
            context,
            recognition,
            disable_exposure_logging,
            state,
            remote_revisions,
        )
    }

    // Both getters validate the saved path against the same published inputs.
    // Waiting for local lists remains with the caller, before this shared step.
    fn prepare_lazy_dynamic_config_attempt(
        &self,
        load: &mut LazyIdListLoadOutcome,
        state: &mut DynamicConfigEvaluationState,
    ) -> Result<(RemoteRevisionSnapshot, Option<LazyConfigContinuation>), Arc<SpecStoreData>> {
        if state
            .required_targets
            .iter()
            .any(|name| load.data.snapshot.dynamic_configs.get(name).is_none())
        {
            return Err(Arc::clone(&load.data));
        }
        let remote_revisions = self.dynamic_config_remote_revisions();
        let continuation = state.take_continuation(load, &remote_revisions);
        Ok((remote_revisions, continuation))
    }

    // Callers choose synchronous or asynchronous membership waiting, while the
    // evaluation and preservation of completed observations use one path.
    fn evaluate_lazy_dynamic_config_step(
        context: &mut EvaluatorContext<'_>,
        load: &LazyIdListLoadOutcome,
        config_name: &str,
        state: &mut DynamicConfigEvaluationState,
        continuation: Option<LazyConfigContinuation>,
    ) -> Result<Recognition, StatsigErr> {
        if let Some(session) = context.remote_id_lists.as_mut() {
            session.restore_answers(std::mem::take(&mut state.remote_answers));
        }
        context.missing_id_list = MissingIdList::UseSpecDefault;
        context.hydration_cmab_draws = state.cmab_draws.take();
        let recognition = if let Some(continuation) = continuation {
            Evaluator::resume(context, continuation)
        } else {
            if let Some(draws) = context.hydration_cmab_draws.as_mut() {
                draws.prepare(&load.data.snapshot);
            }
            Evaluator::evaluate(context, config_name, &SpecType::DynamicConfig)
        };
        state.cmab_draws = context.hydration_cmab_draws.take();
        recognition
    }

    pub(super) fn dynamic_config_remote_revisions(&self) -> RemoteRevisionSnapshot {
        if !self.options.lazy_dynamic_configs_enabled() {
            return None;
        }
        self.remote_id_list_resolver
            .as_ref()
            .map(|resolver| resolver.revisions.snapshot())
    }

    pub(super) async fn resolve_dynamic_config_evaluation(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        config_name: &str,
        disable_exposure_logging: bool,
        include_local_override: bool,
        timing: &mut Option<AsyncDynamicConfigTimer<'_>>,
    ) -> DynamicConfigEvaluationOutcome {
        let mut state = DynamicConfigEvaluationState::new(
            self.options.lazy_dynamic_configs_enabled(),
            self.lazy_id_list_load_timeout,
        );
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
            // Resume the suspended evaluation when its inputs are still current.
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

    pub(super) async fn evaluate_lazy_dynamic_config_attempt(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        config_name: &str,
        disable_exposure_logging: bool,
        include_local_override: bool,
        state: &mut DynamicConfigEvaluationState,
    ) -> (DynamicConfigEvaluationOutcome, Option<InternedString>) {
        let can_resume = self.options.lazy_dynamic_configs_enabled();
        let mut load = self
            .ensure_spec_id_lists_async(
                config_name,
                &SpecType::DynamicConfig,
                &mut state.local_wait,
            )
            .await;
        loop {
            let (remote_revisions, continuation) =
                match self.prepare_lazy_dynamic_config_attempt(&mut load, state) {
                    Ok(prepared) => prepared,
                    Err(data) => return (DynamicConfigEvaluationOutcome::unavailable(data), None),
                };
            let data = Arc::clone(&load.data);
            // Keep evaluator callbacks and other non-Send context state inside
            // this synchronous scope; only the membership session crosses await.
            let mut remote = {
                let mut context = self.create_standard_eval_context(
                    user_internal,
                    &data,
                    include_local_override,
                    load.status.has_unresolved_lists(),
                );
                if let Some(session) = context.remote_id_lists.as_mut() {
                    session.enable_async_wait();
                }
                context.lazy_dynamic_config_targets = can_resume.then(Vec::new);
                let recognition = Self::evaluate_lazy_dynamic_config_step(
                    &mut context,
                    &load,
                    config_name,
                    state,
                    continuation,
                );
                if recognition.is_ok()
                    && context
                        .remote_id_lists
                        .as_ref()
                        .is_some_and(|session| session.has_pending())
                {
                    // Evaluate all independent membership conditions before
                    // awaiting their requests together. A reply can change the
                    // selected route, so discard this tentative checkpoint and
                    // its dependencies with the context.
                    context.remote_id_lists.take()
                } else {
                    return self.finish_lazy_dynamic_config_attempt(
                        &load,
                        context,
                        recognition,
                        disable_exposure_logging,
                        state,
                        remote_revisions,
                    );
                }
            };
            if let Some(session) = remote.as_mut() {
                session.resolve_pending().await;
            }
            if let Some(session) = remote {
                state.remote_answers = session.into_answers();
            }
            if can_resume {
                // Validate saved decisions against inputs published during the
                // wait. Disabled instances retain their original pinned load.
                load = self
                    .ensure_spec_id_lists_async(
                        config_name,
                        &SpecType::DynamicConfig,
                        &mut state.local_wait,
                    )
                    .await;
            }
        }
    }

    pub(super) fn finish_lazy_dynamic_config_attempt(
        &self,
        load: &LazyIdListLoadOutcome,
        mut context: EvaluatorContext<'_>,
        recognition: Result<Recognition, StatsigErr>,
        disable_exposure_logging: bool,
        state: &mut DynamicConfigEvaluationState,
        remote_revisions: RemoteRevisionSnapshot,
    ) -> (DynamicConfigEvaluationOutcome, Option<InternedString>) {
        let data = Arc::clone(&load.data);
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
            state.save_continuation(load, &mut context, remote_revisions);
            if let Some(session) = context.remote_id_lists.take() {
                state.remote_answers = session.into_answers();
            }
            if !state.required_targets.contains(&pending) {
                state.required_targets.push(pending.clone());
            }
            return (
                DynamicConfigEvaluationOutcome::unavailable(data),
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
        self.report_nested_experiment_evaluations(&data, &mut context, disable_exposure_logging);
        (
            DynamicConfigEvaluationOutcome {
                details,
                evaluation: Some(context.result),
                data,
            },
            None,
        )
    }

    pub(super) fn get_dynamic_config_impl(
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
}
