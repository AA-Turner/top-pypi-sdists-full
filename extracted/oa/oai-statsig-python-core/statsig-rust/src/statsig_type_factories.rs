use crate::evaluation::dynamic_returnable::DynamicReturnable;
use crate::evaluation::evaluation_details::EvaluationDetails;
use crate::evaluation::evaluation_types::{
    DynamicConfigEvaluation, ExperimentEvaluation, GateEvaluation, LayerEvaluation,
};
use crate::event_logging::event_logger::EventLogger;
use crate::interned_string::InternedString;
use crate::statsig_types::{DynamicConfig, Experiment, FeatureGate, Layer};
use crate::user::StatsigUserLoggable;
use std::sync::Weak;

pub fn make_feature_gate(
    name: &str,
    evaluation: Option<GateEvaluation>,
    details: EvaluationDetails,
) -> FeatureGate {
    let (value, rule_id, id_type) = match &evaluation {
        Some(e) => (
            e.value,
            e.base.rule_id.clone(),
            match e.id_type {
                Some(ref id_type) => id_type.unperformant_to_string(),
                None => "".into(),
            },
        ),
        None => (false, InternedString::default_rule_id(), String::new()),
    };

    FeatureGate {
        name: name.to_string(),
        rule_id: rule_id.unperformant_to_string(),
        id_type,
        value,
        details,
        __evaluation: evaluation,
    }
}

pub fn extract_from_experiment_evaluation(
    evaluation: &Option<ExperimentEvaluation>,
) -> (
    DynamicReturnable,
    InternedString,
    String,
    Option<String>,
    bool,
) {
    match &evaluation {
        Some(e) => (
            e.value.clone(),
            e.base.rule_id.clone(),
            match e.id_type {
                Some(ref id_type) => id_type.unperformant_to_string(),
                None => "".into(),
            },
            e.group_name.as_ref().map(|g| g.unperformant_to_string()),
            e.is_experiment_active.unwrap_or(false),
        ),
        None => (
            DynamicReturnable::empty(),
            InternedString::default_rule_id(),
            String::new(),
            None,
            false,
        ),
    }
}

pub fn make_dynamic_config(
    name: &str,
    evaluation: Option<DynamicConfigEvaluation>,
    details: EvaluationDetails,
) -> DynamicConfig {
    let (value, rule_id, id_type) = match &evaluation {
        Some(e) => (
            e.value.clone(),
            e.base.rule_id.clone(),
            match e.id_type {
                Some(ref id_type) => id_type.unperformant_to_string(),
                None => "".into(),
            },
        ),
        None => (
            DynamicReturnable::empty(),
            InternedString::default_rule_id(),
            String::new(),
        ),
    };

    DynamicConfig {
        name: name.to_string(),
        rule_id: rule_id.unperformant_to_string(),
        id_type,
        value: value.get_json().unwrap_or_default(),
        details,
        __evaluation: evaluation,
    }
}

pub fn make_experiment(
    name: &str,
    evaluation: Option<ExperimentEvaluation>,
    details: EvaluationDetails,
) -> Experiment {
    let (value, rule_id, id_type, group_name, is_experiment_active) =
        extract_from_experiment_evaluation(&evaluation);

    Experiment {
        name: name.to_string(),
        rule_id: rule_id.unperformant_to_string(),
        id_type,
        value: value.get_json().unwrap_or_default(),
        details: details.clone(),
        group_name,
        is_experiment_active,
        __evaluation: evaluation,
    }
}

#[allow(clippy::too_many_arguments)]
pub fn make_layer(
    user: StatsigUserLoggable,
    name: &str,
    evaluation: Option<LayerEvaluation>,
    details: EvaluationDetails,
    event_logger_ptr: Option<Weak<EventLogger>>,
    disable_exposure: bool,
) -> Layer {
    let eval = evaluation.as_ref();
    let exposure_info = eval.and_then(|e| e.base.exposure_info.clone());
    let version = exposure_info.as_ref().and_then(|info| info.version);

    Layer {
        name: name.to_string(),
        rule_id: eval
            .map(|e| &e.base.rule_id)
            .unwrap_or_else(|| InternedString::default_rule_id_ref())
            .unperformant_to_string(),
        id_type: eval
            .and_then(|e| e.id_type.as_ref())
            .map(InternedString::unperformant_to_string)
            .unwrap_or_default(),
        details,
        group_name: eval
            .and_then(|e| e.group_name.as_ref())
            .map(InternedString::unperformant_to_string),
        allocated_experiment_name: eval
            .and_then(|e| e.allocated_experiment_name.as_ref())
            .map(InternedString::unperformant_to_string),
        is_experiment_active: eval.and_then(|e| e.is_experiment_active).unwrap_or(false),
        __value: eval.and_then(|e| e.value.get_json()).unwrap_or_default(),
        __parameter_rule_ids: eval.and_then(|e| e.parameter_rule_ids.clone()),
        __evaluation: evaluation,
        __user: user,
        __event_logger_ptr: event_logger_ptr,
        __disable_exposure: disable_exposure,
        __shared_control_exposures: Vec::new(),
        __version: version,
        __exposure_info: exposure_info,
    }
}
