use std::collections::HashMap;
use std::sync::Arc;
use std::time::{Duration, Instant};

use crate::StatsigOptions;
use crate::id_lists_adapter::membership_client::{MembershipAnswer, MembershipLookupError};
use crate::observability::observability_client_adapter::{MetricType, ObservabilityEvent};
use crate::observability::ops_stats::OpsStatsForInstance;

pub(super) struct RemoteIdListMetrics {
    observer: Option<Arc<OpsStatsForInstance>>,
}

impl RemoteIdListMetrics {
    pub(super) fn new(options: &StatsigOptions, ops: &Arc<OpsStatsForInstance>) -> Self {
        Self {
            observer: options
                .active_observability_client()
                .map(|_| Arc::clone(ops)),
        }
    }

    pub(super) fn record(&self, list: &str, result: &str) {
        let Some(observer) = &self.observer else {
            return;
        };
        observer.log(ObservabilityEvent::new_event(
            MetricType::Increment,
            "id_list_membership_lookup".into(),
            1.0,
            Some(HashMap::from([
                ("mode".into(), "remote".into()),
                ("result".into(), result.into()),
                ("list".into(), list.into()),
            ])),
        ));
    }

    pub(super) fn rpc_start(&self) -> Option<Instant> {
        self.observer.as_ref().map(|_| Instant::now())
    }

    pub(super) fn record_rpc_latency(&self, list: &str, elapsed: Option<Duration>, outcome: &str) {
        let (Some(observer), Some(elapsed)) = (&self.observer, elapsed) else {
            return;
        };
        observer.log(ObservabilityEvent::new_event(
            MetricType::Dist,
            "id_list_membership_rpc_latency_ms".into(),
            elapsed.as_secs_f64() * 1000.0,
            Some(HashMap::from([
                ("operation".into(), "on_demand".into()),
                ("list".into(), list.into()),
                ("result".into(), outcome.into()),
            ])),
        ));
    }
}

pub(super) fn rpc_result_label(
    result: &Result<Option<MembershipAnswer>, MembershipLookupError>,
) -> &'static str {
    match result {
        Ok(Some(_)) => "answered",
        Ok(None) => "unknown",
        Err(MembershipLookupError::Unavailable) => "unavailable",
        Err(MembershipLookupError::Rejected) => "rejected",
    }
}

#[cfg(test)]
#[path = "__tests__/remote_id_list_metrics_tests.rs"]
mod tests;
