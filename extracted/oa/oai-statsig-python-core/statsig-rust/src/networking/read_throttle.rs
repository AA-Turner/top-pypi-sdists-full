//! Server-directed backoff for HTTP state reads.
use super::retry::{INITIALIZATION_DEADLINE, retry_delay};
use super::{NetworkClient, NetworkError, RequestArgs, Response};
use crate::StatsigErr;
use parking_lot::Mutex;
use std::{
    cell::Cell,
    collections::{HashMap, HashSet},
    future::Future,
    sync::OnceLock,
    time::{Duration, SystemTime},
};
use tokio::time::Instant;
use url::{Origin, Url};

#[derive(Clone, Copy, PartialEq, Eq, Hash)]
pub(crate) enum ReadKind {
    Specs,
    SpecsRecovery,
    Value,
    Manifest,
    File,
    Membership,
}

// A scheduled recovery stops on its first 429.
tokio::task_local!(pub(crate) static SINGLE_THROTTLE_ATTEMPT: ());

pub(crate) fn is_deferred(error: &StatsigErr) -> bool {
    matches!(
        error,
        StatsigErr::NetworkError(
            NetworkError::RequestFailed(_, Some(429), _)
                | NetworkError::RetriesExhausted(_, Some(429), _, _)
        )
    )
}

/// After a read exhausts its attempts, defer the remaining jobs for its origin.
#[derive(Default)]
pub(crate) struct ReadBatch(OnceLock<Mutex<HashSet<Origin>>>);

impl ReadBatch {
    pub(crate) async fn run<T>(
        &self,
        url: &str,
        read: impl Future<Output = Result<T, StatsigErr>>,
    ) -> Result<T, StatsigErr> {
        if let Some(paused) = self.0.get() {
            if origin(url).is_some_and(|key| paused.lock().contains(&key)) {
                return Err(StatsigErr::NetworkError(deferred(url, 0)));
            }
        }
        let result = read.await;
        if result.as_ref().is_err_and(is_deferred) {
            if let Some(origin) = origin(url) {
                self.0.get_or_init(Mutex::default).lock().insert(origin);
            }
        }
        result
    }
}

// Bound retained state even if successive manifests introduce new hosts.
const MAX_COOLDOWNS: usize = 64;
type Key = (ReadKind, Origin);

#[derive(Default)]
pub(super) struct ReadCooldowns(Mutex<HashMap<Key, Instant>>);

fn origin(url: &str) -> Option<Origin> {
    let url = Url::parse(url).ok()?;
    matches!(url.scheme(), "http" | "https").then(|| url.origin())
}

fn deferred(url: &str, attempt: u32) -> NetworkError {
    NetworkError::RetriesExhausted(
        url.to_owned(),
        Some(429),
        attempt,
        "Read deferred after HTTP 429".into(),
    )
}

impl ReadCooldowns {
    fn until(&self, key: &Key) -> Option<Instant> {
        self.0.lock().get(key).copied()
    }

    async fn wait(&self, key: &Key, deadline: Instant) -> bool {
        while let Some(until) = self.until(key).filter(|until| *until > Instant::now()) {
            if until >= deadline {
                return false;
            }
            tokio::time::sleep_until(until).await;
        }
        true
    }

    fn record(&self, key: Key, attempt: u32, hint: Duration) -> bool {
        let now = Instant::now();
        let until = now
            .checked_add(retry_delay(attempt, hint, true))
            .unwrap_or_else(|| now + Duration::from_secs(100 * 365 * 24 * 60 * 60));
        let mut cooldowns = self.0.lock();
        if let Some(current) = cooldowns.get_mut(&key) {
            *current = (*current).max(until);
            return true;
        }
        cooldowns.retain(|_, at| *at > now);
        if cooldowns.len() >= MAX_COOLDOWNS {
            return false;
        }
        cooldowns.insert(key, until);
        true
    }
}

fn decimal_header(header: &str) -> Option<u64> {
    let value = header.trim();
    if value.starts_with('+') {
        return None;
    }
    value.parse().ok()
}

