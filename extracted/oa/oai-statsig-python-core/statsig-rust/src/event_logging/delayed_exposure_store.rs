use super::{
    event_logger::{EventLogger, ExposureTrigger, PreparedDelayedExposure},
    event_queue::queued_expo::BorrowedLayerParamExposureOp,
};
use crate::{
    interned_string::InternedString,
    log_d, log_e,
    observability::{
        observability_client_adapter::{MetricType, ObservabilityEvent},
        ops_stats::OpsStatsForInstance,
    },
    statsig_types_raw::PartialLayerRaw,
};
use ahash::AHashMap;
use parking_lot::{Mutex, MutexGuard};
use std::{
    collections::{HashSet, VecDeque},
    sync::Arc,
    time::{Duration, Instant},
};
use uuid::Uuid;

const TAG: &str = stringify!(DelayedExposureStore);
const DEFAULT_MAX_TOKENS: usize = 10_000;
const METRICS_EMIT_INTERVAL: Duration = Duration::from_secs(10);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct DelayedExposureStoreStats {
    active_tokens: usize,
    insertion_order_tokens: usize,
    stale_insertion_order_tokens: usize,
}

pub struct DelayedExposureStore {
    inner: Mutex<DelayedExposureStoreInner>,
    max_tokens: usize,
    ops_stats: Arc<OpsStatsForInstance>,
}

struct DelayedExposureStoreInner {
    entries: AHashMap<[u8; 36], DelayedExposureEntry>,
    insertion_order: VecDeque<[u8; 36]>,
    consumed: u64,
    released: u64,
    missing: u64,
    evicted: u64,
    last_metrics_emitted_at: Option<Instant>,
}

enum DelayedExposureEntry {
    Prepared(PreparedDelayedExposure),
    Layer(Box<DelayedLayerExposure>),
}

struct DelayedLayerExposure {
    partial_raw: Arc<PartialLayerRaw>,
    logged_params: LoggedParams,
}

// Keep the common single-parameter token allocation-free apart from
// the name itself. Promote only when a second distinct name arrives.
enum LoggedParams {
    Single(Option<String>),
    Multiple(HashSet<String>),
}

impl LoggedParams {
    fn insert(&mut self, name: &str) -> bool {
        match self {
            Self::Single(first @ None) => *first = Some(name.to_owned()),
            Self::Single(Some(first)) => {
                if first == name {
                    return false;
                }
                *self = Self::Multiple(HashSet::from([std::mem::take(first), name.to_owned()]));
            }
            Self::Multiple(names) => {
                if names.contains(name) {
                    return false;
                }
                names.insert(name.to_owned());
            }
        }
        true
    }
}

impl DelayedExposureStore {
    pub fn new(ops_stats: Arc<OpsStatsForInstance>) -> Self {
        Self {
            inner: Mutex::new(DelayedExposureStoreInner {
                entries: AHashMap::new(),
                insertion_order: VecDeque::new(),
                consumed: 0,
                released: 0,
                missing: 0,
                evicted: 0,
                last_metrics_emitted_at: None,
            }),
            max_tokens: DEFAULT_MAX_TOKENS,
            ops_stats,
        }
    }

    pub fn insert_prepared(&self, prepared: PreparedDelayedExposure) -> String {
        self.insert(DelayedExposureEntry::Prepared(prepared))
    }

    pub fn insert_layer(&self, partial_raw: PartialLayerRaw) -> String {
        self.insert(DelayedExposureEntry::Layer(Box::new(
            DelayedLayerExposure {
                partial_raw: Arc::new(partial_raw),
                logged_params: LoggedParams::Single(None),
            },
        )))
    }

    pub fn log_delayed_exposure(&self, token: &str, event_logger: &Arc<EventLogger>) -> bool {
        let entry = {
            let Some(mut inner) = self.try_lock_inner("log_delayed_exposure") else {
                return false;
            };

            match inner.entries.remove(token.as_bytes()) {
                Some(entry) => {
                    inner.consumed += 1;
                    log_d!(
                        TAG,
                        "consumed delayed exposure token; outstanding={}",
                        inner.entries.len()
                    );
                    entry
                }
                None => {
                    inner.missing += 1;
                    return false;
                }
            }
        };

        match entry {
            DelayedExposureEntry::Prepared(prepared) => {
                event_logger.enqueue_prepared(prepared);
                true
            }
            DelayedExposureEntry::Layer(_) => false,
        }
    }

    pub fn log_delayed_layer_parameter_exposure(
        &self,
        token: &str,
        parameter_name: &str,
        event_logger: &Arc<EventLogger>,
    ) -> bool {
        let partial_raw = {
            let Some(mut inner) = self.try_lock_inner("log_delayed_layer_parameter_exposure")
            else {
                return false;
            };

            let Some(DelayedExposureEntry::Layer(layer)) = inner.entries.get_mut(token.as_bytes())
            else {
                inner.missing += 1;
                return false;
            };

            if !layer.logged_params.insert(parameter_name) {
                return true;
            }

            Arc::clone(&layer.partial_raw)
        };

        let operation = BorrowedLayerParamExposureOp::new(
            InternedString::from_str_ref(parameter_name),
            ExposureTrigger::Auto,
            &partial_raw,
            None,
        );
        let prepared = event_logger.prepare_event(operation);
        let shared_control_prepared = partial_raw
            .shared_control_exposures
            .as_ref()
            .filter(|exposures| !exposures.is_empty())
            .map(|exposures| {
                exposures
                    .iter()
                    .filter(|exposure| exposure.explicit_parameters.contains(parameter_name))
                    .filter_map(|exposure| {
                        let operation = BorrowedLayerParamExposureOp::shared_control(
                            InternedString::from_str_ref(parameter_name),
                            ExposureTrigger::Auto,
                            &partial_raw,
                            exposure,
                            None,
                        );
                        event_logger.prepare_event(operation)
                    })
                    .collect::<Vec<_>>()
            });

        if let Some(prepared) = prepared {
            event_logger.enqueue_prepared(prepared);
        }
        if let Some(shared_control_prepared) = shared_control_prepared {
            for prepared in shared_control_prepared {
                event_logger.enqueue_prepared(prepared);
            }
        }

        true
    }

