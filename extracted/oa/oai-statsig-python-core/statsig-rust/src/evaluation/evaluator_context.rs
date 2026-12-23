use std::collections::HashMap;
use std::sync::Arc;

use ahash::AHashMap;

use crate::StatsigErr::StackOverflowError;
use crate::evaluation::cmab_hydration::HydrationCmabDraws;
use crate::evaluation::dynamic_value::DynamicValue;
use crate::evaluation::evaluator_result::EvaluatorResult;
use crate::event_logging::id_list_accesses::IdListAccessRecorder;
use crate::hashing::HashUtil;
use crate::id_lists_adapter::IdList;
use crate::interned_string::InternedString;
use crate::spec_store::RetainedConditions;
use crate::specs_response::spec_types::{Rule, Spec, SpecsResponseFull, UnavailableValues};
use crate::statsig::remote_id_lists::RemoteIdListSession;
use crate::user::StatsigUserInternal;
use crate::{OverrideAdapter, SecondaryExposure, StatsigErr};

const MAX_RECURSIVE_DEPTH: u16 = 300;

#[derive(Clone, Copy)]
pub(crate) struct NestedGateSamplingMetadata {
    pub sampling_rate: Option<u64>,
    pub forward_all_exposures: Option<bool>,
}

pub struct NestedGateMemoEntry {
    pub(crate) bool_value: bool,
    pub(crate) outcome: NestedGateOutcome,
    pub(crate) sampling_metadata: Option<NestedGateSamplingMetadata>,
    pub(crate) has_seen_analytical_gates: Option<bool>,
}

pub(crate) enum NestedGateOutcome {
    RequiresIdList,
    Evaluated {
        rule_id: Option<InternedString>,
        secondary_exposures: Vec<SecondaryExposure>,
    },
}

pub(super) type NestedGateMemo = AHashMap<InternedString, NestedGateMemoEntry>;

// Only allocated for user-supplied adapters. Recovery reuses what was observed on
// the real evaluation path instead of calling application code a second time.
type OverrideObservations = AHashMap<
    (super::evaluator::SpecType, InternedString),
    std::collections::VecDeque<Option<Arc<EvaluatorResult>>>,
>;

#[derive(Clone, Default)]
pub(super) struct RecordedInputs<'a> {
    pub overrides: Option<Box<OverrideObservations>>,
    pub cmab_draws: Vec<(std::borrow::Cow<'a, str>, f64)>,
    pub country_lookup_failed: bool,
    pub ua_parser_failed: bool,
}

pub(crate) struct NestedExperimentExposure {
    pub(crate) experiment_name: InternedString,
    pub(crate) recognized: bool,
    pub(crate) result: EvaluatorResult,
}

#[derive(Clone, Copy)]
pub enum IdListResolution<'a> {
    MapLookup(&'a HashMap<String, IdList>),
    Callback(&'a dyn Fn(&str, &str) -> bool),
}

/// Kept outside the per-rule result so a nested gate or config mapping cannot
/// erase the fact that the requested evaluation depended on an unavailable list.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum MissingIdList {
    Legacy,
    /// Run the normal path. Only a missing list warrants a second, silent evaluation.
    Track,
    Observed,
    UseSpecDefault,
    Required,
}

pub struct EvaluatorContext<'a> {
    pub user: &'a StatsigUserInternal<'a, 'a>,
    pub specs_data: &'a SpecsResponseFull,
    pub(crate) compiled: Option<&'a super::compiled::ResolvedSpecCache>,
    pub(crate) unavailable_values: Option<&'a UnavailableValues>,
    pub(crate) retained_conditions: Option<&'a RetainedConditions>,
    pub id_list_resolver: IdListResolution<'a>,
    pub(crate) id_list_access_recorder: &'a dyn IdListAccessRecorder,
    pub hashing: &'a HashUtil,
    pub result: EvaluatorResult,
    pub nested_count: u16,
    pub app_id: Option<&'a DynamicValue>,
    pub override_adapter: Option<&'a Arc<dyn OverrideAdapter>>,
    pub nested_gate_memo: NestedGateMemo,
    pub(crate) sampling_metadata_revision: u64,
    pub(crate) reuse_default_only_layer_values: bool,
    pub(crate) native_layer_values: bool,
    pub(crate) skip_pure_failed_rule_conditions: bool,
    pub(crate) stop_after_rule_failure: bool,
    pub should_user_third_party_parser: bool,
    pub(crate) capture_nested_experiment_exposures: bool,
    pub(crate) manual_layer_exposure_only: bool,
    pub(crate) nested_experiment_exposures: Vec<NestedExperimentExposure>,
    /// Distinguishes a body that failed lazy materialization from an empty list.
    pub(crate) unresolved_missing_id_lists: bool,
    pub(crate) remote_id_lists: Option<RemoteIdListSession<'a>>,
    /// Async config probes retain their selected dependencies across hydration.
    /// None on ordinary evaluations and hypothetical missing-list recovery paths.
    pub(crate) lazy_dynamic_config_targets: Option<Vec<InternedString>>,
    pub(crate) missing_id_list: MissingIdList,
    pub(crate) saw_unlisted_id_list: bool,
    // A mapping or nested experiment can reset its result before recovery runs.
    pub(super) parser_failure: Option<&'static str>,
    pub(super) is_probe: bool,
    pub(super) evaluation_time: Option<i64>,
    pub(super) recorded: RecordedInputs<'a>,
    pub(crate) hydration_cmab_draws: Option<HydrationCmabDraws>,
    pub(crate) lazy_config_continuation:
        Option<super::lazy_config_continuation::LazyConfigContinuation>,
    pub(super) allow_lazy_config_suspension: bool,
    pub gcir_hashes: Vec<u64>,
}

