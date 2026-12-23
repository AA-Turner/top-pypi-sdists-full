use super::remote_id_lists::{ObservedList, RemoteIdListResolver};
use super::{Statsig, TAG};
use crate::evaluation::evaluation_details::EvaluationDetails;
use crate::evaluation::evaluator::SpecType;
use crate::id_lists_adapter::id_list_load_timing;
use crate::observability::observability_client_adapter::{MetricType, ObservabilityEvent};
use crate::observability::ops_stats::OpsStatsForInstance;
use crate::observability::sdk_errors_observer::ErrorBoundaryEvent;
use crate::spec_store::{SpecStore, SpecStoreData};
use crate::statsig_err::StatsigErr;
use crate::statsig_runtime::StatsigRuntime;
use crate::{
    IdListsAdapter, StatsigHttpIdListsAdapter, StatsigOptions, log_error_to_statsig_and_console,
};
use std::collections::HashMap;
use std::sync::{Arc, OnceLock, mpsc};
use std::time::{Duration, Instant};
use tokio::task::JoinSet;

/// Selects who loads ID lists for this SDK instance.
pub(super) enum LocalIdLists {
    Disabled,
    /// The caller supplies the adapter.
    Custom(Arc<dyn IdListsAdapter>),
    /// This worker fetches lists over HTTP, eagerly or on demand.
    Worker(Arc<StatsigHttpIdListsAdapter>),
}

impl LocalIdLists {
    pub(super) fn initialize(
        sdk_key: &str,
        options: &StatsigOptions,
        specs: &dyn crate::SpecsAdapter,
        spec_store: &Arc<SpecStore>,
        runtime: &Arc<StatsigRuntime>,
        ops: &Arc<OpsStatsForInstance>,
    ) -> (Self, Option<Arc<RemoteIdListResolver>>) {
        if let Some(adapter) = &options.id_lists_adapter {
            return (Self::Custom(adapter.clone()), None);
        }
        if options.disable_network == Some(true)
            || (options.id_lists_url.is_none() && specs.is_local_only())
        {
            return (Self::Disabled, None);
        }
        let mut worker =
            StatsigHttpIdListsAdapter::new_with_store(sdk_key, options, spec_store.clone());
        let remote_enabled = options
            .experimental_flags
            .as_ref()
            .is_some_and(|flags| flags.contains("remote_id_lists"));
        let resolver = remote_enabled.then(|| {
            Arc::new(RemoteIdListResolver::new(
                sdk_key,
                options,
                ops,
                runtime,
                worker.network(),
            ))
        });
        worker.membership_resolver = resolver.clone();
        (Self::Worker(Arc::new(worker)), resolver)
    }

    pub(super) fn adapter(&self) -> Option<Arc<dyn IdListsAdapter>> {
        match self {
            Self::Disabled => None,
            Self::Custom(adapter) => Some(adapter.clone()),
            Self::Worker(adapter) => Some(adapter.clone()),
        }
    }

    pub(super) fn force_shutdown(&self) {
        if let Self::Worker(adapter) = self {
            adapter.force_shutdown();
        }
    }

    fn start_missing(
        &self,
        missing: Vec<String>,
        runtime: &Arc<StatsigRuntime>,
        ops_stats: &Arc<OpsStatsForInstance>,
        revisions: Option<Arc<OnceLock<LocalListRevisions>>>,
        complete: impl FnOnce(Result<(), StatsigErr>) + Send + 'static,
    ) -> Result<Option<bool>, StatsigErr> {
        let Self::Worker(adapter) = self else {
            return Ok(None);
        };
        let adapter = adapter.clone();
        // Only actual loads enter timing collection; warm evaluations skip it.
        let record_wait = adapter.load_timings_enabled;
        let timing = record_wait.then(|| (Instant::now(), Arc::clone(ops_stats)));
        runtime.spawn(LAZY_ID_LIST_LOAD_TAG, move |_| async move {
            if let Some(revisions) = revisions {
                // Publish the observed versions before any body can be installed.
                // A sync waiter can time out before this worker even starts.
                let _ = revisions.set(adapter.lazy_id_list_revisions(&missing).await);
            }
            // Each adapter coalesces loads for the same list and limits
            // concurrent body downloads.
            let mut loads = JoinSet::new();
            for name in missing {
                let adapter = Arc::clone(&adapter);
                loads.spawn(async move { adapter.process_id_list(&name).await });
            }

            let mut load_result = Ok(());
            while let Some(result) = loads.join_next().await {
                let error = match result {
                    Ok(Ok(())) => continue,
                    Ok(Err(error)) => error,
                    Err(error) => StatsigErr::ThreadFailure(error.to_string()),
                };
                if load_result.is_ok() {
                    load_result = Err(error);
                }
            }
            // The receiver may be gone after a timeout; completed work
            // remains published for a later evaluation.
            let elapsed = timing.as_ref().map(|(started, _)| started.elapsed());
            let succeeded = load_result.is_ok();
            complete(load_result);
            if let Some(((_, ops_stats), elapsed)) = timing.zip(elapsed) {
                id_list_load_timing::record_duration(
                    &ops_stats,
                    "lazy_id_list_load.batch_ms",
                    elapsed,
                    if succeeded { "success" } else { "error" },
                );
            }
        })?;
        Ok(Some(record_wait))
    }

