//! Shared evaluation contexts, execution, and result reporting.

use super::{
    Arc, ClientInitResponseOptions, ErrorBoundaryEvent, EvaluationDetails, Evaluator,
    EvaluatorContext, EvaluatorResult, IdListResolution, InternedString, LazyIdListLoadOutcome,
    LazyIdListLoadStatus, MissingIdList, Recognition, SdkEvent, SpecStoreData, SpecType, Statsig,
    StatsigErr, StatsigUserInternal, TAG, log_error_to_statsig_and_console,
    mark_partial_id_list_evaluation, result_to_experiment_eval, select_app_id_for_gcir,
};

impl Statsig {
    pub(super) fn create_standard_eval_context<'a>(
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
        // Runtime mode takes precedence so a rollback also works if both flags are set.
        context.stop_after_rule_failure = if self.runtime_stop_after_rule_failure {
            data.stop_after_rule_failure_enabled()
        } else {
            self.stop_after_rule_failure
        };
        context
    }

    pub(super) fn create_gcir_eval_context<'a>(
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

    pub(super) fn evaluate_spec_raw<const MANUAL_EXPOSURE: bool>(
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

    pub(super) fn evaluate_spec_raw_with_include_local_override<const MANUAL_EXPOSURE: bool>(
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

    pub(super) fn evaluate_in_context<const MANUAL_EXPOSURE: bool>(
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

    pub(super) fn report_nested_experiment_evaluations(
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

    pub(super) fn evaluate_with_details(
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

    pub(super) fn evaluation_details(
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
}