impl<'a> EvaluatorContext<'a> {
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        user: &'a StatsigUserInternal,
        specs_data: &'a SpecsResponseFull,
        id_list_resolver: IdListResolution<'a>,
        hashing: &'a HashUtil,
        app_id: Option<&'a DynamicValue>,
        override_adapter: Option<&'a Arc<dyn OverrideAdapter>>,
        should_user_third_party_parser: bool,
        capture_nested_experiment_exposures: bool,
    ) -> Self {
        let result = EvaluatorResult::default();

        Self {
            user,
            specs_data,
            compiled: None,
            unavailable_values: None,
            retained_conditions: None,
            id_list_resolver,
            // The ordinary SDK installs its recorder when it creates this context.
            id_list_access_recorder: &(),
            hashing,
            app_id,
            result,
            override_adapter,
            nested_count: 0,
            nested_gate_memo: AHashMap::new(),
            sampling_metadata_revision: 0,
            reuse_default_only_layer_values: false,
            native_layer_values: false,
            skip_pure_failed_rule_conditions: false,
            stop_after_rule_failure: false,
            should_user_third_party_parser,
            capture_nested_experiment_exposures,
            manual_layer_exposure_only: false,
            nested_experiment_exposures: Vec::new(),
            unresolved_missing_id_lists: false,
            remote_id_lists: None,
            lazy_dynamic_config_targets: None,
            missing_id_list: MissingIdList::Legacy,
            saw_unlisted_id_list: false,
            parser_failure: None,
            is_probe: false,
            evaluation_time: None,
            recorded: RecordedInputs::default(),
            hydration_cmab_draws: None,
            lazy_config_continuation: None,
            allow_lazy_config_suspension: false,
            gcir_hashes: Vec::new(),
        }
    }

    /// Shares the pinned inputs but discards exposures, list accesses, and memo writes.
    pub(super) fn for_probe(&self, recorded: RecordedInputs<'a>) -> Self {
        Self {
            nested_count: self.nested_count,
            compiled: self.compiled,
            unavailable_values: self.unavailable_values,
            retained_conditions: self.retained_conditions,
            unresolved_missing_id_lists: self.unresolved_missing_id_lists,
            reuse_default_only_layer_values: self.reuse_default_only_layer_values,
            skip_pure_failed_rule_conditions: self.skip_pure_failed_rule_conditions,
            stop_after_rule_failure: self.stop_after_rule_failure,
            manual_layer_exposure_only: self.manual_layer_exposure_only,
            missing_id_list: MissingIdList::UseSpecDefault,
            is_probe: true,
            evaluation_time: self.evaluation_time,
            recorded,
            ..Self::new(
                self.user,
                self.specs_data,
                self.id_list_resolver,
                self.hashing,
                self.app_id,
                self.override_adapter,
                self.should_user_third_party_parser,
                false,
            )
        }
    }

    /// Recovery may reach another Remote list. Reuse this evaluation's answers and deadline.
    pub(super) fn run_probe<T>(&mut self, probe: &mut Self, run: impl FnOnce(&mut Self) -> T) -> T {
        probe.remote_id_lists = self.remote_id_lists.take();
        let result = run(probe);
        self.remote_id_lists = probe.remote_id_lists.take();
        result
    }

    pub(super) fn time_millis(&mut self) -> i64 {
        if self.missing_id_list == MissingIdList::Legacy {
            return chrono::Utc::now().timestamp_millis();
        }
        *self
            .evaluation_time
            .get_or_insert_with(|| chrono::Utc::now().timestamp_millis())
    }

    pub fn reset_result(&mut self) {
        self.reset_result_at_depth(0);
    }

    pub(super) fn reset_result_at_depth(&mut self, depth: u16) {
        self.nested_count = depth;
        self.result.clear_for_reuse();
        self.sampling_metadata_revision = self.sampling_metadata_revision.wrapping_add(1);
    }

    pub fn finalize_evaluation(&mut self, spec: &Spec, rule: Option<&Rule>) {
        self.finalize_evaluation_values(
            rule.and_then(|rule| rule.sampling_rate),
            spec.forward_all_exposures,
        );
    }

    pub(crate) fn finalize_evaluation_values(
        &mut self,
        sampling_rate: Option<u64>,
        forward_all_exposures: Option<bool>,
    ) {
        self.set_sampling_metadata(sampling_rate, forward_all_exposures);

        if self.nested_count > 0 {
            self.nested_count -= 1;
            return;
        }

        if self.result.secondary_exposures.is_empty() {
            return;
        }

        if self.result.undelegated_secondary_exposures.is_some() {
            return;
        }

        self.result.undelegated_secondary_exposures = Some(self.result.secondary_exposures.clone());
    }

    pub(crate) fn set_sampling_metadata(
        &mut self,
        sampling_rate: Option<u64>,
        forward_all_exposures: Option<bool>,
    ) {
        self.result.sampling_rate = sampling_rate;
        self.result.forward_all_exposures = forward_all_exposures;
        self.sampling_metadata_revision = self.sampling_metadata_revision.wrapping_add(1);
    }

    pub fn prep_for_nested_evaluation(&mut self) -> Result<(), StatsigErr> {
        self.nested_count += 1;

        self.result.bool_value = false;
        self.result.json_value = None;

        if self.nested_count > MAX_RECURSIVE_DEPTH {
            return Err(StackOverflowError);
        }

        Ok(())
    }
}
