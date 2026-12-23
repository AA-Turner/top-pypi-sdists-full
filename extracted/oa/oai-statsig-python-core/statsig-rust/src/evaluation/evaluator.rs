use std::collections::HashMap;
use std::sync::Arc;

use lazy_static::lazy_static;

use crate::evaluation::cmab_evaluator::evaluate_cmab;
use crate::evaluation::comparisons::{
    compare_arrays, compare_case_sensitive_strings_in_array, compare_numbers,
    compare_str_with_regex, compare_strings_in_array, compare_time, compare_versions,
};
use crate::evaluation::dynamic_returnable::DynamicReturnable;
use crate::evaluation::dynamic_string::DynamicString;
use crate::evaluation::dynamic_value::DynamicValue;
use crate::evaluation::evaluation_data::{InternedStrRef, ReturnableRef, RuleRef, SpecView};
use crate::evaluation::evaluation_types::SecondaryExposure;
use crate::evaluation::evaluator_context::{
    EvaluatorContext, MissingIdList, NestedExperimentExposure, NestedGateMemoEntry,
    NestedGateOutcome, NestedGateSamplingMetadata,
};
use crate::evaluation::evaluator_value::{EvaluatorValue, EvaluatorValueRef};
use crate::evaluation::get_unit_id::get_unit_id;
use crate::evaluation::layer_values::LayerValues;
use crate::evaluation::user_agent_parsing::UserAgentParser;
use crate::interned_string::InternedString;
use crate::spec_store::{ConditionMap, resolve_condition};
use crate::specs_response::explicit_params::ExplicitParameters;
use crate::specs_response::spec_types::{
    Condition, ConditionOperator, ConditionType, OverrideRule, Rule,
};
use crate::user::user_value::UserValueRef;
use crate::{StatsigErr, dyn_value, log_w, unwrap_or_return};

use super::compiled::{Node, ResolvedCondition};
use super::country_lookup::CountryLookup;
use super::lazy_config_continuation::{
    ContextState, LazyConfigContinuation, MappingResume, ResumeFrame, RootResume, RuleResume,
    SpecResume, is_suspended, push_frame, suspend, take_frame,
};
use super::segment_recovery::{PossibleSegmentMatches, SegmentDecision};

const TAG: &str = "Evaluator";

pub struct Evaluator;

#[derive(PartialEq)]
enum Membership {
    Known(bool),
    Missing,
}

lazy_static! {
    static ref EMPTY_STR: String = String::new();
    static ref EMPTY_DYNAMIC_VALUE: DynamicValue = DynamicValue::new();
    static ref DISABLED_RULE: InternedString = InternedString::from_str_ref("disabled");
    static ref SALT: InternedString = InternedString::from_str_ref("salt");
}

#[derive(Clone, Copy, Debug, Hash, PartialEq, Eq)]
pub enum SpecType {
    Gate,
    DynamicConfig,
    Experiment,
    Layer,
    ParameterStore,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Recognition {
    Unrecognized,
    Recognized,
}

// The first missing lookup can suspend an ordinary rule chain. Capture its
// position while returning through the callers, only on this path.
#[derive(Clone)]
pub(super) struct Frame {
    rule: usize,
    condition: usize,
    prefix: bool,
    depth: u16,
    caller: Option<GateCaller>,
}

#[derive(Clone)]
pub(super) struct GateCaller {
    exposures: Vec<SecondaryExposure>,
    analytical: Option<bool>,
    served_version: Option<u32>,
    sampling_revision: u64,
    depth: u16,
}

enum Stop {
    Error(StatsigErr),
    FirstMiss(Vec<Frame>),
}

type Eval<T> = Result<T, Stop>;

impl From<StatsigErr> for Stop {
    fn from(error: StatsigErr) -> Self {
        Self::Error(error)
    }
}

impl Stop {
    #[cold]
    fn at_condition(mut self, condition: usize, prefix: bool, depth: u16) -> Self {
        if let Self::FirstMiss(path) = &mut self {
            path.push(Frame {
                rule: 0,
                condition,
                prefix,
                depth,
                caller: None,
            });
        }
        self
    }

    #[cold]
    fn at_rule(mut self, index: usize) -> Self {
        if let Self::FirstMiss(path) = &mut self {
            path.last_mut().unwrap().rule = index;
        }
        self
    }
}

// The list status is Observed or UseSpecDefault by the time a path resumes.
fn completed<T>(value: Eval<T>) -> Result<T, StatsigErr> {
    match value {
        Ok(value) => Ok(value),
        Err(Stop::Error(error)) => Err(error),
        Err(Stop::FirstMiss(_)) => unreachable!("a lookup signals only the first miss"),
    }
}

impl Evaluator {
    pub fn evaluate(
        ctx: &mut EvaluatorContext,
        spec_name: &str,
        spec_type: &SpecType,
    ) -> Result<Recognition, StatsigErr> {
        ctx.allow_lazy_config_suspension |= ctx.lazy_dynamic_config_targets.is_some();
        let result = Self::evaluate_inner(ctx, spec_name, spec_type);
        if is_suspended(ctx) {
            let pending = ctx.result.pending_lazy_dynamic_config.clone();
            let state = ContextState::take(ctx);
            ctx.result.blob_unavailable = pending.is_some();
            ctx.result.pending_lazy_dynamic_config = pending;
            let continuation = ctx.lazy_config_continuation.as_mut().unwrap();
            continuation.root = (InternedString::from_str_ref(spec_name), *spec_type);
            continuation.state = Some(Box::new(state));
        } else {
            ctx.lazy_config_continuation = None;
        }
        result
    }

    pub(crate) fn resume(
        ctx: &mut EvaluatorContext,
        mut continuation: LazyConfigContinuation,
    ) -> Result<Recognition, StatsigErr> {
        let (name, spec_type) = continuation.root.clone();
        continuation
            .state
            .take()
            .expect("sealed checkpoint")
            .restore(ctx);
        ctx.result.pending_lazy_dynamic_config = None;
        ctx.result.blob_unavailable = false;
        continuation.resuming = true;
        ctx.lazy_config_continuation = Some(continuation);
        Self::evaluate(ctx, name.as_str(), &spec_type)
    }

    fn evaluate_inner(
        ctx: &mut EvaluatorContext,
        spec_name: &str,
        spec_type: &SpecType,
    ) -> Result<Recognition, StatsigErr> {
        let spec_name_intern = InternedString::from_str_ref(spec_name);
        let recovery = match take_frame(ctx) {
            Some(ResumeFrame::Root(RootResume::Ordinary { recovery })) => recovery,
            Some(ResumeFrame::Root(RootResume::Reporting { mut path, probe })) => {
                return Self::resume_both_from(
                    ctx,
                    &spec_name_intern,
                    spec_type,
                    &mut path,
                    Some(probe),
                );
            }
            Some(ResumeFrame::Root(RootResume::Probe {
                mut path,
                reporting,
            })) => {
                let recognized = if let Some(path) = &mut path {
                    completed(Self::run::<true>(ctx, &spec_name_intern, spec_type, path))
                } else {
                    Self::evaluate_with_name(ctx, &spec_name_intern, spec_type)
                };
                let recognized = match recognized {
                    Ok(recognized) => recognized,
                    Err(error) => {
                        reporting.restore(ctx);
                        return Err(error);
                    }
                };
                if is_suspended(ctx) {
                    push_frame(
                        ctx,
                        ResumeFrame::Root(RootResume::Probe { path, reporting }),
                    );
                    return Ok(recognized);
                }
                let proof = ContextState::take(ctx);
                reporting.restore(ctx);
                let mut probe = ctx.for_probe(Default::default());
                proof.restore(&mut probe);
                return Self::finish_recovery(ctx, &spec_name_intern, spec_type, probe, recognized);
            }
            Some(ResumeFrame::Root(RootResume::Default { recognized })) => {
                return Self::finish_missing_default(ctx, &spec_name_intern, spec_type, recognized);
            }
            Some(_) => unreachable!("root continuation frame"),
            None => ctx.missing_id_list == MissingIdList::UseSpecDefault,
        };
        if !recovery {
            let result = Self::evaluate_with_name(ctx, &spec_name_intern, spec_type);
            if is_suspended(ctx) {
                push_frame(ctx, ResumeFrame::Root(RootResume::Ordinary { recovery }));
            }
            return result;
        }

        // Only the ordinary path reports what it evaluated. Looking at alternative
        // rules to recover a value must not add or suppress experiment callbacks.
        if ctx.lazy_config_continuation.is_none() {
            ctx.missing_id_list = MissingIdList::Track;
        }
        let recognition = match Self::run::<false>(ctx, &spec_name_intern, spec_type, &mut []) {
            Ok(recognition) => recognition,
            Err(Stop::Error(error)) => return Err(error),
            Err(Stop::FirstMiss(mut path)) => {
                return Self::resume_both(ctx, &spec_name_intern, spec_type, &mut path);
            }
        };
        if is_suspended(ctx) {
            push_frame(ctx, ResumeFrame::Root(RootResume::Ordinary { recovery }));
            return Ok(recognition);
        }
        if ctx.missing_id_list != MissingIdList::Observed {
            ctx.missing_id_list = MissingIdList::UseSpecDefault;
            return Ok(recognition);
        }

        Self::recover_from_missing_list(ctx, &spec_name_intern, spec_type)
    }

    #[cold]
    fn resume_both<'a>(
        ctx: &mut EvaluatorContext<'a>,
        name: &InternedString,
        spec_type: &SpecType,
        path: &mut [Frame],
    ) -> Result<Recognition, StatsigErr> {
        Self::resume_both_from(ctx, name, spec_type, path, None)
    }

