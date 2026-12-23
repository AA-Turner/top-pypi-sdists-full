//! Timing for the Rust async dynamic-config getter, including its waiters.
//! Emit one distribution sample for calls that need dynamic-config resolution or
//! do not succeed, including cancellation. Completed ready-value successes are skipped.
//! Enabled at SDK construction when a live observability client is configured,
//! or with the exact `enable_lazy_dynamic_config_load_timings` experimental flag.
//! `disable_lazy_dynamic_config_load_timings` and silent output always win.
//! Other flag strings are ignored; changing the control requires a new SDK.
use std::{
    collections::HashMap,
    time::{Duration, Instant},
};

use crate::{
    StatsigOptions, evaluation::evaluation_details::EvaluationDetails, output_policy::OutputPolicy,
};

use super::{
    observability_client_adapter::{MetricType, ObservabilityEvent},
    ops_stats::OpsStatsForInstance,
};

const ENABLE_TIMINGS: &str = "enable_lazy_dynamic_config_load_timings";
const DISABLE_TIMINGS: &str = "disable_lazy_dynamic_config_load_timings";
const GETTER_METRIC: &str = "lazy_dynamic_config_load.get_dynamic_config_async_ms";

/// Immutable per-instance collection control. Enabling metrics does not enable
/// lazy loading; the mode label describes the SDK's local loading option.
#[derive(Clone, Copy)]
pub(crate) struct DynamicConfigGetterTiming {
    mode: Option<&'static str>,
}

impl DynamicConfigGetterTiming {
    pub(crate) fn from_options(options: &StatsigOptions) -> Self {
        let has_flag = |flag| {
            options
                .experimental_flags
                .as_ref()
                .is_some_and(|flags| flags.contains(flag))
        };
        let enabled = !OutputPolicy::from_options(Some(options)).is_silent()
            && !has_flag(DISABLE_TIMINGS)
            && (options.active_observability_client().is_some() || has_flag(ENABLE_TIMINGS));
        Self {
            mode: enabled.then_some(if options.lazy_dynamic_configs_enabled() {
                "lazy"
            } else {
                "eager"
            }),
        }
    }

    /// Disabled calls stop before reading the clock or allocating metric state.
    /// Invoke inside the async body so an unpolled future creates no sample.
    pub(crate) fn start<'a>(
        &self,
        ops: &'a OpsStatsForInstance,
    ) -> Option<AsyncDynamicConfigTimer<'a>> {
        self.mode.map(|mode| AsyncDynamicConfigTimer {
            ops,
            mode,
            started: Instant::now(),
            waited: false,
            outcome: "error",
            completed: None,
        })
    }
}

pub(crate) struct AsyncDynamicConfigTimer<'a> {
    ops: &'a OpsStatsForInstance,
    mode: &'static str,
    started: Instant,
    waited: bool,
    outcome: &'static str,
    completed: Option<Duration>,
}

impl AsyncDynamicConfigTimer<'_> {
    /// An unresolved selected config required resolution, including admission,
    /// joining another caller's job, or observing a completed failure cooldown.
    pub(crate) fn mark_waited(&mut self) {
        self.waited = true;
    }

    /// Classify the core evaluation, independently of whether its value is empty.
    /// Selecting an outcome does not complete the timer: conversion and exposure
    /// finalization still belong to this invocation.
    pub(crate) fn set_evaluation_details(&mut self, details: &EvaluationDetails) {
        self.outcome = evaluation_outcome(details);
    }

    pub(crate) fn complete(&mut self) {
        if self.completed.is_none() {
            // Ready successes need no elapsed time. Distinguish completion from
            // cancellation or a conversion panic after selecting success.
            self.completed = Some(if !self.waited && self.outcome == "success" {
                Duration::ZERO
            } else {
                self.started.elapsed()
            });
        }
    }
}

impl Drop for AsyncDynamicConfigTimer<'_> {
    fn drop(&mut self) {
        if self.completed.is_some() && !self.waited && self.outcome == "success" {
            return;
        }
        let (elapsed, outcome) = match self.completed {
            Some(elapsed) => (elapsed, self.outcome),
            None => (
                self.started.elapsed(),
                if std::thread::panicking() {
                    "error"
                } else {
                    "cancelled"
                },
            ),
        };
        self.ops.log(ObservabilityEvent::new_event(
            MetricType::Dist,
            GETTER_METRIC.to_owned(),
            elapsed.as_secs_f64() * 1000.0,
            Some(HashMap::from([
                ("mode".to_owned(), self.mode.to_owned()),
                (
                    "path".to_owned(),
                    if self.waited { "waited" } else { "ready" }.to_owned(),
                ),
                ("outcome".to_owned(), outcome.to_owned()),
            ])),
        ));
    }
}

fn evaluation_outcome(details: &EvaluationDetails) -> &'static str {
    let reason = details.reason.as_str();
    // Error details can contain arbitrary evaluator text, including strings
    // resembling known suffixes. Only the explicit unavailable error is special.
    if reason == "Error:Unavailable" {
        return "unavailable";
    }
    if reason == "Error" || reason.starts_with("Error:") {
        return "error";
    }
    if reason == "Uninitialized"
        || reason == "NoValues"
        || reason == "Loading"
        || reason.starts_with("Uninitialized:")
        || reason.starts_with("NoValues:")
    {
        return "uninitialized";
    }
    if reason.contains(":PartialEvaluation:")
        || reason.starts_with("CountryLookupNotLoaded:")
        || reason.starts_with("UAParserNotLoaded:")
    {
        return "partial";
    }
    match reason.rsplit_once(':').map(|(_, outcome)| outcome) {
        Some("Recognized") => "success",
        Some("Unavailable") => "unavailable",
        Some("Unrecognized") => "unrecognized",
        Some("Unsupported") => "unsupported",
        _ => "error",
    }
}

#[cfg(test)]
#[path = "dynamic_config_getter_timing_tests.rs"]
mod tests;
