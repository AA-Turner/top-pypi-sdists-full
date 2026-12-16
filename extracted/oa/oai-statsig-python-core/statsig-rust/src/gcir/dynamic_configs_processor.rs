use ahash::AHashMap;
use std::collections::HashMap;

use crate::{
    ClientInitResponseOptions, SecondaryExposure, StatsigErr,
    evaluation::{
        dynamic_returnable::DynamicReturnable,
        evaluation_data::SpecView,
        evaluation_types::AnyConfigEvaluation,
        evaluation_types_initialize_v2::AnyConfigEvaluationInitV2,
        evaluation_types_v2::AnyConfigEvaluationV2,
        evaluator::{Evaluator, SpecType},
        evaluator_context::EvaluatorContext,
        evaluator_result::{
            result_to_dynamic_config_eval, result_to_dynamic_config_eval_init_v2,
            result_to_dynamic_config_eval_v2, result_to_dynamic_config_eval_with_name,
            result_to_experiment_eval, result_to_experiment_eval_init_v2,
            result_to_experiment_eval_v2, result_to_experiment_eval_with_name,
        },
        secondary_exposure_key::SecondaryExposureKey,
    },
    gcir::{
        gcir_formatter::GCIRHashable, secondary_exposure_hashing::hash_secondary_exposures,
        target_app_id_utils::should_filter_config_for_app,
    },
    interned_string::InternedString,
};

use super::{
    evaluation_plan::GcirEvaluationPlan,
    gcir_process_iter::{gcir_process_iter, gcir_process_plan},
    stringify_sec_exposures::stringify_sec_exposures,
};

pub(crate) fn get_dynamic_config_evaluations(
    context: &mut EvaluatorContext,
    options: &ClientInitResponseOptions,
    sec_expo_hash_memo: &mut HashMap<InternedString, InternedString>,
) -> Result<HashMap<String, AnyConfigEvaluation>, StatsigErr> {
    let factory = |spec_entity: &str, hashed_name: &str, ctx: &mut EvaluatorContext| {
        if spec_entity == "dynamic_config" {
            let mut res = result_to_dynamic_config_eval(hashed_name, &mut ctx.result);
            if options.remove_id_type.unwrap_or(false) {
                res.id_type = None
            }
            return AnyConfigEvaluation::DynamicConfig(res);
        }

        let mut evaluation =
            result_to_experiment_eval(hashed_name, Some(spec_entity), &mut ctx.result);
        if options.remove_id_type.unwrap_or(false) {
            evaluation.id_type = None
        }
        evaluation.undelegated_secondary_exposures = None;
        AnyConfigEvaluation::Experiment(evaluation)
    };

    let mut result = gcir_process_iter(
        context,
        options,
        sec_expo_hash_memo,
        &context.specs_data.dynamic_configs,
        get_dynamic_config_type,
        factory,
    )?;

    let cmab_configs = match &context.specs_data.cmab_configs {
        Some(cmab_configs) => cmab_configs,
        None => return Ok(result),
    };

    let mut cmab_hashes = Vec::new();
    for config_name in cmab_configs.keys() {
        let hashed_name = context
            .hashing
            .hash(config_name.as_str(), options.get_hash_algorithm());
        if options
            .experiment_filter
            .as_ref()
            .is_some_and(|f| !f.contains(config_name))
        {
            continue;
        }
        if should_filter_config_for_app(
            cmab_configs
                .get(config_name)
                .and_then(|c| c.target_app_ids.as_ref()),
            &context.app_id,
            &options.client_sdk_key,
        ) {
            continue;
        }
        context.reset_result();
        let name = InternedString::from_str_ref(config_name);
        let _ = Evaluator::evaluate_with_name(context, &name, &SpecType::Experiment);
        if context.result.blob_unavailable {
            continue;
        }
        hash_secondary_exposures(
            &mut context.result,
            context.hashing,
            options.get_hash_algorithm(),
            sec_expo_hash_memo,
        );
        let eval = factory("autotune", &hashed_name, context);
        if options.previous_response_hash.is_some() {
            cmab_hashes.push(eval.create_hash(&name, false));
        }
        result.insert(hashed_name, eval);
    }

    if !cmab_hashes.is_empty() {
        context
            .gcir_hashes
            .push(crate::hashing::hash_unordered(cmab_hashes));
    }
    Ok(result)
}

