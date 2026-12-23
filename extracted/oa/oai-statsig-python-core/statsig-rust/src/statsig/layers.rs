//! Layer getters, sticky values, and shared-control exposures.

use super::{
    Arc, EnqueueExposureOp, ExposureTrigger, HashMap, InternedString, Layer,
    LayerEvaluationOptions, LazyIdListLoadOutcome, LazyIdListLoadStatus, PersistentValuesManager,
    SharedControlLayerExposure, SpecStoreData, SpecType, Statsig, StatsigUser, StatsigUserInternal,
    Value, make_layer, result_to_extra_exposure_info, result_to_layer_eval,
};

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

    pub(super) fn get_layer_impl(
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

    pub(super) fn build_shared_control_layer_exposures(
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
}