    fn load_missing(
        &self,
        missing: Vec<String>,
        runtime: &Arc<StatsigRuntime>,
        ops_stats: &Arc<OpsStatsForInstance>,
        wait: &mut LocalIdListWait,
        waited: &mut Duration,
    ) -> LazyIdListLoadStatus {
        let (sender, receiver) = mpsc::sync_channel(1);
        let observation = wait
            .retain_observations
            .then(|| (missing.clone(), Arc::new(OnceLock::new())));
        let record_wait = match self.start_missing(
            missing,
            runtime,
            ops_stats,
            observation
                .as_ref()
                .map(|(_, revisions)| Arc::clone(revisions)),
            move |result| {
                let _ = sender.send(result);
            },
        ) {
            Ok(Some(record_wait)) => record_wait,
            Ok(None) => return LazyIdListLoadStatus::Failed,
            Err(error) => {
                log_error_to_statsig_and_console!(ops_stats, TAG, error);
                return LazyIdListLoadStatus::Failed;
            }
        };

        let wait_started = Instant::now();
        let result = receiver.recv_timeout(wait.remaining);
        let elapsed = wait_started.elapsed();
        wait.remaining = wait.remaining.saturating_sub(elapsed);
        if record_wait {
            *waited += elapsed;
        }

        match result {
            Ok(Ok(())) => LazyIdListLoadStatus::Ready,
            Ok(Err(error)) => {
                log_error_to_statsig_and_console!(ops_stats, TAG, error);
                LazyIdListLoadStatus::Failed
            }
            Err(mpsc::RecvTimeoutError::Timeout) => {
                if let Some((names, revisions)) = observation {
                    wait.remember_timeouts(names, revisions.get());
                }
                LazyIdListLoadStatus::Timeout
            }
            Err(mpsc::RecvTimeoutError::Disconnected) => LazyIdListLoadStatus::Failed,
        }
    }

    async fn load_missing_async(
        &self,
        missing: Vec<String>,
        runtime: &Arc<StatsigRuntime>,
        ops_stats: &Arc<OpsStatsForInstance>,
        remaining_wait: &mut Duration,
        waited: &mut Duration,
    ) -> LazyIdListLoadStatus {
        let (sender, receiver) = tokio::sync::oneshot::channel();
        let record_wait =
            match self.start_missing(missing, runtime, ops_stats, None, move |result| {
                let _ = sender.send(result);
            }) {
                Ok(Some(record_wait)) => record_wait,
                Ok(None) => return LazyIdListLoadStatus::Failed,
                Err(error) => {
                    log_error_to_statsig_and_console!(ops_stats, TAG, error);
                    return LazyIdListLoadStatus::Failed;
                }
            };
        let started = Instant::now();
        // Yield the SDK worker so its queued download can run, even with one worker.
        // Timing out or cancelling this waiter leaves the shared download running.
        let result = tokio::time::timeout(*remaining_wait, receiver).await;
        let elapsed = started.elapsed();
        *remaining_wait = remaining_wait.saturating_sub(elapsed);
        if record_wait {
            *waited += elapsed;
        }
        match result {
            Ok(Ok(Ok(()))) => LazyIdListLoadStatus::Ready,
            Ok(Ok(Err(error))) => {
                log_error_to_statsig_and_console!(ops_stats, TAG, error);
                LazyIdListLoadStatus::Failed
            }
            Ok(Err(_)) => LazyIdListLoadStatus::Failed,
            Err(_) => LazyIdListLoadStatus::Timeout,
        }
    }
}