    fn resume_both_from<'a>(
        ctx: &mut EvaluatorContext<'a>,
        name: &InternedString,
        spec_type: &SpecType,
        path: &mut [Frame],
        saved_probe: Option<Box<ContextState>>,
    ) -> Result<Recognition, StatsigErr> {
        let mut probe = ctx.for_probe(Default::default());
        if let Some(saved) = saved_probe {
            saved.restore(&mut probe);
        } else {
            // Reporting owns the accumulated exposures. The proof needs only the
            // value and metadata in the completed prefix.
            let exposures = std::mem::take(&mut ctx.result.secondary_exposures);
            probe.result = ctx.result.clone();
            ctx.result.secondary_exposures = exposures;
            probe.sampling_metadata_revision = ctx.sampling_metadata_revision;
            probe.nested_gate_memo = ctx
                .nested_gate_memo
                .iter()
                .map(|(name, entry)| {
                    let outcome = match &entry.outcome {
                        NestedGateOutcome::RequiresIdList => NestedGateOutcome::RequiresIdList,
                        NestedGateOutcome::Evaluated { rule_id, .. } => {
                            NestedGateOutcome::Evaluated {
                                rule_id: rule_id.clone(),
                                secondary_exposures: Vec::new(),
                            }
                        }
                    };
                    (
                        name.clone(),
                        NestedGateMemoEntry {
                            bool_value: entry.bool_value,
                            outcome,
                            sampling_metadata: entry.sampling_metadata,
                            has_seen_analytical_gates: entry.has_seen_analytical_gates,
                        },
                    )
                })
                .collect();
        }
        let recognized = completed(Self::run::<true>(ctx, name, spec_type, path))?;
        if is_suspended(ctx) {
            push_frame(
                ctx,
                ResumeFrame::Root(RootResume::Reporting {
                    path: path.to_vec(),
                    probe: Box::new(ContextState::take(&mut probe)),
                }),
            );
            return Ok(recognized);
        }
        probe.recorded = std::mem::take(&mut ctx.recorded);
        probe.evaluation_time = ctx.evaluation_time;
        probe.allow_lazy_config_suspension = ctx.allow_lazy_config_suspension;
        probe.lazy_dynamic_config_targets =
            ctx.lazy_dynamic_config_targets.as_ref().map(|_| Vec::new());
        let recognized = ctx.run_probe(&mut probe, |probe| {
            completed(Self::run::<true>(probe, name, spec_type, path))
        })?;
        if is_suspended(&probe) {
            Self::suspend_recovery_probe(ctx, &mut probe, Some(path.to_vec()));
            return Ok(recognized);
        }
        Self::finish_recovery(ctx, name, spec_type, probe, recognized)
    }

    #[cold]
    fn recover_from_missing_list(
        ctx: &mut EvaluatorContext,
        name: &InternedString,
        spec_type: &SpecType,
    ) -> Result<Recognition, StatsigErr> {
        let recorded = std::mem::take(&mut ctx.recorded);
        let mut probe = ctx.for_probe(recorded);
        probe.nested_count = 0;
        probe.allow_lazy_config_suspension = ctx.allow_lazy_config_suspension;
        probe.lazy_dynamic_config_targets =
            ctx.lazy_dynamic_config_targets.as_ref().map(|_| Vec::new());
        let recognized = ctx.run_probe(&mut probe, |probe| {
            Self::evaluate_with_name(probe, name, spec_type)
        })?;
        if is_suspended(&probe) {
            Self::suspend_recovery_probe(ctx, &mut probe, None);
            return Ok(recognized);
        }
        Self::finish_recovery(ctx, name, spec_type, probe, recognized)
    }

    fn suspend_recovery_probe(
        ctx: &mut EvaluatorContext,
        probe: &mut EvaluatorContext,
        path: Option<Vec<Frame>>,
    ) {
        if let (Some(targets), Some(probe_targets)) = (
            ctx.lazy_dynamic_config_targets.as_mut(),
            probe.lazy_dynamic_config_targets.take(),
        ) {
            for target in probe_targets {
                if !targets.contains(&target) {
                    targets.push(target);
                }
            }
        }
        let reporting = Box::new(ContextState::take(ctx));
        ContextState::take(probe).restore(ctx);
        ctx.lazy_config_continuation = probe.lazy_config_continuation.take();
        push_frame(
            ctx,
            ResumeFrame::Root(RootResume::Probe { path, reporting }),
        );
    }

    fn finish_recovery(
        ctx: &mut EvaluatorContext,
        name: &InternedString,
        spec_type: &SpecType,
        mut probe: EvaluatorContext,
        recognized: Recognition,
    ) -> Result<Recognition, StatsigErr> {
        ctx.missing_id_list = probe.missing_id_list;
        let parser_failure = ctx.parser_failure;
        if ctx.missing_id_list != MissingIdList::Required {
            if !ctx.result.unsupported {
                // Report dependencies we actually visited, never the proof's speculative ones.
                probe.result.secondary_exposures =
                    std::mem::take(&mut ctx.result.secondary_exposures);
                probe.result.undelegated_secondary_exposures =
                    ctx.result.undelegated_secondary_exposures.take();
                probe.result.has_seen_analytical_gates = ctx.result.has_seen_analytical_gates;
                ctx.result = probe.result;
            }
            ctx.result.override_reason = parser_failure.or(ctx.result.override_reason);
            return Ok(recognized);
        }

        // A missing list must not make an independently unsupported rule usable.
        if ctx.result.unsupported {
            ctx.missing_id_list = MissingIdList::UseSpecDefault;
            return Ok(recognized);
        }

        // No way to determine the assignment. Return only the caller's declared default.
        // Drop the abandoned rule's exposures, but still log the default at full rate
        // if the real evaluation visited an analytical gate.
        let analytical = ctx.result.has_seen_analytical_gates;
        ctx.reset_result();
        ctx.result.has_seen_analytical_gates = analytical;
        ctx.result.override_reason = parser_failure;
        Self::finish_missing_default(ctx, name, spec_type, recognized)
    }

    fn finish_missing_default(
        ctx: &mut EvaluatorContext,
        name: &InternedString,
        spec_type: &SpecType,
        recognized: Recognition,
    ) -> Result<Recognition, StatsigErr> {
        let spec = match spec_type {
            SpecType::Gate => ctx.specs_data.feature_gates.get(name),
            SpecType::DynamicConfig => ctx.specs_data.dynamic_configs.get(name),
            _ => None,
        };
        if let Some(spec) = spec {
            let (spec, pending_lazy, _) = spec.evaluation_view();
            if pending_lazy {
                // Recovery needs the queried config's real default, not the
                // deferred template's empty placeholder. Keep that target pending
                // so the getter can resolve it and resume this default selection.
                ctx.result.blob_unavailable = true;
                ctx.result.pending_lazy_dynamic_config = Some(name.clone());
                suspend(ctx, ResumeFrame::Root(RootResume::Default { recognized }));
                return Ok(recognized);
            }
            ctx.result.name = Some(name.clone());
            ctx.result.id_type = Some(spec.id_type().to_interned());
            ctx.result.version = spec.version();
            ctx.result.served_version = spec.distinct_served_version();
            let blob_unavailable = matches!(spec_type, SpecType::DynamicConfig)
                && ctx
                    .unavailable_values
                    .and_then(|values| values.get(name))
                    .is_some_and(|slots| slots.contains(&None));
            apply_spec_default(ctx, spec, blob_unavailable);
        }
        Ok(recognized)
    }

    pub(crate) fn evaluate_with_name(
        ctx: &mut EvaluatorContext,
        spec_name_intern: &InternedString,
        spec_type: &SpecType,
    ) -> Result<Recognition, StatsigErr> {
        let legacy = ctx.missing_id_list == MissingIdList::Legacy;
        let recognition = Self::evaluate_nested(ctx, spec_name_intern, spec_type);
        if legacy && ctx.missing_id_list == MissingIdList::Required && !is_suspended(ctx) {
            // GCIR, layers and experiments must withhold an unresolved Remote assignment.
            ctx.missing_id_list = MissingIdList::Legacy;
            ctx.result.clear_for_reuse();
            ctx.result.blob_unavailable = true;
        }
        recognition
    }

    pub(super) fn evaluate_nested(
        ctx: &mut EvaluatorContext,
        spec_name_intern: &InternedString,
        spec_type: &SpecType,
    ) -> Result<Recognition, StatsigErr> {
        // A mapping, delegate or experiment has additional state outside
        // ordinary rules. Finish reporting here and let the root replay.
        match Self::run::<false>(ctx, spec_name_intern, spec_type, &mut []) {
            Err(Stop::FirstMiss(mut path)) => completed(Self::run::<true>(
                ctx,
                spec_name_intern,
                spec_type,
                &mut path,
            )),
            outcome => completed(outcome),
        }
    }

    fn run<const RESUME: bool>(
        ctx: &mut EvaluatorContext,
        spec_name_intern: &InternedString,
        spec_type: &SpecType,
        path: &mut [Frame],
    ) -> Eval<Recognition> {
        let outcome = Self::run_impl::<RESUME>(ctx, spec_name_intern, spec_type, path);
        // Collect the selected chain while unwinding a cold evaluation. Warm
        // evaluations allocate no target list; speculative probes never opt in.
        if is_suspended(ctx)
            && matches!(spec_type, SpecType::DynamicConfig | SpecType::Experiment)
            && ctx
                .specs_data
                .dynamic_configs
                .get(spec_name_intern)
                .is_some()
        {
            if let Some(targets) = ctx.lazy_dynamic_config_targets.as_mut() {
                if !targets.contains(spec_name_intern) {
                    targets.push(spec_name_intern.clone());
                }
            }
        }
        outcome
    }

    fn run_impl<const RESUME: bool>(
        ctx: &mut EvaluatorContext,
        spec_name_intern: &InternedString,
        spec_type: &SpecType,
        path: &mut [Frame],
    ) -> Eval<Recognition> {
        let spec_name = spec_name_intern.as_str();
        let lazy_resume = match take_frame(ctx) {
            Some(ResumeFrame::Spec(position)) => Some(position),
            None => None,
            Some(_) => unreachable!("spec continuation frame"),
        };
        let continuing = lazy_resume.is_some();
        if !RESUME && !continuing {
            ctx.result.blob_unavailable = false;
            ctx.result.pending_lazy_dynamic_config = None;
        }

        let linked = ctx
            .compiled
            .and_then(|plan| plan.find(spec_name_intern, *spec_type));
        let opt_spec = if let Some(node) = linked {
            Some((node.spec.view(), false, None))
        } else {
            match spec_type {
                SpecType::Gate => ctx.specs_data.feature_gates.get(spec_name_intern),
                SpecType::DynamicConfig => ctx.specs_data.dynamic_configs.get(spec_name_intern),
                SpecType::Experiment => ctx.specs_data.dynamic_configs.get(spec_name_intern),
                SpecType::Layer => ctx.specs_data.layer_configs.get(spec_name_intern),
                SpecType::ParameterStore => {
                    return Ok(evaluate_param_store_reason(ctx, spec_name.to_string())?);
                }
            }
            .map(|spec| spec.evaluation_view())
        };

        let pending_lazy = opt_spec.as_ref().is_some_and(|(_, pending, _)| *pending);
        let lazy_conditions = opt_spec.as_ref().and_then(|(_, _, conditions)| *conditions);
        let opt_spec = opt_spec.map(|(spec, _, _)| spec);
        if !RESUME && !continuing && try_apply_override(ctx, spec_name_intern, spec_type, opt_spec)
        {
            return Ok(Recognition::Recognized);
        }

        let reads_dynamic_configs =
            matches!(spec_type, SpecType::DynamicConfig | SpecType::Experiment);
        let unavailable_slots = ctx
            .unavailable_values
            .filter(|_| reads_dynamic_configs)
            .and_then(|values| values.get(spec_name_intern));

        if opt_spec.is_none() && unavailable_slots.is_some() {
            ctx.result.blob_unavailable = true;
            return Ok(Recognition::Recognized);
        }

        if !RESUME && (!continuing || matches!(lazy_resume, Some(SpecResume::Mapping))) {
            let mapped = try_apply_config_mapping(ctx, spec_name, spec_type, opt_spec);
            if is_suspended(ctx) {
                push_frame(ctx, ResumeFrame::Spec(SpecResume::Mapping));
                return Ok(Recognition::Recognized);
            }
            if mapped {
                return Ok(Recognition::Recognized);
            }
        }

        if !RESUME
            && (!continuing || matches!(lazy_resume, Some(SpecResume::Mapping | SpecResume::Cmab)))
        {
            let cmab = evaluate_cmab(ctx, spec_name, spec_type);
            if is_suspended(ctx) {
                push_frame(ctx, ResumeFrame::Spec(SpecResume::Cmab));
                return Ok(Recognition::Recognized);
            }
            if cmab {
                return Ok(Recognition::Recognized);
            }
        }

        if pending_lazy {
            ctx.result.blob_unavailable = true;
            ctx.result.pending_lazy_dynamic_config = Some(spec_name_intern.clone());
            suspend(ctx, ResumeFrame::Spec(SpecResume::Body));
            return Ok(Recognition::Recognized);
        }

        let Some(spec) = opt_spec else {
            return Ok(Recognition::Unrecognized);
        };

        if !RESUME
            && !matches!(
                lazy_resume,
                Some(SpecResume::Rule { .. } | SpecResume::Delegate { .. })
            )
        {
            if ctx.result.name.is_none() {
                ctx.result.name = Some(spec_name_intern.clone());
            }

            if ctx.result.id_type.is_none() {
                ctx.result.id_type = Some(spec.id_type().to_interned());
            }

            if ctx.result.version.is_none() {
                if let Some(version) = spec.version() {
                    ctx.result.version = Some(version);
                }
            }

            if matches!(spec_type, SpecType::Gate | SpecType::DynamicConfig) {
                ctx.result.served_version = spec.distinct_served_version();
            }

            if let Some(is_active) = spec.is_active() {
                ctx.result.is_experiment_active = is_active;
            }

            if let Some(has_shared_params) = spec.has_shared_params() {
                ctx.result.is_in_layer = has_shared_params;
            }

            if let Some(explicit_params) = spec.explicit_parameters() {
                ctx.result.explicit_parameters = Some(explicit_params);
            }

            if spec.uses_new_layer_eval() && matches!(spec_type, SpecType::Layer) {
                return if ctx.manual_layer_exposure_only && ctx.nested_count == 0 {
                    Ok(new_layer_eval::<false>(ctx, spec, linked)?)
                } else {
                    Ok(new_layer_eval::<true>(ctx, spec, linked)?)
                };
            }
        }

        let retained_conditions = ctx
            .retained_conditions
            .filter(|_| reads_dynamic_configs)
            .and_then(|configs| configs.get(spec_name_intern));
        let resume_delegate = matches!(lazy_resume, Some(SpecResume::Delegate { .. }));
        let (start, mut possible_matches, nested) = if let Some(
            SpecResume::Rule {
                index,
                possible,
                nested,
            }
            | SpecResume::Delegate {
                index,
                possible,
                nested,
            },
        ) = lazy_resume
        {
            (index, possible, nested)
        } else if RESUME {
            let frame = path.last().unwrap();
            ctx.nested_count = frame.depth;
            (
                frame.rule,
                PossibleSegmentMatches::default(),
                ctx.nested_count > 0,
            )
        } else {
            (0, PossibleSegmentMatches::default(), ctx.nested_count > 0)
        };
        let mut unknowns = Vec::new();
        for index in start..spec.rules_len() {
            let rule = spec.rule(index);
            unknowns.clear();
            let unknowns_out = nested.then_some(&mut unknowns);
            let bindings = linked.map(|node| node.rule(index));
            let matched = if resume_delegate && index == start {
                Ok(Membership::Known(true))
            } else if RESUME && index == start && !continuing {
                run_rule::<true>(
                    ctx,
                    rule,
                    bindings,
                    retained_conditions,
                    lazy_conditions,
                    unknowns_out,
                    path,
                )
            } else {
                run_rule::<false>(
                    ctx,
                    rule,
                    bindings,
                    retained_conditions,
                    lazy_conditions,
                    unknowns_out,
                    &mut [],
                )
            }
            .map_err(|stop| stop.at_rule(index))?;

            if is_suspended(ctx) {
                push_frame(
                    ctx,
                    ResumeFrame::Spec(SpecResume::Rule {
                        index,
                        possible: possible_matches.into_owned(),
                        nested,
                    }),
                );
                return Ok(Recognition::Recognized);
            }
            if ctx.result.unsupported || ctx.result.pending_lazy_dynamic_config.is_some() {
                return Ok(Recognition::Recognized);
            }

            if matched == Membership::Missing {
                if matches!(spec_type, SpecType::Layer)
                    && rule.has_shared_control_experiments()
                    && !evaluate_pass_percentage(ctx, rule, spec.salt())
                {
                    continue;
                }
                if ctx.nested_count == 0 || spec.entity().as_str() != "segment" {
                    return Ok(needs_id_list(ctx));
                }
                let outcome = rule.config_delegate().is_none().then(|| {
                    let did_pass = evaluate_pass_percentage(ctx, rule, spec.salt());
                    matched_rule_value(spec, rule, did_pass).1
                });
                let membership =
                    match possible_matches.observe_unknown_rule(spec, index, &unknowns, outcome) {
                        SegmentDecision::Continue => continue,
                        SegmentDecision::NeedsList => return Ok(needs_id_list(ctx)),
                        SegmentDecision::Decided(value) => value,
                    };
                // Membership is certain, but neither rule ID nor sampling rate is.
                ctx.result.bool_value = membership;
                ctx.result.json_value = Some(DynamicReturnable::from_bool(membership));
                ctx.result.rule_id = None;
                ctx.result.rule_pass_percentage = None;
                ctx.finalize_evaluation_values(None, spec.forward_all_exposures());
                return Ok(Recognition::Recognized);
            }

            if matched == Membership::Known(false) {
                continue;
            }

            if possible_matches.membership.is_some() && rule.config_delegate().is_some() {
                return Ok(needs_id_list(ctx));
            }

            if matches!(spec_type, SpecType::Layer) && rule.has_shared_control_experiments() {
                if !evaluate_pass_percentage(ctx, rule, spec.salt()) {
                    continue;
                }

                let return_value = rule.return_value();
                ctx.result.bool_value = return_value.bool_value() == Some(true);
                ctx.result.json_value = Some(return_value.to_owned());
                ctx.result.rule_id = Some(rule.id().to_interned());
                ctx.result.group_name = None;
                ctx.result.is_experiment_group = false;
                ctx.result.shared_control_experiments = rule.shared_control_experiments();
                ctx.finalize_evaluation_values(rule.sampling_rate(), spec.forward_all_exposures());
                return Ok(Recognition::Recognized);
            }

            let delegated = evaluate_config_delegate(ctx, rule)?;
            if is_suspended(ctx) {
                push_frame(
                    ctx,
                    ResumeFrame::Spec(SpecResume::Delegate {
                        index,
                        possible: possible_matches.into_owned(),
                        nested,
                    }),
                );
                return Ok(Recognition::Recognized);
            }
            if delegated {
                ctx.result.rule_pass_percentage =
                    matches!(spec_type, SpecType::Gate).then(|| rule.pass_percentage());
                ctx.finalize_evaluation_values(rule.sampling_rate(), spec.forward_all_exposures());
                return Ok(Recognition::Recognized);
            }

            let did_pass = evaluate_pass_percentage(ctx, rule, spec.salt());
            let (return_value, bool_value) = matched_rule_value(spec, rule, did_pass);
            if possible_matches
                .membership
                .is_some_and(|prior| prior != bool_value)
            {
                return Ok(needs_id_list(ctx));
            }
            ctx.result.bool_value = bool_value;
            ctx.result.blob_unavailable =
                unavailable_slots.is_some_and(|slots| slots.contains(&did_pass.then_some(index)));
            ctx.result.json_value = Some(return_value.to_owned());
            ctx.result.rule_id = Some(rule.id().to_interned());
            ctx.result.rule_pass_percentage =
                matches!(spec_type, SpecType::Gate).then(|| rule.pass_percentage());
            ctx.result.group_name = rule.group_name().map(InternedStrRef::to_interned);
            ctx.result.is_experiment_group = rule.is_experiment_group();
            ctx.result.is_experiment_active = spec.is_active().unwrap_or(false);
            ctx.finalize_evaluation_values(rule.sampling_rate(), spec.forward_all_exposures());
            return Ok(Recognition::Recognized);
        }

        if possible_matches
            .membership
            .is_some_and(|prior| prior != spec.default_value().bool_value().unwrap_or(false))
        {
            return Ok(needs_id_list(ctx));
        }
        apply_spec_default(
            ctx,
            spec,
            unavailable_slots.is_some_and(|slots| slots.contains(&None)),
        );
        Ok(Recognition::Recognized)
    }
}

