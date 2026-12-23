//! Feature-gate getters and manual exposure logging.

use super::{
    Arc, Cow, EnqueueExposureOp, EnqueueGateExpoOp, EvaluationDetails, ExposureTrigger,
    FeatureGate, FeatureGateEvaluationOptions, GateEvaluation, InternedString,
    LazyIdListLoadOutcome, PreparedUser, SpecStoreData, SpecType, Statsig, StatsigUser,
    StatsigUserInternal, TAG, Utc, log_d, make_feature_gate, result_to_gate_eval,
};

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

    pub(super) fn get_gate_evaluation(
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
}