const LAZY_ID_LIST_LOAD_TAG: &str = "LAZY_ID_LIST_LOAD";
const DEFAULT_LAZY_ID_LIST_LOAD_TIMEOUT: Duration = Duration::from_millis(120);
const LAZY_ID_LIST_LOAD_TIMEOUT_ENV: &str = "STATSIG_LAZY_ID_LIST_LOAD_TIMEOUT_MS";

/// Read once at SDK construction, never on the evaluation path. This changes
/// only the local list wait budget; it does not enable lazy loading.
pub(super) fn lazy_id_list_load_timeout(options: &StatsigOptions) -> Duration {
    if options.lazy_load_id_lists != Some(true) {
        return DEFAULT_LAZY_ID_LIST_LOAD_TIMEOUT;
    }
    std::env::var(LAZY_ID_LIST_LOAD_TIMEOUT_ENV)
        .ok()
        .and_then(|value| value.parse::<u32>().ok())
        .filter(|value| *value > 0)
        .map(|value| Duration::from_millis(u64::from(value)))
        .unwrap_or(DEFAULT_LAZY_ID_LIST_LOAD_TIMEOUT)
}

#[derive(Clone, Copy)]
pub(super) enum LazyIdListLoadStatus {
    Ready,
    Timeout,
    Failed,
}

impl LazyIdListLoadStatus {
    pub(super) fn has_unresolved_lists(self) -> bool {
        !matches!(self, Self::Ready)
    }

    fn metric_outcome(self) -> &'static str {
        match self {
            Self::Ready => "success",
            Self::Timeout => "timeout",
            Self::Failed => "failure",
        }
    }

    pub(super) fn partial_evaluation_reason(self) -> Option<&'static str> {
        match self {
            Self::Ready => None,
            Self::Timeout => Some(EvaluationDetails::ID_LIST_LOAD_TIMEOUT),
            Self::Failed => Some(EvaluationDetails::ID_LIST_LOAD_FAILURE),
        }
    }
}

pub(super) struct LazyIdListLoadOutcome {
    pub(super) status: LazyIdListLoadStatus,
    /// The exact store snapshot whose dependencies were checked. Evaluation
    /// must use this snapshot rather than loading the store again.
    pub(super) data: Arc<SpecStoreData>,
}

type LocalListRevisions = HashMap<String, Option<[u8; 32]>>;

enum TimedOutLocalRevision {
    Observed(Option<[u8; 32]>),
    // If no worker observation exists at the deadline, freeze the miss by name.
    // A later worker cannot retroactively identify the revision we timed out on.
    Unknown,
}

/// One getter's local wait budget and missing-list observations survive config hydration.
pub(super) struct LocalIdListWait {
    remaining: Duration,
    retain_observations: bool,
    timed_out: HashMap<String, TimedOutLocalRevision>,
}

impl LocalIdListWait {
    pub(super) fn new(timeout: Duration) -> Self {
        Self {
            remaining: timeout,
            retain_observations: false,
            timed_out: HashMap::new(),
        }
    }

    pub(super) fn for_hydration(timeout: Duration) -> Self {
        Self {
            retain_observations: true,
            ..Self::new(timeout)
        }
    }

    fn remember_timeouts(&mut self, names: Vec<String>, revisions: Option<&LocalListRevisions>) {
        if !self.retain_observations {
            return;
        }
        for name in names {
            let revision = revisions
                .and_then(|rows| rows.get(&name))
                .map_or(TimedOutLocalRevision::Unknown, |revision| {
                    TimedOutLocalRevision::Observed(*revision)
                });
            // Keep the first observation, including an unknown revision. A later
            // attempt must not make a timed-out membership visible to this getter.
            self.timed_out.entry(name).or_insert(revision);
        }
    }