fn needs_id_list(ctx: &mut EvaluatorContext) -> Recognition {
    ctx.missing_id_list = MissingIdList::Required;
    Recognition::Recognized
}

fn apply_spec_default(ctx: &mut EvaluatorContext<'_>, spec: SpecView<'_>, blob_unavailable: bool) {
    let value = spec.default_value();
    ctx.result.bool_value = value.bool_value() == Some(true);
    ctx.result.blob_unavailable = blob_unavailable;
    ctx.result.json_value = Some(value.to_owned());
    ctx.result.rule_id = Some(if spec.enabled() {
        InternedString::default_rule_id()
    } else {
        DISABLED_RULE.clone()
    });
    ctx.result.rule_pass_percentage = None;
    ctx.finalize_evaluation_values(None, spec.forward_all_exposures());
}

fn new_layer_eval<'a, const BUILD_VALUES: bool>(
    ctx: &mut EvaluatorContext<'a>,
    spec: SpecView<'a>,
    linked: Option<&'a Node>,
) -> Result<Recognition, StatsigErr> {
    let mut has_passed_rule = false;
    let mut passed = false;
    let mut rule_id = Some(InternedString::default_rule_id());
    let mut delegate_name: Option<InternedString> = None;
    let mut values = LayerValues::new(BUILD_VALUES && ctx.native_layer_values);
    let mut group_name: Option<InternedString> = None;
    let mut is_experiment_group = false;
    let mut is_experiment_active = false;
    let mut explicit_parameters: Option<ExplicitParameters> = None;
    let mut secondary_exposures: Vec<SecondaryExposure> = Vec::new();
    let mut undelegated_secondary_exposures: Vec<SecondaryExposure> = Vec::new();

    let list_mode = ctx.missing_id_list;
    for index in 0..spec.rules_len() {
        let rule = spec.rule(index);
        let outcome = evaluate_standalone_rule(ctx, rule, linked.map(|node| node.rule(index)))?;
        let rule_secondary_exposures = std::mem::take(&mut ctx.result.secondary_exposures);
        secondary_exposures.extend(rule_secondary_exposures.iter().cloned());
        undelegated_secondary_exposures.extend(rule_secondary_exposures);

        if ctx.result.unsupported || ctx.result.pending_lazy_dynamic_config.is_some() {
            return Ok(Recognition::Recognized);
        }

        if outcome == Membership::Missing {
            if (has_passed_rule && layer_rule_is_skipped_after_match(ctx, rule))
                || !evaluate_pass_percentage(ctx, rule, spec.salt())
            {
                continue;
            }
            return Ok(needs_id_list(ctx));
        }

        if outcome == Membership::Known(false) {
            continue;
        }

        let did_pass = evaluate_pass_percentage(ctx, rule, spec.salt());
        if !did_pass {
            continue;
        }

        if rule.has_shared_control_experiments() {
            if has_passed_rule {
                continue;
            }

            passed = ctx.result.bool_value;
            if BUILD_VALUES {
                values.add(rule.return_value(), rule.id());
            }
            rule_id = Some(rule.id().to_interned());
            ctx.result.shared_control_experiments = rule.shared_control_experiments();
            break;
        }

        let parent_nested_count = ctx.nested_count;
        if evaluate_config_delegate(ctx, rule)? {
            if has_passed_rule {
                if ctx.missing_id_list == MissingIdList::Required {
                    ctx.nested_count = parent_nested_count;
                    ctx.missing_id_list = list_mode;
                }
                ctx.result.blob_unavailable = false;
                ctx.result.pending_lazy_dynamic_config = None;
                continue;
            }
            if ctx.result.blob_unavailable || ctx.missing_id_list == MissingIdList::Required {
                return Ok(Recognition::Recognized);
            }
            // An accepted delegate precedes every contributing layer rule.
            // A manual exposure also needs to know whether it returned a value.
            let Some(delegate_value) = &ctx.result.json_value else {
                continue;
            };

            let delegate_rule_id = ctx
                .result
                .rule_id
                .clone()
                .unwrap_or_else(InternedString::default_rule_id);
            if BUILD_VALUES {
                values.add(
                    ReturnableRef::Owned(delegate_value),
                    (&delegate_rule_id).into(),
                );
            }

            secondary_exposures.append(&mut ctx.result.secondary_exposures);
            ctx.result.secondary_exposures.clear();
            passed = ctx.result.bool_value;
            delegate_name = ctx.result.config_delegate.clone();
            group_name = ctx.result.group_name.clone();
            rule_id = Some(delegate_rule_id);
            is_experiment_group = ctx.result.is_experiment_group;
            is_experiment_active = ctx.result.is_experiment_active;
            explicit_parameters = ctx.result.explicit_parameters.clone();
        } else {
            passed = ctx.result.bool_value;
            if BUILD_VALUES {
                values.add(rule.return_value(), rule.id());
            }
        }
        has_passed_rule = true;
    }
    if BUILD_VALUES {
        // Rule processing is complete. A matched rule can affect assignment even if it adds no keys.
        let (value, rule_ids) =
            values.finish(spec.default_value(), ctx.reuse_default_only_layer_values);
        ctx.result.json_value = Some(value);
        ctx.result.parameter_rule_ids = Some(rule_ids);
    } else {
        // Manual layer events take their rule ID from the fresh evaluation itself.
        ctx.result.json_value = None;
        ctx.result.parameter_rule_ids = None;
    }
    ctx.result.bool_value = passed;
    ctx.result.config_delegate = delegate_name;
    ctx.result.group_name = group_name;
    ctx.result.rule_id = rule_id;
    ctx.result.is_experiment_group = is_experiment_group;
    ctx.result.is_experiment_active = is_experiment_active;
    ctx.result.explicit_parameters = explicit_parameters;
    ctx.result.secondary_exposures = secondary_exposures;
    ctx.result.undelegated_secondary_exposures = Some(undelegated_secondary_exposures);
    ctx.result.rule_pass_percentage = None;
    ctx.finalize_evaluation_values(None, spec.forward_all_exposures());
    Ok(Recognition::Recognized)
}

