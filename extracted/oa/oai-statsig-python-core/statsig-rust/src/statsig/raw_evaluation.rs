//! Raw evaluations and delayed exposures for the language bindings.
use super::{DynamicConfigEvaluationOutcome, Statsig, TAG};
use crate::evaluation::evaluation_data::{RuleRef, SpecView};
use crate::evaluation::evaluation_details::EvaluationDetails;
use crate::evaluation::evaluator::SpecType;
use crate::evaluation::evaluator_result::EvaluatorResult;
use crate::event_logging::event_logger::ExposureTrigger;
use crate::event_logging::event_queue::queued_expo::BorrowedLayerParamExposureOp;
use crate::event_logging::event_queue::queued_expo::EnqueueExposureOp;
use crate::interned_string::InternedString;
use crate::observability::dynamic_config_getter_timing::AsyncDynamicConfigTimer;
use crate::persistent_storage::persistent_values_manager::PersistentValuesManager;
use crate::spec_store::SpecStoreData;
use crate::statsig_core_api_options::{
    DynamicConfigEvaluationOptions, ExperimentEvaluationOptions, FeatureGateEvaluationOptions,
    LayerEvaluationOptions,
};
use crate::statsig_types::{
    BulkDynamicConfigEvaluation, BulkEvaluationCommonFields, BulkEvaluationOptions,
    BulkEvaluationResponse, BulkExperimentEvaluation, BulkFeatureGateEvaluation,
    BulkLayerEvaluation, ResolvedBulkEvaluationOptions,
};
use crate::statsig_types_raw::{DynamicConfigRaw, ExperimentRaw, FeatureGateRaw, LayerRaw};
use crate::user::StatsigUserInternal;
use crate::{StatsigUser, log_d, log_e};
use serde_json::Value;
use std::collections::HashMap;
use std::sync::Arc;

enum RawExposureLogging {
    Immediate,
    Delayed,
}

type TypedConfigRevision = (String, Option<u32>, Option<String>);

struct RawDynamicConfigOptions {
    include_local_override: bool,
    exposure_logging: RawExposureLogging,
    allow_packaged_fallback: bool,
}

struct RawExperimentExposureOptions {
    include_local_override: bool,
    exposure_logging: RawExposureLogging,
    exposure_metadata: Option<HashMap<String, Value>>,
}