    fn retain_timeouts(&self, data: Arc<SpecStoreData>) -> Arc<SpecStoreData> {
        let mut filtered = None;
        for (name, revision) in &self.timed_out {
            if data.id_lists.get(name).is_some_and(|list| match revision {
                TimedOutLocalRevision::Unknown => true,
                TimedOutLocalRevision::Observed(revision) => {
                    list.metadata.file_version().membership_revision() == *revision
                }
            }) {
                filtered
                    .get_or_insert_with(|| data.id_lists.as_ref().clone())
                    .remove(name);
            }
        }
        if let Some(lists) = filtered {
            // Mask late publications only in this evaluation's snapshot. Shared
            // storage remains warm for the next getter. Known newer revisions
            // stay visible; an unknown revision remains missing for this call.
            let mut snapshot = data.as_ref().clone();
            snapshot.id_lists = Arc::new(lists);
            Arc::new(snapshot)
        } else {
            data
        }
    }
}

fn lazy_id_list_spec_type_name(spec_type: &SpecType) -> &'static str {
    match spec_type {
        SpecType::Gate => "gate",
        SpecType::DynamicConfig => "dynamic_config",
        SpecType::Experiment => "experiment",
        SpecType::Layer => "layer",
        SpecType::ParameterStore => "parameter_store",
    }
}

pub(super) fn mark_partial_id_list_evaluation(
    details: &mut EvaluationDetails,
    status: LazyIdListLoadStatus,
) {
    if let Some(reason) = status
        .partial_evaluation_reason()
        .filter(|_| !details.is_blob_unavailable())
    {
        details.reason = format!("{}:PartialEvaluation:{reason}", details.reason);
    }
}

impl Statsig {
    pub(super) fn needs_id_list_body(&self, data: &SpecStoreData, name: &str) -> bool {
        !data.id_lists.contains_key(name)
            && !self
                .remote_id_list_resolver
                .as_ref()
                .is_some_and(|resolver| {
                    matches!(resolver.revisions.get(name), Some(ObservedList::Remote(_)))
                })
    }

    /// Makes every ID list referenced by an evaluation's current dependency
    /// graph available before synchronous evaluation. The returned snapshot is
    /// the exact one that was validated and must also be used for evaluation.
    pub(super) fn ensure_spec_id_lists(
        &self,
        spec_name: &str,
        spec_type: &SpecType,
    ) -> LazyIdListLoadOutcome {
        self.ensure_spec_id_lists_with_wait(
            spec_name,
            spec_type,
            &mut LocalIdListWait::new(self.lazy_id_list_load_timeout),
        )
    }

    pub(super) fn ensure_spec_id_lists_with_wait(
        &self,
        spec_name: &str,
        spec_type: &SpecType,
        wait: &mut LocalIdListWait,
    ) -> LazyIdListLoadOutcome {
        let mut data = wait.retain_timeouts(self.spec_store.load_data());
        if self.options.lazy_load_id_lists != Some(true) {
            return LazyIdListLoadOutcome {
                status: LazyIdListLoadStatus::Ready,
                data,
            };
        }

        // The configured budget applies only to waiting for asynchronous body loads.
        // Dependency walking and snapshot validation do not consume it.
        let mut waited = Duration::ZERO;
        let status = loop {
            let required = data.id_list_dependencies(spec_name, spec_type);
            let missing = required
                .iter()
                .filter(|name| self.needs_id_list_body(&data, name))
                .cloned()
                .collect::<Vec<_>>();
            if missing.is_empty() {
                break LazyIdListLoadStatus::Ready;
            }

            if wait.remaining.is_zero() {
                wait.remember_timeouts(missing, None);
                break LazyIdListLoadStatus::Timeout;
            }
            let mut status = LazyIdListLoadStatus::Failed;
            let mut missing = Some(missing);
            self.spec_store.with_lazy_dynamic_config_wait(&mut || {
                status = self.id_lists_adapter.load_missing(
                    missing.take().expect("wait callback runs once"),
                    &self.statsig_runtime,
                    &self.ops_stats,
                    wait,
                    &mut waited,
                );
            });
            if status.has_unresolved_lists() {
                break status;
            }
            let current = wait.retain_timeouts(self.spec_store.load_data());
            if !Arc::ptr_eq(&data.snapshot, &current.snapshot) {
                // The spec graph changed while loading. Recompute from
                // the new snapshot and use only the remaining wait budget.
                data = current;
                if wait.remaining.is_zero() {
                    break LazyIdListLoadStatus::Timeout;
                }
                continue;
            }
            data = current;
            break if required
                .iter()
                .all(|name| !self.needs_id_list_body(&data, name))
            {
                LazyIdListLoadStatus::Ready
            } else {
                LazyIdListLoadStatus::Failed
            };
        };
        self.record_id_list_wait(spec_type, status, waited);
        LazyIdListLoadOutcome { status, data }
    }