fn layer_rule_is_skipped_after_match(ctx: &EvaluatorContext, rule: RuleRef<'_>) -> bool {
    rule.has_shared_control_experiments()
        || rule.config_delegate().is_some_and(|name| {
            name.get_from(&ctx.specs_data.dynamic_configs.0).is_some()
                || delegate_is_withheld(ctx, name)
        })
}

fn active_mapping_rule<'a>(
    phase: &OverrideRule,
    rules: &'a HashMap<String, Rule>,
    now: i64,
) -> Option<RuleRef<'a>> {
    if phase.start_time.unwrap_or_default() > now {
        return None;
    }
    rules.get(&phase.rule_name).map(RuleRef::from)
}

fn try_apply_config_mapping(
    ctx: &mut EvaluatorContext,
    spec_name: &str,
    spec_type: &SpecType,
    opt_spec: Option<SpecView<'_>>,
) -> bool {
    let overrides = match &ctx.specs_data.overrides {
        Some(overrides) => overrides,
        None => return false,
    };

    let override_rules = match &ctx.specs_data.override_rules {
        Some(override_rules) => override_rules,
        None => return false,
    };

    let mapping_list = match overrides.get(spec_name) {
        Some(mapping_list) => mapping_list,
        None => return false,
    };

    let spec_salt = match opt_spec {
        Some(spec) => spec.salt(),
        None => InternedString::empty_ref().into(),
    };

    let saved = match take_frame(ctx) {
        Some(ResumeFrame::Mapping(saved)) => Some(saved),
        Some(_) => unreachable!("mapping continuation frame"),
        None => None,
    };
    let depth = saved.as_ref().map_or(ctx.nested_count, |saved| saved.depth);
    // A continuation retains the enclosing version even while a nested target
    // owns the current result. No completed mapping phase runs a second time.
    let enclosing_version = saved.as_ref().map_or_else(
        || if depth > 0 { ctx.result.version } else { None },
        |saved| saved.enclosing_version,
    );
    let first_mapping = saved.as_ref().map_or(0, |saved| saved.mapping);
    'mappings: for (mapping_index, mapping) in mapping_list.iter().enumerate().skip(first_mapping) {
        let resuming_mapping = saved
            .as_ref()
            .filter(|saved| saved.mapping == mapping_index);
        let mut needs_id_list = resuming_mapping.is_some_and(|saved| saved.needs_id_list);
        let first_phase = resuming_mapping.map_or(0, |saved| saved.phase);
        for (phase_index, override_rule) in mapping.rules.iter().enumerate().skip(first_phase) {
            let Some(rule) = active_mapping_rule(override_rule, override_rules, ctx.time_millis())
            else {
                continue;
            };
            let at_target =
                resuming_mapping.is_some_and(|saved| saved.at_target && saved.phase == phase_index);
            if !at_target {
                let outcome = evaluate_standalone_rule(ctx, rule, None);
                if is_suspended(ctx) {
                    push_frame(
                        ctx,
                        ResumeFrame::Mapping(MappingResume {
                            mapping: mapping_index,
                            phase: phase_index,
                            at_target: false,
                            needs_id_list,
                            depth,
                            enclosing_version,
                        }),
                    );
                    return true;
                }
                let matched = match outcome {
                    Ok(_) if ctx.result.pending_lazy_dynamic_config.is_some() => return true,
                    Ok(_) if ctx.result.unsupported => false,
                    Ok(Membership::Missing) => {
                        needs_id_list |= evaluate_pass_percentage(ctx, rule, spec_salt);
                        false
                    }
                    Ok(Membership::Known(value)) => value,
                    Err(_) => false,
                };
                ctx.reset_result_at_depth(depth);
                ctx.result.version = enclosing_version;
                if !matched || !evaluate_pass_percentage(ctx, rule, spec_salt) {
                    continue;
                }
                ctx.result.override_config_name = Some(mapping.new_config_name.clone());
            }
            let recognition = Evaluator::evaluate_nested(ctx, &mapping.new_config_name, spec_type);
            if is_suspended(ctx) {
                push_frame(
                    ctx,
                    ResumeFrame::Mapping(MappingResume {
                        mapping: mapping_index,
                        phase: phase_index,
                        at_target: true,
                        needs_id_list,
                        depth,
                        enclosing_version,
                    }),
                );
                return true;
            }
            if matches!(recognition, Ok(Recognition::Recognized)) {
                return true;
            }
            ctx.reset_result_at_depth(depth);
            ctx.result.version = enclosing_version;
            continue 'mappings;
        }
        if needs_id_list && mapping_target_may_resolve(ctx, &mapping.new_config_name, spec_type) {
            ctx.missing_id_list = MissingIdList::Required;
            return true;
        }
    }

    false
}