fn retry_after_delay(
    standard: Option<&str>,
    milliseconds: Option<&str>,
    now: SystemTime,
) -> Option<Duration> {
    let precise = milliseconds.and_then(decimal_header);
    let seconds = standard.and_then(decimal_header);
    if let (Some(ms), Some(s)) = (precise, seconds) {
        // Prefer the precise hint when the standard header rounds it up.
        if ms.div_ceil(1000) == s {
            return Some(Duration::from_millis(ms));
        }
    }
    let standard = seconds.map(Duration::from_secs).or_else(|| {
        httpdate::parse_http_date(standard?.trim())
            .ok()
            .map(|date| date.duration_since(now).unwrap_or_default())
    });
    standard.max(precise.map(Duration::from_millis))
}

fn read_delay<'a>(header: impl Fn(&str) -> Option<&'a str>) -> Duration {
    retry_after_delay(
        header("retry-after"),
        header("retry-after-ms"),
        SystemTime::now(),
    )
    .unwrap_or_default()
}

// Carry a verified hint across the public NetworkProvider interface for this send only.
// Some(ZERO) means a verified 429 with no usable delay, which uses ordinary backoff.
tokio::task_local! {
    static RETRY_HINT: Cell<Option<Duration>>;
}

impl NetworkClient {
    pub(crate) fn next_retry(&self, kinds: &[ReadKind], since: Instant) -> Option<Instant> {
        let cooldowns = self.read_cooldowns.as_ref()?.0.lock();
        let now = Instant::now();
        // Prefer the first outstanding delay. If it elapsed during startup, retry now.
        cooldowns
            .iter()
            .filter(|((kind, _), at)| kinds.contains(kind) && **at >= since)
            .map(|(_, at)| *at)
            .min_by_key(|at| (*at <= now, *at))
    }

    pub(super) async fn send_read(
        &self,
        kind: ReadKind,
        args: &RequestArgs,
        attempt: u32,
        send: impl Future<Output = Result<Response, NetworkError>>,
    ) -> Result<Response, NetworkError> {
        let Some(cooldowns) = &self.read_cooldowns else {
            return send.await;
        };
        let Some(origin) = origin(&args.url) else {
            return send.await;
        };
        // Both DCS endpoints share the same per-origin cooldown.
        let key = match kind {
            ReadKind::SpecsRecovery => (ReadKind::Specs, origin),
            _ => (kind, origin),
        };
        let deadline = if matches!(kind, ReadKind::Membership) {
            Instant::now() // A single latency-sensitive lookup can defer to the next caller.
        } else {
            INITIALIZATION_DEADLINE
                .try_with(|d| *d)
                .unwrap_or_else(|_| Instant::now() + args.timeout())
        };
        if !cooldowns.wait(&key, deadline).await {
            return Err(deferred(&args.url, attempt));
        }
        RETRY_HINT
            .scope(Cell::new(None), async {
                let result = send.await;
                if RETRY_HINT
                    .with(Cell::get)
                    .is_some_and(|delay| !cooldowns.record(key, attempt, delay))
                {
                    return Err(deferred(&args.url, attempt.saturating_add(1)));
                }
                result
            })
            .await
    }
}

#[cfg(not(feature = "custom_network_provider"))]
pub(super) fn observe_headers(args: &RequestArgs, response: &reqwest::Response) -> bool {
    if response.status() != reqwest::StatusCode::TOO_MANY_REQUESTS {
        return false;
    }
    RETRY_HINT
        .try_with(|hint| {
            if origin(&args.url) != Some(response.url().origin()) {
                return false;
            }
            let header = |name: &str| response.headers().get(name).and_then(|h| h.to_str().ok());
            hint.set(Some(read_delay(header)));
            true
        })
        .unwrap_or(false)
}

// Custom providers can vouch for the destination by enforcing redirect-free reads.
pub(super) fn verified_throttle(
    response: &Response,
    redirects_disabled: impl FnOnce() -> bool,
) -> bool {
    if response.status_code != Some(429) {
        return false;
    }
    RETRY_HINT
        .try_with(|hint| {
            if hint.get().is_none() && redirects_disabled() {
                let header = |name: &str| {
                    response
                        .data
                        .as_ref()?
                        .get_header_ignore_ascii_case(name)
                        .map(String::as_str)
                };
                hint.set(Some(read_delay(header)));
            }
            hint.get().is_some()
        })
        .unwrap_or(false)
}

#[cfg(test)]
#[path = "__tests__/read_throttle_tests.rs"]
mod tests;
