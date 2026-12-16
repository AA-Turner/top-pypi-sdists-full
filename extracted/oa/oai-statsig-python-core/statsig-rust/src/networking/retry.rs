use rand::RngExt;
use std::future::Future;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::time::Duration;

use tokio::sync::Notify;
use tokio::time::Instant;

tokio::task_local! {
    pub(crate) static INITIALIZATION_DEADLINE: Instant;
}

#[derive(Clone, Copy)]
pub(crate) struct RetryPolicy {
    pub attempts: u32,
    pub jitter: bool,
}

impl RetryPolicy {
    pub fn state_read_override(attempts: Option<i64>) -> Option<Self> {
        attempts
            .and_then(|value| u32::try_from(value).ok())
            .filter(|value| *value > 0)
            .map(|attempts| Self {
                attempts,
                jitter: true,
            })
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum PrimaryOutcome {
    Success,
    Exhausted,
    Terminal,
}

#[derive(Default)]
pub(crate) struct RefreshFailureTracker(AtomicU32);

impl RefreshFailureTracker {
    // Store the cadence modulo five, so this remains bounded across long outages.
    pub fn record(&self, outcome: PrimaryOutcome, background: bool) -> bool {
        if !background {
            return outcome == PrimaryOutcome::Exhausted;
        }
        match outcome {
            PrimaryOutcome::Exhausted => {
                self.0
                    .fetch_update(Ordering::SeqCst, Ordering::SeqCst, |n| Some((n + 1) % 5))
                    .unwrap_or(0)
                    == 4
            }
            _ => {
                self.0.store(0, Ordering::SeqCst);
                false
            }
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) enum RetryDecision {
    Stop,
    /// Use ordinary backoff, with a ceiling on total primary attempts.
    RetryUpTo(u32),
    /// The next primary send waits for the cooldown. Exhaustion is terminal.
    RetryAfterCooldown,
}

impl RetryDecision {
    pub fn allows_fallback(&self) -> bool {
        matches!(self, Self::RetryUpTo(_))
    }
}

pub(super) fn retry_delay(attempt: u32, minimum: Duration, jitter: bool) -> Duration {
    let backoff = 200_u64.saturating_mul(1_u64.checked_shl(attempt).unwrap_or(u64::MAX));
    minimum
        .max(Duration::from_millis(backoff))
        .saturating_add(Duration::from_millis(if jitter { jitter_ms() } else { 0 }))
}

fn jitter_ms() -> u64 {
    let sample = |rng: &mut dyn rand::Rng| rng.random_range(0..=100);
    #[cfg(test)]
    if let Ok(jitter) = tests::SEEDED_JITTER.try_with(|rng| sample(&mut *rng.borrow_mut())) {
        return jitter;
    }
    sample(&mut crate::utils::random::rng())
}

pub(crate) struct RetryExecutor<'a> {
    pub policy: RetryPolicy,
    pub deadline: Option<Instant>,
    pub shutdown: &'a AtomicBool,
    pub shutdown_notify: &'a Notify,
}

impl RetryExecutor<'_> {
    pub async fn run<T, E, F, Fut>(
        &self,
        mut attempt: F,
        decide: impl Fn(&E) -> RetryDecision,
        mut fallback: impl FnMut(PrimaryOutcome) -> bool,
        interrupted: impl Fn() -> E,
    ) -> Result<T, E>
    where
        F: FnMut(bool, u32) -> Fut,
        Fut: Future<Output = Result<T, E>>,
    {
        let run = async {
            let mut limit = self.policy.attempts.max(1);
            for index in 0..self.policy.attempts.max(1) {
                if self.shutdown.load(Ordering::SeqCst)
                    || self
                        .deadline
                        .is_some_and(|deadline| Instant::now() >= deadline)
                {
                    fallback(PrimaryOutcome::Terminal);
                    return Err(interrupted());
                }
                match attempt(false, index).await {
                    Ok(value) => {
                        fallback(PrimaryOutcome::Success);
                        return Ok(value);
                    }
                    Err(error) => {
                        match decide(&error) {
                            RetryDecision::RetryAfterCooldown if index + 1 < limit => continue,
                            RetryDecision::RetryUpTo(ceiling) => limit = limit.min(ceiling.max(1)),
                            RetryDecision::Stop | RetryDecision::RetryAfterCooldown => {
                                fallback(PrimaryOutcome::Terminal);
                                return Err(error);
                            }
                        }
                        if index + 1 >= limit {
                            if !fallback(PrimaryOutcome::Exhausted) {
                                return Err(error);
                            }
                            if self.shutdown.load(Ordering::SeqCst)
                                || self
                                    .deadline
                                    .is_some_and(|deadline| Instant::now() >= deadline)
                            {
                                fallback(PrimaryOutcome::Terminal);
                                return Err(interrupted());
                            }
                            return attempt(true, index + 1).await;
                        }
                        tokio::time::sleep(retry_delay(index, Duration::ZERO, self.policy.jitter))
                            .await;
                    }
                }
            }
            unreachable!("at least one attempt")
        };
        let deadline = async {
            match self.deadline {
                Some(deadline) => tokio::time::sleep_until(deadline).await,
                None => std::future::pending().await,
            }
        };
        let result = tokio::select! {
            biased;
            _ = self.shutdown_notify.notified() => None,
            _ = deadline => None,
            result = run => Some(result),
        };
        match result {
            Some(result) => result,
            None => {
                fallback(PrimaryOutcome::Terminal);
                Err(interrupted())
            }
        }
    }
}

#[cfg(test)]
#[path = "__tests__/retry_tests.rs"]
mod tests;

#[cfg(test)]
#[path = "__tests__/remote_config_retry_jitter_tests.rs"]
mod remote_config_retry_jitter_tests;