fn mapping_target_may_resolve(
    ctx: &mut EvaluatorContext,
    target: &InternedString,
    spec_type: &SpecType,
) -> bool {
    if target_has_value(ctx, target, spec_type) {
        return true;
    }
    let (Some(aliases), Some(rules)) = (&ctx.specs_data.overrides, &ctx.specs_data.override_rules)
    else {
        return false;
    };
    let Some(first) = aliases.get(target.as_str()) else {
        return false;
    };
    // The alias has no spec of its own. Check where this user could be sent
    // without reporting the check as an actual evaluation.
    let mut probe = ctx.for_probe(ctx.recorded.clone());
    let now = ctx.time_millis();
    let mut seen = std::collections::HashSet::new();
    let mut pending = vec![first];
    while let Some(mappings) = pending.pop() {
        for mapping in mappings {
            let dest = &mapping.new_config_name;
            let has_value = target_has_value(ctx, dest, spec_type);
            let next = aliases.get(dest.as_str());
            if !has_value && next.is_none() {
                continue;
            }
            let active = mapping
                .rules
                .iter()
                .filter_map(|phase| active_mapping_rule(phase, rules, now))
                .any(|rule| {
                    probe.reset_result_at_depth(ctx.nested_count);
                    probe.missing_id_list = MissingIdList::UseSpecDefault;
                    if !evaluate_pass_percentage(
                        &mut probe,
                        rule,
                        InternedString::empty_ref().into(),
                    ) {
                        return false;
                    }
                    matches!(
                        ctx.run_probe(&mut probe, |probe| evaluate_standalone_rule(
                            probe, rule, None
                        )),
                        Ok(Membership::Known(true) | Membership::Missing)
                    ) && !probe.result.unsupported
                });
            if !active || !seen.insert(dest) {
                continue;
            }
            if has_value {
                return true;
            }
            if let Some(next) = next {
                pending.push(next);
            }
        }
    }
    false
}

fn target_has_value(ctx: &EvaluatorContext, target: &InternedString, spec_type: &SpecType) -> bool {
    let specs = ctx.specs_data;
    let name = target.as_str();
    let has_spec = match spec_type {
        SpecType::Gate => specs.feature_gates.get(target).is_some(),
        SpecType::DynamicConfig | SpecType::Experiment => {
            specs.dynamic_configs.get(target).is_some()
                || ctx
                    .unavailable_values
                    .is_some_and(|v| v.contains_key(target))
                || (matches!(spec_type, SpecType::Experiment)
                    && specs
                        .cmab_configs
                        .as_ref()
                        .is_some_and(|configs| configs.contains_key(name)))
        }
        // The other getters don't use the missing-list fallback.
        SpecType::Layer | SpecType::ParameterStore => return true,
    };
    // A local override may supply the entire target. Check for its presence
    // without evaluating it for the user or emitting nested events.
    has_spec
        || ctx.override_adapter.is_some_and(|adapter| {
            if let Some(local) = adapter.as_local_override_adapter() {
                return ctx
                    .user
                    .with_public_user(|user| local.has_override_for_user(user, name, spec_type));
            }
            ctx.recorded
                .overrides
                .as_ref()
                .and_then(|calls| calls.get(&(*spec_type, target.clone()))?.front())
                .is_none_or(Option::is_some)
        })
}

fn has_any_override(
    adapter: &dyn crate::OverrideAdapter,
    spec_name: &str,
    spec_type: &SpecType,
) -> bool {
    match spec_type {
        SpecType::Gate => adapter.has_any_overrides_for_gate(spec_name),
        SpecType::DynamicConfig => adapter.has_any_overrides_for_dynamic_config(spec_name),
        SpecType::Experiment => adapter.has_any_overrides_for_experiment(spec_name),
        SpecType::Layer => adapter.has_any_overrides_for_layer(spec_name),
        SpecType::ParameterStore => adapter.has_any_overrides_for_parameter_store(spec_name),
    }
}

fn try_apply_override(
    ctx: &mut EvaluatorContext,
    name: &InternedString,
    spec_type: &SpecType,
    opt_spec: Option<SpecView<'_>>,
) -> bool {
    let Some(adapter) = ctx.override_adapter else {
        return false;
    };
    let spec_name = name.as_str();
    let custom = adapter.as_local_override_adapter().is_none();
    if ctx.is_probe && custom {
        match ctx
            .recorded
            .overrides
            .as_mut()
            .and_then(|calls| calls.get_mut(&(*spec_type, name.clone()))?.pop_front())
        {
            Some(Some(result)) => ctx.result = Arc::unwrap_or_clone(result),
            Some(None) => return false,
            None => ctx.missing_id_list = MissingIdList::Required,
        }
        return true;
    }

    let applied = has_any_override(adapter.as_ref(), spec_name, spec_type)
        && ctx.user.with_public_user(|user| match spec_type {
            SpecType::Gate => adapter.get_gate_override(user, spec_name, &mut ctx.result),

            SpecType::DynamicConfig => {
                adapter.get_dynamic_config_override(user, spec_name, &mut ctx.result)
            }

            SpecType::Experiment => {
                let override_spec = opt_spec.map(SpecView::materialize);
                adapter.get_experiment_override(user, spec_name, &mut ctx.result, override_spec)
            }

            SpecType::Layer => adapter.get_layer_override(user, spec_name, &mut ctx.result),

            SpecType::ParameterStore => {
                adapter.get_parameter_store_override(user, spec_name, &mut ctx.result)
            }
        });
    if custom
        && matches!(
            ctx.missing_id_list,
            MissingIdList::Track | MissingIdList::Observed
        )
    {
        let observed = ctx.recorded.overrides.get_or_insert_with(Default::default);
        observed
            .entry((*spec_type, name.clone()))
            .or_default()
            .push_back(applied.then(|| Arc::new(ctx.result.clone())));
    }
    applied
}

fn matched_rule_value<'a>(
    spec: SpecView<'a>,
    rule: RuleRef<'a>,
    did_pass: bool,
) -> (ReturnableRef<'a>, bool) {
    let value = if did_pass {
        rule.return_value()
    } else {
        spec.default_value()
    };
    (value, value.bool_value().unwrap_or(did_pass))
}

fn evaluate_standalone_rule<'a>(
    ctx: &mut EvaluatorContext<'a>,
    rule: RuleRef<'a>,
    bindings: Option<&'a [Arc<ResolvedCondition>]>,
) -> Result<Membership, StatsigErr> {
    match run_rule::<false>(ctx, rule, bindings, None, None, None, &mut []) {
        Err(Stop::FirstMiss(mut path)) => completed(run_rule::<true>(
            ctx, rule, bindings, None, None, None, &mut path,
        )),
        outcome => completed(outcome),
    }
}

// Nested evaluations report dependencies. List membership can suspend evaluation.
fn must_evaluate_after_failure(condition: &Condition) -> bool {
    matches!(
        condition.compiled_condition_type,
        ConditionType::PassGate | ConditionType::FailGate | ConditionType::ExperimentGroup
    ) || matches!(
        condition.compiled_operator,
        ConditionOperator::InSegmentList | ConditionOperator::NotInSegmentList
    )
}