    pub fn release(&self, token: &str) -> bool {
        let Some(mut inner) = self.try_lock_inner("release") else {
            return false;
        };

        match inner.entries.remove(token.as_bytes()) {
            Some(_) => {
                inner.released += 1;
                log_d!(
                    TAG,
                    "released delayed exposure token; outstanding={}",
                    inner.entries.len()
                );
                true
            }
            None => {
                inner.missing += 1;
                false
            }
        }
    }

    pub fn release_many(&self, tokens: &[String]) -> usize {
        let released = tokens.iter().filter(|token| self.release(token)).count();
        self.emit_metrics();
        released
    }

    pub fn clear(&self) {
        let Some(mut inner) = self.try_lock_inner("clear") else {
            return;
        };

        let count = inner.entries.len();
        inner.entries.clear();
        inner.insertion_order.clear();
        log_d!(TAG, "cleared delayed exposure store; dropped={count}");
    }

    fn insert(&self, entry: DelayedExposureEntry) -> String {
        let token = Uuid::new_v4().to_string();
        let Some(mut inner) = self.try_lock_inner("insert") else {
            return token;
        };

        let key: [u8; 36] = token.as_bytes().try_into().expect("hyphenated UUID");
        inner.entries.insert(key, entry);
        inner.insertion_order.push_back(key);

        while inner.entries.len() > self.max_tokens {
            let Some(oldest) = inner.insertion_order.pop_front() else {
                break;
            };

            if inner.entries.remove(&oldest).is_some() {
                inner.evicted += 1;
            }
        }

        // Consumed and released tokens leave tombstones in the eviction queue.
        // Compact only after enough insertions to amortize the scan, even when
        // active entries never reach the eviction limit. Retain preserves FIFO
        // order for the remaining live tokens without scanning on every release.
        if inner.insertion_order.len() > self.max_tokens.saturating_mul(2) {
            let DelayedExposureStoreInner {
                entries,
                insertion_order,
                ..
            } = &mut *inner;
            insertion_order.retain(|token| entries.contains_key(token));
        }

        log_d!(
            TAG,
            "created delayed exposure token; outstanding={}",
            inner.entries.len()
        );
        token
    }

    fn stats(inner: &DelayedExposureStoreInner) -> DelayedExposureStoreStats {
        DelayedExposureStoreStats {
            active_tokens: inner.entries.len(),
            insertion_order_tokens: inner.insertion_order.len(),
            stale_insertion_order_tokens: inner
                .insertion_order
                .len()
                .saturating_sub(inner.entries.len()),
        }
    }

    fn take_metrics_snapshot_if_due(
        inner: &mut DelayedExposureStoreInner,
        now: Instant,
    ) -> Option<DelayedExposureStoreStats> {
        if let Some(last_emitted_at) = inner.last_metrics_emitted_at {
            if now.saturating_duration_since(last_emitted_at) < METRICS_EMIT_INTERVAL {
                return None;
            }
        }

        inner.last_metrics_emitted_at = Some(now);
        Some(Self::stats(inner))
    }

    fn emit_metrics(&self) {
        let Some(mut inner) = self.try_lock_inner("emit_metrics") else {
            return;
        };
        let Some(stats) = Self::take_metrics_snapshot_if_due(&mut inner, Instant::now()) else {
            return;
        };
        drop(inner);

        for (metric_name, value) in [
            (
                "delayed_exposure_store_active_token_count",
                stats.active_tokens,
            ),
            (
                "delayed_exposure_store_insertion_order_token_count",
                stats.insertion_order_tokens,
            ),
            (
                "delayed_exposure_store_stale_insertion_order_token_count",
                stats.stale_insertion_order_tokens,
            ),
        ] {
            self.ops_stats.log(ObservabilityEvent::new_event(
                MetricType::Gauge,
                metric_name.to_string(),
                value as f64,
                None,
            ));
        }
    }

    fn try_lock_inner(&self, operation: &str) -> Option<MutexGuard<'_, DelayedExposureStoreInner>> {
        match self.inner.try_lock_for(crate::macros::LOCK_TIMEOUT) {
            Some(inner) => Some(inner),
            None => {
                log_e!(
                    TAG,
                    "Failed to lock delayed exposure store for {}",
                    operation
                );
                None
            }
        }
    }
}

impl Default for DelayedExposureStore {
    fn default() -> Self {
        Self::new(Arc::new(OpsStatsForInstance::new()))
    }
}

#[cfg(test)]
#[path = "__tests__/delayed_exposure_store_tests.rs"]
mod tests;