pub(crate) fn get_dynamic_config_evaluations_with_plan(
    context: &mut EvaluatorContext,
    options: &ClientInitResponseOptions,
    sec_expo_hash_memo: &mut HashMap<InternedString, InternedString>,
    plan: &GcirEvaluationPlan,
) -> Result<HashMap<InternedString, AnyConfigEvaluation>, StatsigErr> {
    let factory = |spec_entity: &str, hashed_name: &InternedString, ctx: &mut EvaluatorContext| {
        if spec_entity == "dynamic_config" {
            let mut res =
                result_to_dynamic_config_eval_with_name(hashed_name.clone(), &mut ctx.result);
            if options.remove_id_type.unwrap_or(false) {
                res.id_type = None
            }
            return AnyConfigEvaluation::DynamicConfig(res);
        }

        let mut evaluation = result_to_experiment_eval_with_name(
            hashed_name.clone(),
            Some(spec_entity),
            &mut ctx.result,
        );
        if options.remove_id_type.unwrap_or(false) {
            evaluation.id_type = None
        }
        evaluation.undelegated_secondary_exposures = None;
        AnyConfigEvaluation::Experiment(evaluation)
    };

    let mut result = gcir_process_plan(
        context,
        options,
        sec_expo_hash_memo,
        &plan.dynamic_configs,
        factory,
    )?;

    let cmab_configs = match &context.specs_data.cmab_configs {
        Some(cmab_configs) => cmab_configs,
        None => return Ok(result),
    };

    let mut cmab_hashes = Vec::new();
    for planned in &plan.cmab_configs {
        let should_filter = gcir_time!("cmab.filtering", {
            let is_filtered_by_experiment = options
                .experiment_filter
                .as_ref()
                .is_some_and(|f| !f.contains(planned.name.as_str()));

            is_filtered_by_experiment || {
                let target_app_ids = cmab_configs
                    .get(planned.name.as_str())
                    .and_then(|c| c.target_app_ids.as_ref());
                should_filter_config_for_app(
                    target_app_ids,
                    &context.app_id,
                    &options.client_sdk_key,
                )
            }
        });

        if should_filter {
            continue;
        }

        context.reset_result();
        gcir_time!("cmab.evaluate", {
            let _ = Evaluator::evaluate_with_name(context, &planned.name, &SpecType::Experiment);
        });
        if context.result.blob_unavailable {
            continue;
        }
        gcir_time!("cmab.hash_secondary_exposures", {
            hash_secondary_exposures(
                &mut context.result,
                context.hashing,
                options.get_hash_algorithm(),
                sec_expo_hash_memo,
            )
        });
        let hashed_name = planned.hashed_name(options.get_hash_algorithm());
        let eval = gcir_time!("cmab.result_factory", {
            factory("autotune", hashed_name, context)
        });
        if options.previous_response_hash.is_some() {
            cmab_hashes.push(eval.create_hash(&planned.name, false));
        }
        gcir_time!("cmab.result_insert", {
            result.insert(hashed_name.clone(), eval)
        });
    }

    if !cmab_hashes.is_empty() {
        context
            .gcir_hashes
            .push(crate::hashing::hash_unordered(cmab_hashes));
    }
    Ok(result)
}

pub(crate) fn get_dynamic_config_evaluations_v2(
    context: &mut EvaluatorContext,
    options: &ClientInitResponseOptions,
    sec_expo_hash_memo: &mut HashMap<InternedString, InternedString>,
    exposures: &mut HashMap<String, SecondaryExposure>,
) -> Result<HashMap<String, AnyConfigEvaluationV2>, StatsigErr> {
    let factory = |spec_entity: &str, hashed_name: &str, ctx: &mut EvaluatorContext| {
        stringify_sec_exposures(&ctx.result.secondary_exposures, ctx.hashing, exposures);

        if spec_entity == "dynamic_config" {
            let mut res =
                result_to_dynamic_config_eval_v2(hashed_name, &mut ctx.result, ctx.hashing);
            if options.remove_id_type.unwrap_or(false) {
                res.id_type = None
            }
            return AnyConfigEvaluationV2::DynamicConfig(res);
        }

        let mut evaluation = result_to_experiment_eval_v2(
            hashed_name,
            Some(spec_entity),
            &mut ctx.result,
            ctx.hashing,
        );
        evaluation.undelegated_secondary_exposures = None;
        if options.remove_id_type.unwrap_or(false) {
            evaluation.id_type = None
        }
        AnyConfigEvaluationV2::Experiment(evaluation)
    };

    let mut result = gcir_process_iter(
        context,
        options,
        sec_expo_hash_memo,
        &context.specs_data.dynamic_configs,
        get_dynamic_config_type,
        factory,
    )?;

    let cmab_configs = match &context.specs_data.cmab_configs {
        Some(cmab_configs) => cmab_configs,
        None => return Ok(result),
    };

    for config_name in cmab_configs.keys() {
        let hashed_name = context
            .hashing
            .hash(config_name.as_str(), options.get_hash_algorithm());
        if options
            .experiment_filter
            .as_ref()
            .is_some_and(|f| !f.contains(config_name))
        {
            continue;
        }

        let target_app_ids = cmab_configs
            .get(config_name)
            .and_then(|c| c.target_app_ids.as_ref());
        if should_filter_config_for_app(target_app_ids, &context.app_id, &options.client_sdk_key) {
            continue;
        }
        context.reset_result();
        let _ = Evaluator::evaluate(context, config_name.as_str(), &SpecType::Experiment);
        if context.result.blob_unavailable {
            continue;
        }
        hash_secondary_exposures(
            &mut context.result,
            context.hashing,
            options.get_hash_algorithm(),
            sec_expo_hash_memo,
        );
        stringify_sec_exposures(
            &context.result.secondary_exposures,
            context.hashing,
            exposures,
        );

        let mut evaluation = result_to_experiment_eval_v2(
            &hashed_name,
            Some("autotune"),
            &mut context.result,
            context.hashing,
        );
        if options.remove_id_type.unwrap_or(false) {
            evaluation.id_type = None
        }
        evaluation.undelegated_secondary_exposures = None;

        result.insert(hashed_name, AnyConfigEvaluationV2::Experiment(evaluation));
    }

    Ok(result)
}