fn run_rule<'a, const RESUME: bool>(
    ctx: &mut EvaluatorContext<'a>,
    rule: RuleRef<'a>,
    bindings: Option<&'a [Arc<ResolvedCondition>]>,
    retained_conditions: Option<&'a ConditionMap>,
    lazy_conditions: Option<&'a ConditionMap>,
    mut unknowns: Option<&mut Vec<&'a Condition>>,
    path: &mut [Frame],
) -> Eval<Membership> {
    let saved = match take_frame(ctx) {
        Some(ResumeFrame::Rule(saved)) => Some(saved),
        None => None,
        Some(_) => unreachable!("rule continuation frame"),
    };
    let continuing = saved.is_some();
    let condition_map = lazy_conditions.unwrap_or(&ctx.specs_data.condition_map);
    let condition_at = |index: usize| {
        bindings
            .and_then(|all| all[index].condition.as_ref())
            .or_else(|| {
                resolve_condition(rule.condition_id(index), condition_map, retained_conditions)
            })
    };
    let (start, mut known_conditions_pass, mut has_missing_list, list_mode) =
        if let Some(saved) = saved {
            if let Some(unknowns) = unknowns.as_mut() {
                unknowns.extend(saved.unknowns.into_iter().filter_map(condition_at));
            }
            (saved.index, saved.prefix, saved.missing, saved.list_mode)
        } else if RESUME {
            let frame = path.last().unwrap();
            ctx.nested_count = frame.depth;
            (frame.condition, frame.prefix, false, ctx.missing_id_list)
        } else {
            (0, true, false, ctx.missing_id_list)
        };
    for index in start..rule.conditions_len() {
        // This opt-in path also skips nested exposures and unsupported tails.
        if !known_conditions_pass && ctx.stop_after_rule_failure {
            break;
        }
        let resolved = bindings.map(|conditions| &conditions[index]);
        // Retained and lazy definitions still use the original lookup.
        let Some(condition) = resolved
            .and_then(|entry| entry.condition.as_ref())
            .or_else(|| {
                resolve_condition(
                    rule.condition_id(index),
                    lazy_conditions.unwrap_or(&ctx.specs_data.condition_map),
                    retained_conditions,
                )
            })
        else {
            log_w!(
                TAG,
                "Unsupported - Condition not found: {}",
                rule.condition_id(index).as_str()
            );
            ctx.result.bool_value = false;
            ctx.result.unsupported = true;
            return Ok(Membership::Known(false));
        };

        // An unresolved list alone is not a known failure.
        if ctx.skip_pure_failed_rule_conditions
            && !known_conditions_pass
            && !must_evaluate_after_failure(condition)
        {
            continue;
        }

        if RESUME && index == start && !continuing {
            resume_condition(ctx, condition, path)?
        } else {
            if let Some(name) = resolved.and_then(|entry| entry.gate.as_ref()) {
                evaluate_gate_by_name::<false>(
                    ctx,
                    name,
                    matches!(condition.compiled_condition_type, ConditionType::FailGate),
                    &mut [],
                )
            } else {
                evaluate_condition(ctx, condition)
            }
            .map_err(|stop| stop.at_condition(index, known_conditions_pass, ctx.nested_count))?
        };
        if is_suspended(ctx) {
            let recorded_unknowns = unknowns
                .as_ref()
                .map(|unknowns| {
                    (0..index)
                        .filter(|prior| {
                            condition_at(*prior).is_some_and(|condition| {
                                unknowns
                                    .iter()
                                    .any(|unknown| std::ptr::eq(condition, *unknown))
                            })
                        })
                        .collect()
                })
                .unwrap_or_default();
            push_frame(
                ctx,
                ResumeFrame::Rule(RuleResume {
                    index,
                    prefix: known_conditions_pass,
                    missing: has_missing_list,
                    list_mode,
                    unknowns: recorded_unknowns,
                }),
            );
            return Ok(Membership::Known(false));
        }
        if ctx.result.pending_lazy_dynamic_config.is_some() {
            return Ok(Membership::Known(false));
        }
        if ctx.missing_id_list == MissingIdList::Required {
            ctx.missing_id_list = list_mode;
            // A rule can't require opposite answers to the same lookup.
            known_conditions_pass = known_conditions_pass
                && !(0..index).any(|earlier| {
                    resolve_condition(
                        rule.condition_id(earlier),
                        lazy_conditions.unwrap_or(&ctx.specs_data.condition_map),
                        retained_conditions,
                    )
                    .is_some_and(|other| condition.contradicts_membership(other))
                });
            has_missing_list = true;
            if let Some(unknowns) = &mut unknowns {
                unknowns.push(condition);
            }
        } else if !ctx.result.bool_value {
            known_conditions_pass = false;
        }
    }

    ctx.result.bool_value = known_conditions_pass && !has_missing_list;
    if known_conditions_pass && has_missing_list {
        return Ok(Membership::Missing);
    }
    Ok(Membership::Known(ctx.result.bool_value))
}

fn resume_condition<'a>(
    ctx: &mut EvaluatorContext<'a>,
    condition: &'a Condition,
    path: &mut [Frame],
) -> Eval<()> {
    let (_, children) = path.split_last_mut().unwrap();
    if children.is_empty() {
        // The lookup (including a possible remote observation) already ran.
        ctx.result.bool_value = apply_id_list_operator(ctx, condition.compiled_operator, None);
        return Ok(());
    }
    let target = condition
        .target_value
        .as_ref()
        .map(EvaluatorValue::as_value_ref)
        .unwrap_or_else(|| EvaluatorValue::empty().as_value_ref());
    evaluate_nested_gate::<true>(
        ctx,
        target,
        matches!(condition.compiled_condition_type, ConditionType::FailGate),
        children,
    )
}

fn evaluate_condition<'a>(ctx: &mut EvaluatorContext<'a>, condition: &'a Condition) -> Eval<()> {
    let temp_value: Option<DynamicValue>;
    let target_value = condition
        .target_value
        .as_ref()
        .map(EvaluatorValue::as_value_ref)
        .unwrap_or_else(|| EvaluatorValue::empty().as_value_ref());

    let value: UserValueRef<'_> = match condition.compiled_condition_type {
        ConditionType::Public => {
            ctx.result.bool_value = true;
            return Ok(());
        }
        ConditionType::PassGate => {
            return evaluate_nested_gate::<false>(ctx, target_value, false, &mut []);
        }
        ConditionType::FailGate => {
            return evaluate_nested_gate::<false>(ctx, target_value, true, &mut []);
        }
        ConditionType::ExperimentGroup => {
            let group_name = evaluate_experiment_group(ctx, &condition.field)?;
            if is_suspended(ctx) {
                return Ok(());
            }
            match group_name {
                Some(name) => {
                    temp_value = Some(DynamicValue::from(name));
                    temp_value.as_ref().map(UserValueRef::Dynamic)
                }
                None => None,
            }
        }
        ConditionType::UaBased => match ctx.user.get_user_value(&condition.field) {
            Some(value) => Some(value),
            None if ctx.is_probe && ctx.recorded.ua_parser_failed => None,
            None => {
                temp_value = UserAgentParser::get_value_from_user_agent(
                    ctx.user,
                    &condition.field,
                    &mut ctx.result.override_reason,
                    ctx.should_user_third_party_parser,
                );
                temp_value.as_ref().map(UserValueRef::Dynamic)
            }
        },
        ConditionType::IpBased => match ctx.user.get_user_value(&condition.field) {
            Some(value) => Some(value),
            None if ctx.is_probe && ctx.recorded.country_lookup_failed => None,
            None => {
                temp_value = CountryLookup::get_value_from_ip(ctx.user, &condition.field, ctx);
                temp_value.as_ref().map(UserValueRef::Dynamic)
            }
        },
        ConditionType::UserField => ctx.user.get_user_value(&condition.field),
        ConditionType::EnvironmentField => {
            temp_value = ctx
                .user
                .get_environment_field(&condition.field, Some(ctx.specs_data));
            temp_value.as_ref().map(UserValueRef::Dynamic)
        }
        ConditionType::CurrentTime => {
            temp_value = Some(DynamicValue::for_timestamp_evaluation(ctx.time_millis()));
            temp_value.as_ref().map(UserValueRef::Dynamic)
        }
        ConditionType::UserBucket => {
            temp_value = Some(get_hash_for_user_bucket(ctx, condition));
            temp_value.as_ref().map(UserValueRef::Dynamic)
        }
        ConditionType::TargetApp => ctx.app_id.map(UserValueRef::Dynamic),
        ConditionType::UnitId => ctx.user.get_unit_id(&condition.id_type),
        ConditionType::Unknown => {
            log_w!(
                TAG,
                "Unsupported - Unknown condition type: {}",
                condition.condition_type.as_str()
            );
            ctx.result.unsupported = true;
            return Ok(());
        }
    }
    .unwrap_or(UserValueRef::Dynamic(&EMPTY_DYNAMIC_VALUE));

    if matches!(
        condition.compiled_condition_type,
        ConditionType::UaBased | ConditionType::IpBased
    ) {
        if let Some(reason) = ctx
            .result
            .override_reason
            .filter(|reason| crate::EvaluationDetails::is_parser_not_loaded(reason))
        {
            if ctx.is_probe {
                // Only the speculative path needed this unavailable parser.
                ctx.result.override_reason = None;
                ctx.missing_id_list = MissingIdList::Required;
            } else {
                ctx.parser_failure = Some(reason);
                // Recovery must use the same empty parser input as reporting.
                ctx.recorded.country_lookup_failed |=
                    reason == super::country_lookup::UNINITIALIZED_REASON;
                ctx.recorded.ua_parser_failed |=
                    reason == super::user_agent_parsing::ua_parser::UNINITIALIZED_REASON;
            }
        }
    }

    ctx.result.bool_value = match condition.compiled_operator {
        ConditionOperator::Missing => {
            log_w!(TAG, "Unsupported - Operator is None",);
            ctx.result.unsupported = true;
            return Ok(());
        }

        // numerical comparisons
        op @ (ConditionOperator::Gt
        | ConditionOperator::Gte
        | ConditionOperator::Lt
        | ConditionOperator::Lte) => compare_numbers(value, target_value, op),

        // version comparisons
        op @ (ConditionOperator::VersionGt
        | ConditionOperator::VersionGte
        | ConditionOperator::VersionLt
        | ConditionOperator::VersionLte
        | ConditionOperator::VersionEq
        | ConditionOperator::VersionNeq) => compare_versions(value, target_value, op),

        // string/array comparisons
        op @ (ConditionOperator::Any
        | ConditionOperator::NoneOf
        | ConditionOperator::StrStartsWithAny
        | ConditionOperator::StrEndsWithAny
        | ConditionOperator::StrContainsAny
        | ConditionOperator::StrContainsNone) => compare_strings_in_array(value, target_value, op),
        op @ (ConditionOperator::AnyCaseSensitive | ConditionOperator::NoneCaseSensitive) => {
            compare_case_sensitive_strings_in_array(value, target_value, op)
        }
        ConditionOperator::StrMatches => compare_str_with_regex(value, target_value),

        // time comparisons
        op @ (ConditionOperator::Before | ConditionOperator::After | ConditionOperator::On) => {
            compare_time(value, target_value, op)
        }
        ConditionOperator::InCronWindow => {
            let Some(window) = condition.compiled_cron_window.as_ref() else {
                log_w!(TAG, "Unsupported - Invalid cron window target value");
                ctx.result.unsupported = true;
                return Ok(());
            };
            let Some(timestamp_millis) = value.timestamp_value().or(value.int_value()) else {
                log_w!(TAG, "Unsupported - Cron window requires a timestamp value");
                ctx.result.unsupported = true;
                return Ok(());
            };
            window.is_active_at_millis(timestamp_millis)
        }

        // strict equals
        ConditionOperator::Eq => target_value.is_equal_to_user_value(value),
        ConditionOperator::Neq => !target_value.is_equal_to_user_value(value),

        // id_lists
        ConditionOperator::InSegmentList | ConditionOperator::NotInSegmentList => {
            evaluate_id_list(ctx, condition, value, target_value)?
        }

        op @ (ConditionOperator::ArrayContainsAny
        | ConditionOperator::ArrayContainsNone
        | ConditionOperator::ArrayContainsAll
        | ConditionOperator::NotArrayContainsAll) => compare_arrays(value, target_value, op),

        ConditionOperator::Unknown => {
            log_w!(
                TAG,
                "Unsupported - Unknown operator: {}",
                condition.operator.as_deref().unwrap_or_default()
            );
            ctx.result.unsupported = true;
            return Ok(());
        }
    };

    Ok(())
}