impl Statsig {
    pub fn use_raw_feature_gate_with_delayed_exposure<T>(
        &self,
        user: &StatsigUser,
        gate_name: &str,
        callback: impl FnOnce(&FeatureGateRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_feature_gate_with_delayed_exposure_with_options(
            user, gate_name, true, callback,
        )
    }

    pub fn use_raw_feature_gate_with_delayed_exposure_with_options<T>(
        &self,
        user: &StatsigUser,
        gate_name: &str,
        include_local_override: bool,
        callback: impl FnOnce(&FeatureGateRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_feature_gate_impl(
            &user_internal,
            gate_name,
            FeatureGateEvaluationOptions::default(),
            include_local_override,
            RawExposureLogging::Delayed,
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_feature_gate_with_delayed_exposure_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        gate_name: &str,
        include_local_override: bool,
        callback: impl FnOnce(&FeatureGateRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_feature_gate_impl(
            user_internal,
            gate_name,
            FeatureGateEvaluationOptions::default(),
            include_local_override,
            RawExposureLogging::Delayed,
            callback,
        )
    }

    pub fn use_raw_feature_gate_with_options<T>(
        &self,
        user: &StatsigUser,
        gate_name: &str,
        options: FeatureGateEvaluationOptions,
        callback: impl FnOnce(&FeatureGateRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_feature_gate_with_options_for_internal_user(
            &user_internal,
            gate_name,
            options,
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_feature_gate_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        gate_name: &str,
        options: FeatureGateEvaluationOptions,
        callback: impl FnOnce(&FeatureGateRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        self.use_raw_feature_gate_impl(
            user_internal,
            gate_name,
            options,
            true,
            RawExposureLogging::Immediate,
            callback,
        )
        .0
    }

    fn use_raw_feature_gate_impl<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        gate_name: &str,
        options: FeatureGateEvaluationOptions,
        include_local_override: bool,
        exposure_logging: RawExposureLogging,
        callback: impl FnOnce(&FeatureGateRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        use crate::evaluation::evaluator_result::result_to_gate_raw;

        let interned_gate_name = InternedString::from_str_ref(gate_name);
        let load = self.ensure_spec_id_lists(gate_name, &SpecType::Gate);
        let (details, evaluation, _, data) = self
            .evaluate_spec_raw_with_include_local_override::<false>(
                user_internal,
                gate_name,
                &SpecType::Gate,
                None,
                include_local_override,
                Some(load),
            );
        let user_internal = &user_internal.with_snapshot(&data.snapshot);

        let raw = result_to_gate_raw(gate_name, &details, evaluation.as_ref());
        let result = callback(&raw);

        self.emit_gate_evaluated_parts(gate_name, details.reason.as_str(), evaluation.as_ref());

        let token = match exposure_logging {
            RawExposureLogging::Immediate => {
                if options.disable_exposure_logging {
                    log_d!(TAG, "Exposure logging is disabled for gate {}", gate_name);
                    self.event_logger.increment_non_exposure_checks(gate_name);
                    None
                } else {
                    self.event_logger.enqueue(EnqueueExposureOp::gate_exposure(
                        user_internal,
                        &interned_gate_name,
                        ExposureTrigger::Auto,
                        details,
                        evaluation,
                    ));
                    None
                }
            }
            RawExposureLogging::Delayed => self
                .event_logger
                .prepare_event(EnqueueExposureOp::gate_exposure(
                    user_internal,
                    &interned_gate_name,
                    ExposureTrigger::Auto,
                    details,
                    evaluation,
                ))
                .map(|prepared| self.delayed_exposure_store.insert_prepared(prepared)),
        };

        (result, token)
    }

    pub fn use_raw_dynamic_config_with_delayed_exposure<T>(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
        callback: impl FnOnce(&DynamicConfigRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_dynamic_config_with_delayed_exposure_with_options(
            user,
            dynamic_config_name,
            true,
            callback,
        )
    }

    pub fn use_raw_dynamic_config_with_delayed_exposure_with_options<T>(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
        include_local_override: bool,
        callback: impl FnOnce(&DynamicConfigRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_dynamic_config_impl(
            &user_internal,
            dynamic_config_name,
            DynamicConfigEvaluationOptions::default(),
            RawDynamicConfigOptions {
                include_local_override,
                exposure_logging: RawExposureLogging::Delayed,
                allow_packaged_fallback: false,
            },
            |raw, _, _, _| callback(raw),
        )
    }

    #[doc(hidden)]
    pub fn use_raw_dynamic_config_with_delayed_exposure_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        include_local_override: bool,
        callback: impl FnOnce(&DynamicConfigRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_dynamic_config_impl(
            user_internal,
            dynamic_config_name,
            DynamicConfigEvaluationOptions::default(),
            RawDynamicConfigOptions {
                include_local_override,
                exposure_logging: RawExposureLogging::Delayed,
                allow_packaged_fallback: false,
            },
            |raw, _, _, _| callback(raw),
        )
    }

    pub async fn use_raw_dynamic_config_with_options_async<T>(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
        callback: impl FnOnce(&DynamicConfigRaw<'_>) -> T,
    ) -> T {
        self.output_policy
            .scope(async {
                let timing = self.dynamic_config_getter_timing.start(&self.ops_stats);
                let user_internal = self.internalize_user(user);
                self.use_raw_dynamic_config_async_impl(
                    &user_internal,
                    dynamic_config_name,
                    options,
                    RawDynamicConfigOptions {
                        include_local_override: true,
                        exposure_logging: RawExposureLogging::Immediate,
                        allow_packaged_fallback: false,
                    },
                    |raw, _, _, _| callback(raw),
                    timing,
                )
                .await
            })
            .await
    }

    #[doc(hidden)]
    pub async fn use_raw_dynamic_config_with_options_for_internal_user_async<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
        callback: impl FnOnce(&DynamicConfigRaw<'_>) -> T,
    ) -> T {
        self.output_policy
            .scope(async {
                let timing = self.dynamic_config_getter_timing.start(&self.ops_stats);
                self.use_raw_dynamic_config_async_impl(
                    user_internal,
                    dynamic_config_name,
                    options,
                    RawDynamicConfigOptions {
                        include_local_override: true,
                        exposure_logging: RawExposureLogging::Immediate,
                        allow_packaged_fallback: false,
                    },
                    |raw, _, _, _| callback(raw),
                    timing,
                )
                .await
            })
            .await
    }

    // Both raw entry points pass their own timer so user preparation is included
    // where applicable, without counting delegating entry points twice.
    async fn use_raw_dynamic_config_async_impl<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
        raw_options: RawDynamicConfigOptions,
        callback: impl FnOnce(
            &DynamicConfigRaw<'_>,
            &SpecStoreData,
            Option<&EvaluatorResult>,
            bool,
        ) -> T,
        mut timing: Option<AsyncDynamicConfigTimer<'_>>,
    ) -> T {
        let result = if !self.options.lazy_dynamic_configs_enabled()
            && self.remote_id_list_resolver.is_none()
            && self.options.lazy_load_id_lists != Some(true)
        {
            self.use_raw_dynamic_config_impl(
                user_internal,
                dynamic_config_name,
                options,
                raw_options,
                |raw, data, evaluation, eligible| {
                    if let Some(timing) = timing.as_mut() {
                        timing.set_evaluation_details(raw.details);
                    }
                    callback(raw, data, evaluation, eligible)
                },
            )
            .0
        } else {
            let outcome = self
                .resolve_dynamic_config_evaluation(
                    user_internal,
                    dynamic_config_name,
                    options.disable_exposure_logging,
                    raw_options.include_local_override,
                    &mut timing,
                )
                .await;
            if let Some(timing) = timing.as_mut() {
                timing.set_evaluation_details(&outcome.details);
            }
            self.finish_raw_dynamic_config_evaluation(
                user_internal,
                dynamic_config_name,
                options,
                raw_options,
                outcome,
                callback,
            )
            .0
        };
        if let Some(timing) = timing.as_mut() {
            timing.complete();
        }
        result
    }

    pub fn use_raw_dynamic_config_with_options<T>(
        &self,
        user: &StatsigUser,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
        callback: impl FnOnce(&DynamicConfigRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_dynamic_config_with_options_for_internal_user(
            &user_internal,
            dynamic_config_name,
            options,
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_dynamic_config_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
        callback: impl FnOnce(&DynamicConfigRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        self.use_raw_dynamic_config_impl(
            user_internal,
            dynamic_config_name,
            options,
            RawDynamicConfigOptions {
                include_local_override: true,
                exposure_logging: RawExposureLogging::Immediate,
                allow_packaged_fallback: false,
            },
            |raw, _, _, _| callback(raw),
        )
        .0
    }

    fn use_raw_dynamic_config_impl<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
        raw_options: RawDynamicConfigOptions,
        callback: impl FnOnce(
            &DynamicConfigRaw<'_>,
            &SpecStoreData,
            Option<&EvaluatorResult>,
            bool,
        ) -> T,
    ) -> (T, Option<String>) {
        if self.options.lazy_dynamic_configs_enabled() {
            let outcome = self.wait_for_dynamic_config_evaluation(
                user_internal,
                dynamic_config_name,
                options.disable_exposure_logging,
                raw_options.include_local_override,
            );
            return self.finish_raw_dynamic_config_evaluation(
                user_internal,
                dynamic_config_name,
                options,
                raw_options,
                outcome,
                callback,
            );
        }
        let disable_exposure_logging = options.disable_exposure_logging;
        let load = self.ensure_spec_id_lists(dynamic_config_name, &SpecType::DynamicConfig);
        let (details, evaluation, _, data) = self
            .evaluate_spec_raw_with_include_local_override::<false>(
                user_internal,
                dynamic_config_name,
                &SpecType::DynamicConfig,
                Some(disable_exposure_logging),
                raw_options.include_local_override,
                Some(load),
            );

        self.finish_raw_dynamic_config_evaluation(
            user_internal,
            dynamic_config_name,
            options,
            raw_options,
            DynamicConfigEvaluationOutcome {
                details,
                evaluation,
                data,
            },
            callback,
        )
    }

    fn finish_raw_dynamic_config_evaluation<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        dynamic_config_name: &str,
        options: DynamicConfigEvaluationOptions,
        raw_options: RawDynamicConfigOptions,
        outcome: DynamicConfigEvaluationOutcome,
        callback: impl FnOnce(
            &DynamicConfigRaw<'_>,
            &SpecStoreData,
            Option<&EvaluatorResult>,
            bool,
        ) -> T,
    ) -> (T, Option<String>) {
        use crate::evaluation::evaluator_result::result_to_dynamic_config_raw;
        let DynamicConfigEvaluationOutcome {
            details,
            evaluation,
            data,
        } = outcome;
        let user_internal = &user_internal.with_snapshot(&data.snapshot);
        let interned_dynamic_config_name = InternedString::from_str_ref(dynamic_config_name);
        let disable_exposure_logging = options.disable_exposure_logging;
        let raw = result_to_dynamic_config_raw(dynamic_config_name, &details, evaluation.as_ref());
        // Accepted snapshots, including empty ones, retain their receipt time across failures.
        let packaged_fallback_eligible = raw_options.allow_packaged_fallback
            && data.time_received_at.is_none()
            && raw.value.is_none()
            && evaluation
                .as_ref()
                .is_some_and(|result| !result.unsupported && result.override_reason.is_none());
        let result = callback(&raw, &data, evaluation.as_ref(), packaged_fallback_eligible);

        if !packaged_fallback_eligible {
            self.emit_dynamic_config_evaluated_parts(
                dynamic_config_name,
                details.reason.as_str(),
                evaluation.as_ref(),
            );
        }

        let token = match raw_options.exposure_logging {
            RawExposureLogging::Immediate => {
                if packaged_fallback_eligible {
                    None
                } else if disable_exposure_logging {
                    log_d!(
                        TAG,
                        "Exposure logging is disabled for Dynamic Config {}",
                        dynamic_config_name
                    );
                    self.event_logger
                        .increment_non_exposure_checks(dynamic_config_name);
                    None
                } else {
                    self.event_logger
                        .enqueue(EnqueueExposureOp::dynamic_config_exposure(
                            user_internal,
                            &interned_dynamic_config_name,
                            ExposureTrigger::Auto,
                            details,
                            evaluation,
                        ));
                    None
                }
            }
            RawExposureLogging::Delayed => self
                .event_logger
                .prepare_event(EnqueueExposureOp::dynamic_config_exposure(
                    user_internal,
                    &interned_dynamic_config_name,
                    ExposureTrigger::Auto,
                    details,
                    evaluation,
                ))
                .map(|prepared| self.delayed_exposure_store.insert_prepared(prepared)),
        };

        (result, token)
    }

    #[doc(hidden)]
    pub fn typed_config_updates(&self) -> Arc<crate::ConfigUpdates> {
        self.spec_store.config_updates()
    }

    #[doc(hidden)]
    pub fn use_typed_config<T>(
        &self,
        user: &StatsigUserInternal<'_, '_>,
        name: &str,
        options: DynamicConfigEvaluationOptions,
        callback: impl FnOnce(
            &DynamicConfigRaw<'_>,
            &str,
            &[(String, Option<u32>, Option<String>)],
        ) -> T,
    ) -> T {
        self.use_typed_config_with_packaged_fallback(
            user,
            name,
            options,
            false,
            |raw, source, revisions, _, _| callback(raw, source, revisions),
        )
    }

    /// Private binding entry point. Eligibility and exposure suppression use the
    /// same pinned snapshot; the tier follows normal rule evaluation precedence.
    /// Bindings load packaged resources after this returns.
    #[doc(hidden)]
    pub fn use_typed_config_with_packaged_fallback<T>(
        &self,
        user: &StatsigUserInternal<'_, '_>,
        name: &str,
        options: DynamicConfigEvaluationOptions,
        allow_packaged_fallback: bool,
        callback: impl FnOnce(
            &DynamicConfigRaw<'_>,
            &str,
            &[(String, Option<u32>, Option<String>)],
            bool,
            Option<String>,
        ) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        self.use_raw_dynamic_config_impl(
            user,
            name,
            options,
            RawDynamicConfigOptions {
                include_local_override: true,
                exposure_logging: RawExposureLogging::Immediate,
                allow_packaged_fallback,
            },
            |raw, data, evaluation, eligible| {
                let (source, revisions) =
                    Self::collect_typed_config_metadata(name, data, evaluation);
                let tier = self.typed_config_fallback_tier(user, data, eligible);
                callback(raw, &source, &revisions, eligible, tier)
            },
        )
        .0
    }

    /// Await the shared resolver and consume typed value, metadata, and fallback
    /// eligibility from its pinned evaluation. No second evaluation is performed.
    #[doc(hidden)]
    pub async fn use_typed_config_with_packaged_fallback_async<T>(
        &self,
        user: &StatsigUserInternal<'_, '_>,
        name: &str,
        options: DynamicConfigEvaluationOptions,
        allow_packaged_fallback: bool,
        callback: impl FnOnce(
            &DynamicConfigRaw<'_>,
            &str,
            &[TypedConfigRevision],
            bool,
            Option<String>,
        ) -> T,
    ) -> T {
        self.output_policy
            .scope(async {
                let timing = self.dynamic_config_getter_timing.start(&self.ops_stats);
                self.use_raw_dynamic_config_async_impl(
                    user,
                    name,
                    options,
                    RawDynamicConfigOptions {
                        include_local_override: true,
                        exposure_logging: RawExposureLogging::Immediate,
                        allow_packaged_fallback,
                    },
                    |raw, data, evaluation, eligible| {
                        let (source, revisions) =
                            Self::collect_typed_config_metadata(name, data, evaluation);
                        let tier = self.typed_config_fallback_tier(user, data, eligible);
                        callback(raw, &source, &revisions, eligible, tier)
                    },
                    timing,
                )
                .await
            })
            .await
    }

    fn typed_config_fallback_tier(
        &self,
        user: &StatsigUserInternal<'_, '_>,
        data: &SpecStoreData,
        eligible: bool,
    ) -> Option<String> {
        if !eligible {
            return None;
        }
        let explicit_tier = user
            .statsig_environment()
            .and_then(|environment| environment.get("tier"))
            .or_else(|| self.statsig_environment.as_ref()?.get("tier"));
        match explicit_tier {
            Some(value) => value
                .string_value
                .as_ref()
                .map(|tier| tier.value.to_string()),
            None => data.snapshot.default_environment.clone(),
        }
    }

    fn collect_typed_config_metadata(
        name: &str,
        data: &SpecStoreData,
        evaluation: Option<&EvaluatorResult>,
    ) -> (String, Vec<TypedConfigRevision>) {
        let source = evaluation
            .and_then(|result| result.override_reason)
            .map(str::to_string)
            .unwrap_or_else(|| data.source.to_string());
        let mut revisions = Vec::new();
        for spec_name in [
            Some(name),
            evaluation.and_then(|result| result.override_config_name.as_deref()),
            evaluation.and_then(|result| result.config_delegate.as_deref()),
        ]
        .into_iter()
        .flatten()
        {
            if revisions.iter().any(|(seen, _, _)| seen == spec_name) {
                continue;
            }
            if let Some(spec) = data
                .snapshot
                .dynamic_configs
                .get(&InternedString::from_str_ref(spec_name))
            {
                let view = spec.view();
                revisions.push((
                    spec_name.to_string(),
                    view.version(),
                    view.checksum()
                        .map(|checksum| checksum.as_str().to_string()),
                ));
            }
        }
        (source, revisions)
    }

    pub fn get_raw_experiment_by_group_name(
        &self,
        experiment_name: &str,
        group_name: &str,
    ) -> String {
        let _output_scope = self.output_policy.enter();
        self.get_experiment_by_group_name_impl(
            experiment_name,
            group_name,
            |spec, rule, details| {
                experiment_group_to_raw_json(experiment_name, spec, rule, details)
            },
        )
    }

    pub fn get_raw_experiment_by_group_id_advanced(
        &self,
        experiment_name: &str,
        group_id: &str,
    ) -> String {
        let _output_scope = self.output_policy.enter();
        self.get_experiment_by_group_id_advanced_impl(
            experiment_name,
            group_id,
            |spec, rule, details| {
                experiment_group_to_raw_json(experiment_name, spec, rule, details)
            },
        )
    }

    pub fn use_raw_experiment_with_delayed_exposure<T>(
        &self,
        user: &StatsigUser,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
        callback: impl FnOnce(&ExperimentRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_experiment_with_delayed_exposure_with_options(
            user,
            experiment_name,
            options,
            true,
            callback,
        )
    }

    pub fn use_raw_experiment_with_delayed_exposure_with_options<T>(
        &self,
        user: &StatsigUser,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
        include_local_override: bool,
        callback: impl FnOnce(&ExperimentRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_experiment_impl(
            &user_internal,
            experiment_name,
            options,
            RawExperimentExposureOptions {
                include_local_override,
                exposure_logging: RawExposureLogging::Delayed,
                exposure_metadata: None,
            },
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_experiment_with_delayed_exposure_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
        include_local_override: bool,
        callback: impl FnOnce(&ExperimentRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_experiment_impl(
            user_internal,
            experiment_name,
            options,
            RawExperimentExposureOptions {
                include_local_override,
                exposure_logging: RawExposureLogging::Delayed,
                exposure_metadata: None,
            },
            callback,
        )
    }

    pub fn use_raw_experiment_with_options<T>(
        &self,
        user: &StatsigUser,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
        callback: impl FnOnce(&ExperimentRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_experiment_with_options_for_internal_user(
            &user_internal,
            experiment_name,
            options,
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_experiment_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
        callback: impl FnOnce(&ExperimentRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        self.use_raw_experiment_with_options_for_internal_user_with_metadata(
            user_internal,
            experiment_name,
            options,
            None,
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_experiment_with_options_for_internal_user_with_metadata<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
        exposure_metadata: Option<HashMap<String, Value>>,
        callback: impl FnOnce(&ExperimentRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        self.use_raw_experiment_impl(
            user_internal,
            experiment_name,
            options,
            RawExperimentExposureOptions {
                include_local_override: true,
                exposure_logging: RawExposureLogging::Immediate,
                exposure_metadata,
            },
            callback,
        )
        .0
    }

    fn use_raw_experiment_impl<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        experiment_name: &str,
        options: ExperimentEvaluationOptions,
        exposure_options: RawExperimentExposureOptions,
        callback: impl FnOnce(&ExperimentRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        use crate::evaluation::evaluator_result::result_to_experiment_raw;

        let RawExperimentExposureOptions {
            include_local_override,
            exposure_logging,
            exposure_metadata,
        } = exposure_options;
        let interned_experiment_name = InternedString::from_str_ref(experiment_name);
        let disable_exposure_logging: bool = options.disable_exposure_logging;

        let load = self.ensure_spec_id_lists(experiment_name, &SpecType::Experiment);
        let (details, evaluation, saw_unlisted_id_list, data) = self
            .evaluate_spec_raw_with_include_local_override::<false>(
                user_internal,
                experiment_name,
                &SpecType::Experiment,
                Some(disable_exposure_logging),
                include_local_override,
                Some(load),
            );
        let user_internal = &user_internal.with_snapshot(&data.snapshot);

        let (evaluation, details) =
            PersistentValuesManager::try_apply_sticky_value_to_raw_experiment(
                &self.persistent_values_manager,
                user_internal,
                &options,
                !saw_unlisted_id_list,
                details,
                evaluation,
            );

        let raw = result_to_experiment_raw(experiment_name, &details, evaluation.as_ref());
        let result = callback(&raw);

        self.emit_experiment_evaluated_parts(
            experiment_name,
            details.reason.as_str(),
            evaluation.as_ref(),
        );

        let token = match exposure_logging {
            RawExposureLogging::Immediate => {
                if disable_exposure_logging {
                    log_d!(
                        TAG,
                        "Exposure logging is disabled for Experiment {}",
                        experiment_name
                    );
                    self.event_logger
                        .increment_non_exposure_checks(experiment_name);
                    None
                } else {
                    self.event_logger.enqueue(
                        EnqueueExposureOp::experiment_exposure(
                            user_internal,
                            &interned_experiment_name,
                            ExposureTrigger::Auto,
                            details,
                            evaluation,
                        )
                        .with_extra_metadata(exposure_metadata),
                    );
                    None
                }
            }
            RawExposureLogging::Delayed => self
                .event_logger
                .prepare_event(
                    EnqueueExposureOp::experiment_exposure(
                        user_internal,
                        &interned_experiment_name,
                        ExposureTrigger::Auto,
                        details,
                        evaluation,
                    )
                    .with_extra_metadata(exposure_metadata),
                )
                .map(|prepared| self.delayed_exposure_store.insert_prepared(prepared)),
        };

        (result, token)
    }

    pub fn use_raw_layer_with_delayed_exposure<T>(
        &self,
        user: &StatsigUser,
        layer_name: &str,
        options: LayerEvaluationOptions,
        callback: impl FnOnce(&LayerRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_layer_with_delayed_exposure_with_options(
            user, layer_name, options, true, callback,
        )
    }

    pub fn use_raw_layer_with_delayed_exposure_with_options<T>(
        &self,
        user: &StatsigUser,
        layer_name: &str,
        options: LayerEvaluationOptions,
        include_local_override: bool,
        callback: impl FnOnce(&LayerRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_layer_impl(
            &user_internal,
            layer_name,
            options,
            include_local_override,
            RawExposureLogging::Delayed,
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_layer_with_delayed_exposure_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        layer_name: &str,
        options: LayerEvaluationOptions,
        include_local_override: bool,
        callback: impl FnOnce(&LayerRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        let _output_scope = self.output_policy.enter();
        self.use_raw_layer_impl(
            user_internal,
            layer_name,
            options,
            include_local_override,
            RawExposureLogging::Delayed,
            callback,
        )
    }

    pub fn use_raw_layer_with_options<T>(
        &self,
        user: &StatsigUser,
        layer_name: &str,
        options: LayerEvaluationOptions,
        callback: impl FnOnce(&LayerRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        let user_internal = self.internalize_user(user);
        self.use_raw_layer_with_options_for_internal_user(
            &user_internal,
            layer_name,
            options,
            callback,
        )
    }

    #[doc(hidden)]
    pub fn use_raw_layer_with_options_for_internal_user<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        layer_name: &str,
        options: LayerEvaluationOptions,
        callback: impl FnOnce(&LayerRaw<'_>) -> T,
    ) -> T {
        let _output_scope = self.output_policy.enter();
        self.use_raw_layer_impl(
            user_internal,
            layer_name,
            options,
            true,
            RawExposureLogging::Immediate,
            callback,
        )
        .0
    }

    fn use_raw_layer_impl<T>(
        &self,
        user_internal: &StatsigUserInternal<'_, '_>,
        layer_name: &str,
        options: LayerEvaluationOptions,
        include_local_override: bool,
        exposure_logging: RawExposureLogging,
        callback: impl FnOnce(&LayerRaw<'_>) -> T,
    ) -> (T, Option<String>) {
        use crate::evaluation::evaluator_result::result_to_layer_raw;

        let disable_exposure_logging: bool = options.disable_exposure_logging;

        let scoped_user = user_internal.clone().with_membership_deadline(self);
        let load = self.ensure_spec_id_lists(layer_name, &SpecType::Layer);
        let load_status = load.status;
        let (details, evaluation, saw_unlisted_id_list, data) = self
            .evaluate_spec_raw_with_include_local_override::<false>(
                &scoped_user,
                layer_name,
                &SpecType::Layer,
                Some(disable_exposure_logging),
                include_local_override,
                Some(load),
            );
        let user_internal = &scoped_user.with_snapshot(&data.snapshot);

        let (evaluation, details) = PersistentValuesManager::try_apply_sticky_value_to_raw_layer(
            &self.persistent_values_manager,
            user_internal,
            &options,
            &data,
            !saw_unlisted_id_list,
            details,
            evaluation,
        );

        let shared_control_exposures = self.build_shared_control_layer_exposures(
            &data,
            load_status,
            user_internal,
            evaluation
                .as_ref()
                .and_then(|result| result.shared_control_experiments.as_deref()),
            include_local_override,
        );

        let raw = result_to_layer_raw(
            user_internal,
            layer_name,
            options,
            &details,
            evaluation.as_ref(),
            (!shared_control_exposures.is_empty()).then_some(&shared_control_exposures),
        );

        let token = match exposure_logging {
            RawExposureLogging::Immediate => {
                if disable_exposure_logging {
                    log_d!(TAG, "Exposure logging is disabled for Layer {}", layer_name);
                    self.event_logger.increment_non_exposure_checks(layer_name);
                }
                None
            }
            RawExposureLogging::Delayed => {
                if raw.disable_exposure || self.options.disable_all_logging == Some(true) {
                    None
                } else {
                    Some(
                        self.delayed_exposure_store
                            .insert_layer(crate::statsig_types_raw::PartialLayerRaw::from(&raw)),
                    )
                }
            }
        };

        let result = callback(&raw);

        self.emit_layer_evaluated_parts(layer_name, details.reason.as_str(), evaluation.as_ref());

        (result, token)
    }

    pub fn bulk_evaluate_with_delayed_exposures(
        &self,
        user: &StatsigUser,
        options: BulkEvaluationOptions,
    ) -> BulkEvaluationResponse {
        let _output_scope = self.output_policy.enter();
        let mut response = BulkEvaluationResponse::default();
        let resolved = self.resolve_bulk_evaluation_options(options);
        let include_local_override = resolved.include_local_override;
        let user = self
            .internalize_user(user)
            .with_bulk_evaluation_deadlines(self);

        macro_rules! insert_bulk_evaluations {
            ($destination:expr, $names:expr, |$name:ident| $evaluate:expr) => {
                for $name in $names {
                    let (mut evaluation, exposure_token) = $evaluate;
                    evaluation.common.exposure_token = exposure_token;
                    $destination.insert($name, evaluation);
                }
            };
        }

        insert_bulk_evaluations!(response.feature_gates, resolved.feature_gates, |name| self
            .use_raw_feature_gate_with_delayed_exposure_with_options_for_internal_user(
                &user,
                &name,
                include_local_override,
                |raw| BulkFeatureGateEvaluation {
                    value: raw.value,
                    common: bulk_common_fields_from_raw_parts(
                        interned_rule_id_from_raw(&raw.rule_id),
                        raw.id_type.cloned(),
                        raw.details.clone(),
                    ),
                },
            ));

        insert_bulk_evaluations!(response.dynamic_configs, resolved.dynamic_configs, |name| {
            self.use_raw_dynamic_config_with_delayed_exposure_with_options_for_internal_user(
                &user,
                &name,
                include_local_override,
                |raw| BulkDynamicConfigEvaluation {
                    value: raw
                        .value
                        .and_then(|value| value.get_json())
                        .unwrap_or_default(),
                    common: bulk_common_fields_from_raw_parts(
                        interned_rule_id_from_raw(&raw.rule_id),
                        raw.id_type.cloned(),
                        raw.details.clone(),
                    ),
                },
            )
        });

        insert_bulk_evaluations!(response.experiments, resolved.experiments, |name| self
            .use_raw_experiment_with_delayed_exposure_with_options_for_internal_user(
                &user,
                &name,
                ExperimentEvaluationOptions::default(),
                include_local_override,
                |raw| BulkExperimentEvaluation {
                    value: raw
                        .value
                        .and_then(|value| value.get_json())
                        .unwrap_or_default(),
                    group_name: raw.group_name.map(|name| name.unperformant_to_string()),
                    common: bulk_common_fields_from_raw_parts(
                        interned_rule_id_from_raw(&raw.rule_id),
                        raw.id_type.cloned(),
                        raw.details.clone(),
                    ),
                },
            ));

        insert_bulk_evaluations!(response.layer_configs, resolved.layers, |name| self
            .use_raw_layer_with_delayed_exposure_with_options_for_internal_user(
                &user,
                &name,
                LayerEvaluationOptions::default(),
                include_local_override,
                |raw| BulkLayerEvaluation {
                    value: raw
                        .value
                        .and_then(|value| value.get_json())
                        .unwrap_or_default(),
                    group_name: raw.group_name.map(|name| name.unperformant_to_string()),
                    allocated_experiment_name: raw
                        .allocated_experiment_name
                        .map(|name| name.unperformant_to_string()),
                    common: bulk_common_fields_from_raw_parts(
                        interned_rule_id_from_raw(&raw.rule_id),
                        raw.id_type.cloned(),
                        raw.details.clone(),
                    ),
                },
            ));

        response
    }

    pub fn resolve_bulk_evaluation_options(
        &self,
        options: BulkEvaluationOptions,
    ) -> ResolvedBulkEvaluationOptions {
        let _output_scope = self.output_policy.enter();
        let feature_gates = options.feature_gate_filter.unwrap_or_else(|| {
            self.spec_store
                .unperformant_keys_entity_filter("feature_gates", "feature_gate")
        });
        let dynamic_configs = options.dynamic_config_filter.unwrap_or_else(|| {
            let mut dynamic_config_names = self
                .spec_store
                .unperformant_keys_entity_filter("dynamic_configs", "dynamic_config");
            dynamic_config_names.extend(
                self.spec_store
                    .unperformant_keys_entity_filter("dynamic_configs", "autotune"),
            );
            dynamic_config_names
        });
        let experiments = options.experiment_filter.unwrap_or_else(|| {
            self.spec_store
                .unperformant_keys_entity_filter("dynamic_configs", "experiment")
        });
        let layers = options.layer_filter.unwrap_or_else(|| {
            self.spec_store
                .unperformant_keys_entity_filter("layer_configs", "*")
        });

        ResolvedBulkEvaluationOptions {
            feature_gates,
            dynamic_configs,
            experiments,
            layers,
            include_local_override: options.include_local_override,
        }
    }

    pub fn log_delayed_exposure(&self, token: &str) -> bool {
        let _output_scope = self.output_policy.enter();
        self.delayed_exposure_store
            .log_delayed_exposure(token, &self.event_logger)
    }

    pub fn log_delayed_layer_parameter_exposure(&self, token: &str, parameter_name: &str) -> bool {
        let _output_scope = self.output_policy.enter();
        self.delayed_exposure_store
            .log_delayed_layer_parameter_exposure(token, parameter_name, &self.event_logger)
    }

    pub fn release_delayed_exposure(&self, token: &str) -> bool {
        let _output_scope = self.output_policy.enter();
        self.delayed_exposure_store.release(token)
    }

    pub fn release_delayed_exposures(&self, tokens: &[String]) -> usize {
        let _output_scope = self.output_policy.enter();
        self.delayed_exposure_store.release_many(tokens)
    }

    pub fn log_layer_param_exposure_from_raw(&self, raw: String, param_name: String) {
        let _output_scope = self.output_policy.enter();
        use crate::statsig_types_raw::PartialLayerRaw;

        let partial_raw = match serde_json::from_str::<PartialLayerRaw>(&raw) {
            Ok(partial_raw) => partial_raw,
            Err(e) => {
                log_e!(TAG, "Failed to parse partial layer raw: {}", e);
                return;
            }
        };

        self.log_layer_param_exposure_from_partial_raw(partial_raw, param_name);
    }

    pub fn log_layer_param_exposure_from_partial_raw(
        &self,
        partial_raw: crate::statsig_types_raw::PartialLayerRaw,
        param_name: String,
    ) {
        let _output_scope = self.output_policy.enter();
        self.log_layer_param_exposure_from_partial_raw_with_metadata(partial_raw, param_name, None);
    }

    pub fn log_layer_param_exposure_from_partial_raw_with_metadata(
        &self,
        partial_raw: crate::statsig_types_raw::PartialLayerRaw,
        param_name: String,
        exposure_metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        if partial_raw.disable_exposure {
            self.event_logger
                .increment_non_exposure_checks(&partial_raw.name);
            return;
        }

        let interned_parameter_name = InternedString::from_string(param_name);

        if partial_raw
            .shared_control_exposures
            .as_ref()
            .is_none_or(Vec::is_empty)
        {
            self.event_logger.enqueue(
                EnqueueExposureOp::layer_param_exposure_from_partial_raw(
                    interned_parameter_name,
                    ExposureTrigger::Auto,
                    partial_raw,
                )
                .with_extra_metadata(exposure_metadata),
            );
            return;
        }

        self.event_logger.enqueue(BorrowedLayerParamExposureOp::new(
            interned_parameter_name.clone(),
            ExposureTrigger::Auto,
            &partial_raw,
            exposure_metadata.clone(),
        ));

        if let Some(shared_control_exposures) = &partial_raw.shared_control_exposures {
            for shared_control_exposure in shared_control_exposures {
                if shared_control_exposure
                    .explicit_parameters
                    .contains(interned_parameter_name.as_str())
                {
                    self.event_logger
                        .enqueue(BorrowedLayerParamExposureOp::shared_control(
                            interned_parameter_name.clone(),
                            ExposureTrigger::Auto,
                            &partial_raw,
                            shared_control_exposure,
                            exposure_metadata.as_ref(),
                        ));
                }
            }
        }
    }

    pub fn log_layer_param_exposure_from_partial_raw_ref_with_metadata(
        &self,
        partial_raw: &crate::statsig_types_raw::PartialLayerRaw,
        param_name: String,
        exposure_metadata: Option<HashMap<String, Value>>,
    ) {
        let _output_scope = self.output_policy.enter();
        if partial_raw.disable_exposure {
            self.event_logger
                .increment_non_exposure_checks(&partial_raw.name);
            return;
        }

        if partial_raw
            .shared_control_exposures
            .as_ref()
            .is_none_or(Vec::is_empty)
        {
            self.event_logger.enqueue(BorrowedLayerParamExposureOp::new(
                InternedString::from_string(param_name),
                ExposureTrigger::Auto,
                partial_raw,
                exposure_metadata,
            ));
            return;
        }

        self.event_logger.enqueue(BorrowedLayerParamExposureOp::new(
            InternedString::from_string(param_name.clone()),
            ExposureTrigger::Auto,
            partial_raw,
            exposure_metadata.clone(),
        ));

        if let Some(shared_control_exposures) = &partial_raw.shared_control_exposures {
            let interned_parameter_name = InternedString::from_string(param_name);
            for shared_control_exposure in shared_control_exposures {
                if shared_control_exposure
                    .explicit_parameters
                    .contains(interned_parameter_name.as_str())
                {
                    self.event_logger
                        .enqueue(BorrowedLayerParamExposureOp::shared_control(
                            interned_parameter_name.clone(),
                            ExposureTrigger::Auto,
                            partial_raw,
                            shared_control_exposure,
                            exposure_metadata.as_ref(),
                        ));
                }
            }
        }
    }
}

fn bulk_common_fields_from_raw_parts(
    rule_id: InternedString,
    id_type: Option<InternedString>,
    details: EvaluationDetails,
) -> BulkEvaluationCommonFields {
    BulkEvaluationCommonFields {
        rule_id,
        id_type,
        details,
        exposure_token: None,
    }
}

fn interned_rule_id_from_raw(
    rule_id: &crate::statsig_types_raw::SuffixedRuleId<'_>,
) -> InternedString {
    match rule_id.try_as_unprefixed_str() {
        Some(_) => rule_id.rule_id.clone(),
        None => InternedString::from_string(rule_id.unperformant_to_string()),
    }
}

fn experiment_group_to_raw_json(
    experiment_name: &str,
    spec: Option<SpecView<'_>>,
    rule: Option<RuleRef<'_>>,
    details: EvaluationDetails,
) -> String {
    use crate::statsig_types_raw::{ExperimentRaw, SuffixedRuleId};

    let (Some(spec), Some(rule)) = (spec, rule) else {
        return ExperimentRaw::empty(experiment_name, &details).unperformant_to_json_string();
    };

    let value = rule.return_value().to_owned();
    let rule_id = rule.id().to_interned();
    let id_type = InternedString::from_str_ref(rule.id_type().value());
    let group_name = rule.group_name().map(|name| name.to_interned());
    ExperimentRaw {
        name: experiment_name,
        value: Some(&value),
        rule_id: SuffixedRuleId {
            rule_id: &rule_id,
            rule_id_suffix: None,
        },
        id_type: Some(&id_type),
        group_name: group_name.as_ref(),
        is_experiment_active: Some(spec.is_active().unwrap_or(false)),
        details: &details,
        secondary_exposures: None,
    }
    .unperformant_to_json_string()
}