    /// The async getter uses the same budget and snapshot checks while yielding
    /// its executor during body downloads.
    pub(super) async fn ensure_spec_id_lists_async(
        &self,
        spec_name: &str,
        spec_type: &SpecType,
        wait: &mut LocalIdListWait,
    ) -> LazyIdListLoadOutcome {
        let mut data = wait.retain_timeouts(self.spec_store.load_data());
        if self.options.lazy_load_id_lists != Some(true) {
            return LazyIdListLoadOutcome {
                status: LazyIdListLoadStatus::Ready,
                data,
            };
        }

        // The configured budget applies only to waiting for asynchronous body loads.
        // Dependency walking and snapshot validation do not consume it.
        let mut waited = Duration::ZERO;
        let status = loop {
            let required = data.id_list_dependencies(spec_name, spec_type);
            let missing = required
                .iter()
                .filter(|name| self.needs_id_list_body(&data, name))
                .cloned()
                .collect::<Vec<_>>();
            if missing.is_empty() {
                break LazyIdListLoadStatus::Ready;
            }

            if wait.remaining.is_zero() {
                wait.remember_timeouts(missing, None);
                break LazyIdListLoadStatus::Timeout;
            }
            let names = wait.retain_observations.then(|| missing.clone());
            let revisions = if wait.retain_observations {
                match &self.id_lists_adapter {
                    LocalIdLists::Worker(adapter) => {
                        Some(adapter.lazy_id_list_revisions(&missing).await)
                    }
                    _ => None,
                }
            } else {
                None
            };
            let status = self
                .id_lists_adapter
                .load_missing_async(
                    missing,
                    &self.statsig_runtime,
                    &self.ops_stats,
                    &mut wait.remaining,
                    &mut waited,
                )
                .await;
            if status.has_unresolved_lists() {
                if matches!(status, LazyIdListLoadStatus::Timeout) {
                    if let Some(names) = names {
                        wait.remember_timeouts(names, revisions.as_ref());
                    }
                }
                break status;
            }
            let current = wait.retain_timeouts(self.spec_store.load_data());
            if !Arc::ptr_eq(&data.snapshot, &current.snapshot) {
                // The spec graph changed while loading. Recompute from
                // the new snapshot and use only the remaining wait budget.
                data = current;
                if wait.remaining.is_zero() {
                    break LazyIdListLoadStatus::Timeout;
                }
                continue;
            }
            data = current;
            break if required
                .iter()
                .all(|name| !self.needs_id_list_body(&data, name))
            {
                LazyIdListLoadStatus::Ready
            } else {
                LazyIdListLoadStatus::Failed
            };
        };
        self.record_id_list_wait(spec_type, status, waited);
        LazyIdListLoadOutcome { status, data }
    }

    fn record_id_list_wait(
        &self,
        spec_type: &SpecType,
        status: LazyIdListLoadStatus,
        waited: Duration,
    ) {
        if !matches!(status, LazyIdListLoadStatus::Ready) {
            self.ops_stats.log(ObservabilityEvent::new_event(
                MetricType::Increment,
                "lazy_id_list_load.count".to_string(),
                1.0,
                Some(HashMap::from([
                    ("outcome".to_string(), status.metric_outcome().to_string()),
                    (
                        "spec_type".to_string(),
                        lazy_id_list_spec_type_name(spec_type).to_string(),
                    ),
                ])),
            ));
        }
        if !waited.is_zero() {
            id_list_load_timing::record_duration(
                &self.ops_stats,
                "lazy_id_list_load.wait_ms",
                waited,
                match status {
                    LazyIdListLoadStatus::Ready => "success",
                    LazyIdListLoadStatus::Timeout => "timeout",
                    LazyIdListLoadStatus::Failed => "error",
                },
            );
        }
    }
}

#[cfg(test)]
#[path = "__tests__/local_id_lists_tests.rs"]
mod tests;