fn evaluate_id_list(
    ctx: &mut EvaluatorContext<'_>,
    condition: &Condition,
    value: UserValueRef<'_>,
    target_value: EvaluatorValueRef<'_>,
) -> Eval<bool> {
    let op = condition.compiled_operator;
    let (Some(list), Some(id)) = (target_value.string_value(), value.string_value()) else {
        return Ok(apply_id_list_operator(ctx, op, Some(false)));
    };
    let unit_id_type = matches!(condition.compiled_condition_type, ConditionType::UnitId)
        .then_some(condition.id_type.value.as_str());
    let membership = ctx.resolve_id_list_membership(list, id, unit_id_type);
    if membership.is_none()
        && ctx.missing_id_list == MissingIdList::Track
        && !ctx.nested_gate_memo.is_empty()
        && ctx.parser_failure.is_none()
        && !ctx.result.unsupported
        && ctx.recorded.overrides.is_none()
        && ctx.recorded.cmab_draws.is_empty()
    {
        ctx.missing_id_list = MissingIdList::Observed;
        return Err(Stop::FirstMiss(Vec::new()));
    }
    Ok(apply_id_list_operator(ctx, op, membership))
}

fn apply_id_list_operator(
    ctx: &mut EvaluatorContext<'_>,
    op: ConditionOperator,
    result: Option<bool>,
) -> bool {
    if result.is_none() && ctx.missing_id_list == MissingIdList::Track {
        ctx.missing_id_list = MissingIdList::Observed;
    }
    let is_exclusion = matches!(op, ConditionOperator::NotInSegmentList);
    match result {
        Some(is_member) => is_member != is_exclusion,
        None if ctx.missing_id_list == MissingIdList::Required => false,
        None if ctx.missing_id_list == MissingIdList::UseSpecDefault => {
            ctx.missing_id_list = MissingIdList::Required;
            false
        }
        None if ctx.missing_id_list == MissingIdList::Legacy && ctx.unresolved_missing_id_lists => {
            ctx.result.unsupported = true;
            false
        }
        // Legacy behavior treats a missing list as empty.
        None => is_exclusion,
    }
}

fn evaluate_experiment_group<'a>(
    ctx: &mut EvaluatorContext<'a>,
    experiment_name: &Option<DynamicString>,
) -> Result<Option<String>, StatsigErr> {
    let exp_name = match experiment_name {
        Some(name) => &name.value,
        None => {
            return Ok(None);
        }
    };

    // Experiment-group conditions are evaluated from the same pinned snapshot as
    // their containing gate. This keeps scoped snapshot sessions config-only and
    // avoids routing a nested evaluation through the public Statsig API.
    let (parent_result, parent_nested_count) = match take_frame(ctx) {
        Some(ResumeFrame::Experiment { parent, depth }) => (*parent, depth),
        Some(_) => unreachable!("experiment-group continuation frame"),
        None => {
            let parent_result = std::mem::take(&mut ctx.result);
            let depth = ctx.nested_count;
            if let Err(error) = ctx.prep_for_nested_evaluation() {
                ctx.result = parent_result;
                ctx.nested_count = depth;
                return Err(error);
            }
            (parent_result, depth)
        }
    };

    let recognition = Evaluator::evaluate_nested(ctx, exp_name, &SpecType::Experiment);
    if is_suspended(ctx) {
        push_frame(
            ctx,
            ResumeFrame::Experiment {
                parent: Box::new(parent_result),
                depth: parent_nested_count,
            },
        );
        return Ok(None);
    }
    ctx.nested_count = parent_nested_count;
    if ctx.missing_id_list == MissingIdList::Required {
        // There is no experiment assignment to report for this dependency.
        ctx.result = parent_result;
        return Ok(None);
    }

    let recognized = matches!(&recognition, Ok(Recognition::Recognized));
    let group_name = match recognition {
        Ok(Recognition::Recognized) if !ctx.result.unsupported && !ctx.result.blob_unavailable => {
            ctx.result
                .group_name
                .as_ref()
                .map(|group_name| group_name.as_str().to_string())
        }
        Ok(_) => None,
        Err(error) => {
            ctx.result = parent_result;
            return Err(error);
        }
    };

    let nested_result = std::mem::take(&mut ctx.result);
    let unsupported = nested_result.unsupported;
    let pending_lazy = nested_result.pending_lazy_dynamic_config.clone();
    if ctx.capture_nested_experiment_exposures {
        ctx.nested_experiment_exposures
            .push(NestedExperimentExposure {
                experiment_name: exp_name.clone(),
                recognized,
                result: nested_result,
            });
    }

    ctx.result = parent_result;
    if let Some(name) = pending_lazy {
        ctx.result.blob_unavailable = true;
        ctx.result.pending_lazy_dynamic_config = Some(name);
    }
    if unsupported {
        ctx.result.unsupported = true;
    }

    Ok(group_name)
}

fn evaluate_nested_gate<'a, const RESUME: bool>(
    ctx: &mut EvaluatorContext<'a>,
    target_value: EvaluatorValueRef<'a>,
    is_fail_gate: bool,
    path: &mut [Frame],
) -> Eval<()> {
    // Reuse the resolved mmap handle for memoization, evaluation, and exposures.
    let resolved_name;
    let gate_name = match target_value.interned_string_value() {
        Some(InternedStrRef::Owned(name)) => name,
        Some(name) => {
            resolved_name = name.to_interned();
            &resolved_name
        }
        None => InternedString::empty_ref(),
    };

    evaluate_gate_by_name::<RESUME>(ctx, gate_name, is_fail_gate, path)
}

