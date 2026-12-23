//! Owned checkpoints for the cold lazy-config path. Frames record where each
//! caller resumes; entering those callers again never repeats their prefix.

use super::{
    evaluator::{Frame, GateCaller, Recognition, SpecType},
    evaluator_context::{
        EvaluatorContext, MissingIdList, NestedExperimentExposure, NestedGateMemo, RecordedInputs,
    },
    evaluator_result::EvaluatorResult,
    segment_recovery::PossibleSegmentMatches,
};
use crate::interned_string::InternedString;

pub(crate) struct LazyConfigContinuation {
    pub(super) root: (InternedString, SpecType),
    pub(super) state: Option<Box<ContextState>>,
    pub(super) frames: Vec<ResumeFrame>,
    pub(super) resuming: bool,
}

pub(super) enum ResumeFrame {
    Root(RootResume),
    Spec(SpecResume),
    Rule(RuleResume),
    Gate(GateCaller),
    Experiment {
        parent: Box<EvaluatorResult>,
        depth: u16,
    },
    Delegate,
    Mapping(MappingResume),
    CmabTargeting,
}

pub(super) enum RootResume {
    Ordinary {
        recovery: bool,
    },
    Reporting {
        path: Vec<Frame>,
        probe: Box<ContextState>,
    },
    Probe {
        path: Option<Vec<Frame>>,
        reporting: Box<ContextState>,
    },
    Default {
        recognized: Recognition,
    },
}

pub(super) enum SpecResume {
    Body,
    Mapping,
    Cmab,
    Rule {
        index: usize,
        possible: PossibleSegmentMatches<'static>,
        nested: bool,
    },
    Delegate {
        index: usize,
        possible: PossibleSegmentMatches<'static>,
        nested: bool,
    },
}

pub(super) struct RuleResume {
    pub index: usize,
    pub prefix: bool,
    pub missing: bool,
    pub list_mode: MissingIdList,
    pub unknowns: Vec<usize>,
}

pub(super) struct MappingResume {
    pub mapping: usize,
    pub phase: usize,
    pub at_target: bool,
    pub needs_id_list: bool,
    pub depth: u16,
    pub enclosing_version: Option<u32>,
}

// Borrowed user/snapshot/adapters and the outer getter's CMAB tape and Remote
// membership session are deliberately supplied by the driver after the await.
pub(super) struct ContextState {
    result: EvaluatorResult,
    depth: u16,
    memo: NestedGateMemo,
    sampling_revision: u64,
    exposures: Vec<NestedExperimentExposure>,
    missing: MissingIdList,
    saw_unlisted: bool,
    parser_failure: Option<&'static str>,
    evaluation_time: Option<i64>,
    recorded: RecordedInputs<'static>,
    is_probe: bool,
    capture_nested_experiment_exposures: bool,
    allow_suspension: bool,
    gcir_hashes: Vec<u64>,
}

impl ContextState {
    pub(super) fn take(ctx: &mut EvaluatorContext<'_>) -> Self {
        let recorded = std::mem::take(&mut ctx.recorded);
        Self {
            result: std::mem::take(&mut ctx.result),
            depth: ctx.nested_count,
            memo: std::mem::take(&mut ctx.nested_gate_memo),
            sampling_revision: ctx.sampling_metadata_revision,
            exposures: std::mem::take(&mut ctx.nested_experiment_exposures),
            missing: ctx.missing_id_list,
            saw_unlisted: ctx.saw_unlisted_id_list,
            parser_failure: ctx.parser_failure,
            evaluation_time: ctx.evaluation_time,
            recorded: RecordedInputs {
                overrides: recorded.overrides,
                cmab_draws: recorded
                    .cmab_draws
                    .into_iter()
                    .map(|(name, draw)| (std::borrow::Cow::Owned(name.into_owned()), draw))
                    .collect(),
                country_lookup_failed: recorded.country_lookup_failed,
                ua_parser_failed: recorded.ua_parser_failed,
            },
            is_probe: ctx.is_probe,
            capture_nested_experiment_exposures: ctx.capture_nested_experiment_exposures,
            allow_suspension: ctx.allow_lazy_config_suspension,
            gcir_hashes: std::mem::take(&mut ctx.gcir_hashes),
        }
    }

    pub(super) fn restore(self, ctx: &mut EvaluatorContext<'_>) {
        ctx.result = self.result;
        ctx.nested_count = self.depth;
        ctx.nested_gate_memo = self.memo;
        ctx.sampling_metadata_revision = self.sampling_revision;
        ctx.nested_experiment_exposures = self.exposures;
        ctx.missing_id_list = self.missing;
        ctx.saw_unlisted_id_list = self.saw_unlisted;
        ctx.parser_failure = self.parser_failure;
        ctx.evaluation_time = self.evaluation_time;
        ctx.recorded = self.recorded;
        ctx.is_probe = self.is_probe;
        ctx.capture_nested_experiment_exposures = self.capture_nested_experiment_exposures;
        ctx.allow_lazy_config_suspension = self.allow_suspension;
        ctx.gcir_hashes = self.gcir_hashes;
    }
}

pub(super) fn is_suspended(ctx: &EvaluatorContext<'_>) -> bool {
    ctx.lazy_config_continuation
        .as_ref()
        .is_some_and(|resume| !resume.resuming)
}

pub(super) fn suspend(ctx: &mut EvaluatorContext<'_>, frame: ResumeFrame) {
    if !ctx.allow_lazy_config_suspension {
        return;
    }
    let continuation = ctx
        .lazy_config_continuation
        .get_or_insert_with(|| LazyConfigContinuation {
            root: (InternedString::default(), SpecType::DynamicConfig),
            state: None,
            frames: Vec::new(),
            resuming: false,
        });
    continuation.resuming = false;
    continuation.frames.push(frame);
}

pub(super) fn push_frame(ctx: &mut EvaluatorContext<'_>, frame: ResumeFrame) {
    debug_assert!(is_suspended(ctx));
    ctx.lazy_config_continuation
        .as_mut()
        .unwrap()
        .frames
        .push(frame);
}

pub(super) fn take_frame(ctx: &mut EvaluatorContext<'_>) -> Option<ResumeFrame> {
    let continuation = ctx.lazy_config_continuation.as_mut()?;
    continuation
        .resuming
        .then(|| continuation.frames.pop())
        .flatten()
}