pub(crate) fn get_dynamic_config_evaluations_init_v2(
    context: &mut EvaluatorContext,
    options: &ClientInitResponseOptions,
    expo_id_to_exposure_map: &mut HashMap<InternedString, SecondaryExposure>,
    expo_key_to_expo_id_map: &mut AHashMap<SecondaryExposureKey, InternedString>,
    value_id_to_value_map: &mut HashMap<InternedString, DynamicReturnable>,
    value_key_to_value_id: &mut AHashMap<u64, InternedString>,
) -> Result<HashMap<String, AnyConfigEvaluationInitV2>, StatsigErr> {
    let factory = |spec_entity: &str, _: &str, ctx: &mut EvaluatorContext| {
        if spec_entity == "dynamic_config" {
            let mut res = result_to_dynamic_config_eval_init_v2(
                &mut ctx.result,
                expo_id_to_exposure_map,
                expo_key_to_expo_id_map,
                value_id_to_value_map,
                value_key_to_value_id,
            );
            if options.remove_id_type.unwrap_or(false) {
                res.id_type = None
            }
            return AnyConfigEvaluationInitV2::DynamicConfig(res);
        }

        let mut evaluation = result_to_experiment_eval_init_v2(
            Some(spec_entity),
            &mut ctx.result,
            expo_id_to_exposure_map,
            expo_key_to_expo_id_map,
            value_id_to_value_map,
            value_key_to_value_id,
        );
        if options.remove_id_type.unwrap_or(false) {
            evaluation.id_type = None
        }
        AnyConfigEvaluationInitV2::Experiment(evaluation)
    };

    let mut result = gcir_process_iter(
        context,
        options,
        &mut HashMap::new(),
        &context.specs_data.dynamic_configs,
        get_dynamic_config_type,
        factory,
    )?;

    let cmab_configs = match &context.specs_data.cmab_configs {
        Some(cmab_configs) => cmab_configs,
        None => return Ok(result),
    };

    for config_name in cmab_configs.keys() {
        let hashed_name = context
            .hashing
            .hash(config_name.as_str(), options.get_hash_algorithm());
        if options
            .experiment_filter
            .as_ref()
            .is_some_and(|f| !f.contains(config_name))
        {
            continue;
        }

        let target_app_ids = cmab_configs
            .get(config_name)
            .and_then(|c| c.target_app_ids.as_ref());
        if should_filter_config_for_app(target_app_ids, &context.app_id, &options.client_sdk_key) {
            continue;
        }
        context.reset_result();
        let _ = Evaluator::evaluate(context, config_name.as_str(), &SpecType::Experiment);
        if context.result.blob_unavailable {
            continue;
        }

        let mut evaluation = result_to_experiment_eval_init_v2(
            Some("autotune"),
            &mut context.result,
            expo_id_to_exposure_map,
            expo_key_to_expo_id_map,
            value_id_to_value_map,
            value_key_to_value_id,
        );
        if options.remove_id_type.unwrap_or(false) {
            evaluation.id_type = None
        }

        result.insert(
            hashed_name,
            AnyConfigEvaluationInitV2::Experiment(evaluation),
        );
    }

    Ok(result)
}

fn get_dynamic_config_type(spec: SpecView<'_>) -> SpecType {
    if spec.entity().as_str() == "dynamic_config" {
        SpecType::DynamicConfig
    } else {
        SpecType::Experiment
    }
}