fn evaluate_gate_by_name<const RESUME: bool>(
    ctx: &mut EvaluatorContext,
    gate_name: &InternedString,
    is_fail_gate: bool,
    path: &mut [Frame],
) -> Eval<()> {
    let saved = match take_frame(ctx) {
        Some(ResumeFrame::Gate(saved)) => Some(saved),
        Some(_) => unreachable!("gate continuation frame"),
        None => None,
    };
    let continuing = saved.is_some();
    match if RESUME || continuing {
        None
    } else {
        ctx.nested_gate_memo.get(gate_name)
    } {
        Some(previous) => {
            ctx.result.bool_value = previous.bool_value;
            ctx.result.has_seen_analytical_gates = merge_analytical_gate_flags(
                ctx.result.has_seen_analytical_gates,
                previous.has_seen_analytical_gates,
            );
            match &previous.outcome {
                NestedGateOutcome::RequiresIdList => ctx.missing_id_list = MissingIdList::Required,
                NestedGateOutcome::Evaluated {
                    rule_id,
                    secondary_exposures,
                } => {
                    ctx.result.rule_id = rule_id.clone();
                    ctx.result
                        .secondary_exposures
                        .extend_from_slice(secondary_exposures);
                }
            }
            if let Some(metadata) = previous.sampling_metadata {
                ctx.set_sampling_metadata(metadata.sampling_rate, metadata.forward_all_exposures);
            }
        }
        None => {
            let (
                parent_nested_count,
                parent_exposures,
                parent_analytical_gates,
                sampling_metadata_revision,
                parent_served_version,
            ) = if let Some(saved) = saved {
                (
                    saved.depth,
                    saved.exposures,
                    saved.analytical,
                    saved.sampling_revision,
                    saved.served_version,
                )
            } else if RESUME {
                let caller = path.last_mut().unwrap().caller.as_mut().unwrap();
                (
                    caller.depth,
                    std::mem::take(&mut caller.exposures),
                    caller.analytical,
                    caller.sampling_revision,
                    caller.served_version,
                )
            } else {
                let depth = ctx.nested_count;
                if let Err(error) = ctx.prep_for_nested_evaluation() {
                    ctx.nested_count = depth;
                    return Err(error.into());
                }
                (
                    depth,
                    std::mem::take(&mut ctx.result.secondary_exposures),
                    ctx.result.has_seen_analytical_gates.take(),
                    ctx.sampling_metadata_revision,
                    ctx.result.served_version,
                )
            };
            let recognition = if continuing {
                Evaluator::run::<false>(ctx, gate_name, &SpecType::Gate, &mut [])
            } else {
                Evaluator::run::<RESUME>(ctx, gate_name, &SpecType::Gate, path)
            };
            if is_suspended(ctx) {
                push_frame(
                    ctx,
                    ResumeFrame::Gate(GateCaller {
                        depth: parent_nested_count,
                        exposures: parent_exposures,
                        analytical: parent_analytical_gates,
                        sampling_revision: sampling_metadata_revision,
                        served_version: parent_served_version,
                    }),
                );
                return Ok(());
            }
            if let Err(Stop::FirstMiss(mut frames)) = recognition {
                frames.last_mut().unwrap().caller = Some(GateCaller {
                    exposures: parent_exposures,
                    analytical: parent_analytical_gates,
                    served_version: parent_served_version,
                    sampling_revision: sampling_metadata_revision,
                    depth: parent_nested_count,
                });
                ctx.nested_count = parent_nested_count;
                return Err(Stop::FirstMiss(frames));
            }
            ctx.nested_count = parent_nested_count;
            ctx.result.served_version = parent_served_version;
            let nested_analytical_gates = ctx.result.has_seen_analytical_gates;
            ctx.result.has_seen_analytical_gates =
                merge_analytical_gate_flags(parent_analytical_gates, nested_analytical_gates);

            let recognition = match recognition {
                Ok(recognition) => recognition,
                Err(error) => {
                    ctx.result.secondary_exposures = parent_exposures;
                    return Err(error);
                }
            };

            let mut nested_exposures = std::mem::take(&mut ctx.result.secondary_exposures);

            if recognition == Recognition::Unrecognized {
                ctx.result.bool_value = false;
                ctx.result.rule_id = None;
            }

            if ctx.result.unsupported || ctx.result.pending_lazy_dynamic_config.is_some() {
                ctx.result.secondary_exposures = parent_exposures;
                return Ok(());
            }

            if !gate_name.as_str().is_empty() {
                // Overrides and missing gates may leave the caller's sampling fields
                // untouched. Only replay metadata initialized by this evaluation.
                let sampling_metadata = (ctx.sampling_metadata_revision
                    != sampling_metadata_revision)
                    .then_some(NestedGateSamplingMetadata {
                        sampling_rate: ctx.result.sampling_rate,
                        forward_all_exposures: ctx.result.forward_all_exposures,
                    });
                ctx.nested_gate_memo.insert(
                    gate_name.clone(),
                    NestedGateMemoEntry {
                        bool_value: ctx.result.bool_value,
                        outcome: if ctx.missing_id_list == MissingIdList::Required {
                            NestedGateOutcome::RequiresIdList
                        } else {
                            NestedGateOutcome::Evaluated {
                                rule_id: ctx.result.rule_id.clone(),
                                secondary_exposures: nested_exposures.clone(),
                            }
                        },
                        sampling_metadata,
                        has_seen_analytical_gates: nested_analytical_gates,
                    },
                );
            }

            ctx.result.secondary_exposures = parent_exposures;
            if ctx.missing_id_list != MissingIdList::Required {
                ctx.result.secondary_exposures.append(&mut nested_exposures);
            }
        }
    }

    if ctx.missing_id_list == MissingIdList::Required {
        return Ok(());
    }

    let is_empty_rule_id = match &ctx.result.rule_id {
        Some(id) => id.as_str().is_empty(),
        None => true,
    };

    if !ctx.is_probe && !gate_name.as_str().starts_with("segment:") && !is_empty_rule_id {
        let res = &ctx.result;
        let expo = SecondaryExposure {
            gate: gate_name.clone(),
            gate_value: InternedString::from_bool(res.bool_value),
            rule_id: res.rule_id.clone().unwrap_or_default(),
        };

        if res.sampling_rate.is_none() && res.has_seen_analytical_gates != Some(true) {
            let uses_special_case_sampling_rate =
                matches!(expo.rule_id.as_str(), "default" | "disabled")
                    && ctx
                        .specs_data
                        .feature_gates
                        .get(gate_name)
                        .is_some_and(|spec| {
                            let spec = spec.view();
                            spec.forward_all_exposures() != Some(true)
                                && spec.entity().as_str() == "feature_gate"
                        });
            if !uses_special_case_sampling_rate {
                ctx.result.has_seen_analytical_gates = Some(true);
            }
        }

        ctx.result.secondary_exposures.push(expo);
    }

    if is_fail_gate {
        ctx.result.bool_value = !ctx.result.bool_value;
    }
    Ok(())
}

fn merge_analytical_gate_flags(parent: Option<bool>, nested: Option<bool>) -> Option<bool> {
    match (parent, nested) {
        (Some(true), _) | (_, Some(true)) => Some(true),
        _ => nested.or(parent),
    }
}

fn delegate_is_withheld(ctx: &EvaluatorContext, name: InternedStrRef<'_>) -> bool {
    ctx.unavailable_values
        .is_some_and(|values| name.get_from(values).is_some())
}

fn evaluate_config_delegate<'a>(
    ctx: &mut EvaluatorContext<'a>,
    rule: RuleRef<'a>,
) -> Result<bool, StatsigErr> {
    let delegate = unwrap_or_return!(rule.config_delegate(), Ok(false));
    let Some(delegate_spec) = delegate.get_from(&ctx.specs_data.dynamic_configs.0) else {
        // A withheld, known delegate has no published rule or value to fall through to.
        let pending = delegate_is_withheld(ctx, delegate);
        ctx.result.blob_unavailable = pending;
        return Ok(pending);
    };
    let delegate_owned = delegate.to_interned();

    match take_frame(ctx) {
        Some(ResumeFrame::Delegate) => {}
        Some(_) => unreachable!("delegate continuation frame"),
        None => {
            ctx.result.undelegated_secondary_exposures =
                Some(ctx.result.secondary_exposures.clone());
            ctx.prep_for_nested_evaluation()?;
        }
    }
    let recognition = Evaluator::evaluate_nested(ctx, &delegate_owned, &SpecType::Experiment)?;
    if is_suspended(ctx) {
        push_frame(ctx, ResumeFrame::Delegate);
        return Ok(true);
    }
    if recognition == Recognition::Unrecognized {
        ctx.result.undelegated_secondary_exposures = None;
        return Ok(false);
    }

    ctx.result.explicit_parameters = delegate_spec.view().explicit_parameters();
    ctx.result.config_delegate = Some(delegate_owned);

    Ok(true)
}

fn evaluate_pass_percentage(
    ctx: &mut EvaluatorContext,
    rule: RuleRef<'_>,
    spec_salt: InternedStrRef<'_>,
) -> bool {
    let pass_percentage = rule.pass_percentage();
    if pass_percentage == 100f64 {
        return true;
    }

    if pass_percentage == 0f64 {
        return false;
    }

    let rule_salt = rule.salt().unwrap_or_else(|| rule.id()).as_str();
    let unit_id = get_unit_id(ctx, rule.id_type());
    let input = format!("{}.{rule_salt}.{unit_id}", spec_salt.as_str());
    match ctx.hashing.evaluation_hash(&input) {
        Some(hash) => ((hash % 10000) as f64) < pass_percentage * 100.0,
        None => false,
    }
}

fn get_hash_for_user_bucket(ctx: &mut EvaluatorContext, condition: &Condition) -> DynamicValue {
    let unit_id = get_unit_id(ctx, (&condition.id_type).into());

    let mut salt = InternedString::empty_ref();

    if let Some(add_values) = &condition.additional_values {
        if let Some(v) = add_values.get(&SALT) {
            salt = v;
        }
    }

    let input = format!("{salt}.{unit_id}");
    let hash = ctx.hashing.evaluation_hash(&input).unwrap_or(1);
    dyn_value!(hash % 1000)
}

fn evaluate_param_store_reason(
    ctx: &mut EvaluatorContext,
    spec_name: String,
) -> Result<Recognition, StatsigErr> {
    let spec_name_intern = InternedString::from_str_ref(&spec_name);
    let has_param_store = ctx
        .specs_data
        .param_stores
        .as_ref()
        .and_then(|stores| stores.get(&spec_name_intern))
        .is_some();
    Ok(if has_param_store {
        Recognition::Recognized
    } else {
        Recognition::Unrecognized
    })
}
