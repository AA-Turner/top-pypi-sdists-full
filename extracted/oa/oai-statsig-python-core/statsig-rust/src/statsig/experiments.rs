//! Experiment getters, CMAB access, and manual exposure logging.

use super::{
    Arc, CMABRankedGroup, EnqueueExperimentExpoOp, EnqueueExposureOp, EvaluationDetails,
    Experiment, ExperimentEvaluationOptions, ExposureTrigger, HashMap, InternedString,
    LazyIdListLoadOutcome, PersistentValuesManager, RuleRef, SpecStoreData, SpecType, SpecView,
    Statsig, StatsigUser, StatsigUserInternal, TAG, Utc, Value, get_cmab_ranked_list, log_d,
    make_experiment, result_to_experiment_eval,
};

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

    pub(super) fn get_experiment_by_group_name_impl<T>(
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

    pub(super) fn get_experiment_by_group_id_advanced_impl<T>(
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

    pub(super) fn get_experiment_by_rule_match_impl<T, P>(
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

    pub(super) fn get_experiment_impl(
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
}
