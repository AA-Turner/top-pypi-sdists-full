//! State the core's tasks share: the ready queue, admission slots, rollout
//! contexts, the event queue Python drains, and sampling metrics.

use std::cmp::Ordering;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::io::Write;
use std::os::unix::net::UnixStream;
use std::time::Instant;

use bytes::Bytes;
use parking_lot::Mutex;
use tokio::sync::Notify;

use crate::rollout::transport::Error;

/// A sampling request the engine enqueued: one prompt, one segment.
#[derive(Clone, Debug)]
pub struct Request {
    pub id: u64,
    pub rollout: u64,
    /// The rollout group's priority; lower samples first.
    pub group_priority: i64,
    /// The predicted-length priority; higher samples first.
    pub length_priority: f64,
    /// Enqueue order, which breaks ties.
    pub counter: u64,
    pub cap: i64,
    /// Requests batch together only with an equal cap and compat key: the
    /// policy pin, or the KV anchor and previous policy.
    pub compat: String,
    pub estimated_bytes: u64,
    pub seed: i64,
    pub kv_group: String,
    pub pin: String,
    pub anchor: String,
    pub previous: String,
    /// `InferencePrompt.routing_chunk`: None captures the whole sequence,
    /// `Some(None)` stores the generated tokens' rows, `Some(Some(start))`
    /// the rows from `start` on.
    pub routing_chunk: Option<Option<i64>>,
    pub queued_at: Instant,
}

/// The ready queue's order: `((group priority, -length priority), counter)`.
#[derive(Clone, Copy, Debug)]
pub struct Key {
    group_priority: i64,
    length_priority: f64,
    counter: u64,
}

impl PartialEq for Key {
    fn eq(&self, other: &Self) -> bool {
        self.cmp(other) == Ordering::Equal
    }
}

impl Eq for Key {}

impl PartialOrd for Key {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for Key {
    fn cmp(&self, other: &Self) -> Ordering {
        self.group_priority
            .cmp(&other.group_priority)
            .then_with(|| other.length_priority.total_cmp(&self.length_priority))
            .then_with(|| self.counter.cmp(&other.counter))
    }
}

impl Request {
    pub fn key(&self) -> Key {
        Key {
            group_priority: self.group_priority,
            length_priority: self.length_priority,
            counter: self.counter,
        }
    }
}

#[derive(Default)]
pub struct Queue {
    ready: BTreeMap<Key, Request>,
    keys: HashMap<u64, Key>,
    /// Requests taken into a batch and not yet submitted.
    forming: HashSet<u64>,
    /// Of those, the ones the engine withdrew.
    withdrawn: HashSet<u64>,
}

impl Queue {
    pub fn push(&mut self, request: Request) {
        let key = request.key();
        self.keys.insert(request.id, key);
        self.ready.insert(key, request);
    }

    pub fn pop(&mut self) -> Option<Request> {
        let (_, request) = self.ready.pop_first()?;
        self.keys.remove(&request.id);
        self.forming.insert(request.id);
        Some(request)
    }

    /// Puts a request taken into a batch back, in its place.
    pub fn defer(&mut self, request: Request) {
        self.forming.remove(&request.id);
        if !self.withdrawn.remove(&request.id) {
            self.push(request);
        }
    }

    /// Removes a request not yet submitted; false once it was.
    pub fn withdraw(&mut self, id: u64) -> bool {
        if let Some(key) = self.keys.remove(&id) {
            self.ready.remove(&key);
            return true;
        }
        if self.forming.contains(&id) {
            self.withdrawn.insert(id);
            return true;
        }
        false
    }

    /// Hands a formed batch over for submission, without withdrawn requests.
    pub fn take(&mut self, batch: Vec<Request>) -> Vec<Request> {
        batch
            .into_iter()
            .filter(|request| {
                self.forming.remove(&request.id);
                !self.withdrawn.remove(&request.id)
            })
            .collect()
    }

    pub fn len(&self) -> usize {
        self.ready.len()
    }

    pub fn is_empty(&self) -> bool {
        self.ready.is_empty()
    }
}

/// `max_sample_requests` slots, each held by a request or a batch until
/// Python releases it.
pub struct Slots {
    state: Mutex<SlotState>,
    pub notify: Notify,
}

struct SlotState {
    available: usize,
    holders: HashSet<u64>,
}

impl Slots {
    pub fn new(capacity: usize) -> Self {
        Self {
            state: Mutex::new(SlotState {
                available: capacity,
                holders: HashSet::new(),
            }),
            notify: Notify::new(),
        }
    }

    pub async fn acquire(&self) {
        loop {
            let notified = self.notify.notified();
            if self.try_acquire() {
                return;
            }
            notified.await;
        }
    }

    pub fn try_acquire(&self) -> bool {
        let mut state = self.state.lock();
        if state.available == 0 {
            return false;
        }
        state.available -= 1;
        true
    }

    pub fn available(&self) -> usize {
        self.state.lock().available
    }

    /// Records who holds an acquired slot.
    pub fn hold(&self, holder: u64) {
        self.state.lock().holders.insert(holder);
    }

    /// Releases a holder's slot; repeated or unknown releases do nothing.
    pub fn release(&self, holder: u64) {
        let mut state = self.state.lock();
        if state.holders.remove(&holder) {
            state.available += 1;
            drop(state);
            self.notify.notify_one();
        }
    }
}

/// What Python hears from the core.
#[derive(Debug)]
pub enum Event {
    /// A batch for Python's own sampler (callback mode).
    Batch { batch: u64, requests: Vec<u64> },
    /// A finished sample: the encoded `InferenceResponse`.
    Result {
        request: u64,
        handle: String,
        inference: Bytes,
        /// Pushed bytes held against the credit budget until drained.
        held: u64,
        shard: Option<usize>,
    },
    Failed {
        request: u64,
        handle: Option<String>,
        error: Error,
    },
}

/// Events waiting for Python, and the socket that wakes its event loop.
pub struct Events {
    queue: Mutex<Vec<Event>>,
    writer: UnixStream,
}

impl Events {
    pub fn new(writer: UnixStream) -> Self {
        Self {
            queue: Mutex::new(Vec::new()),
            writer,
        }
    }

    pub fn emit(&self, event: Event) {
        let mut queue = self.queue.lock();
        let wake = queue.is_empty();
        queue.push(event);
        drop(queue);
        if wake {
            // A full socket already holds a wakeup: dropping this one is fine.
            let _ = (&self.writer).write(&[1]);
        }
    }

    pub fn emit_all(&self, events: impl IntoIterator<Item = Event>) {
        let mut queue = self.queue.lock();
        let wake = queue.is_empty();
        queue.extend(events);
        let wake = wake && !queue.is_empty();
        drop(queue);
        if wake {
            let _ = (&self.writer).write(&[1]);
        }
    }

    pub fn take(&self) -> Vec<Event> {
        std::mem::take(&mut *self.queue.lock())
    }
}

/// One rollout's current context as packed varints.
#[derive(Default)]
pub struct Context {
    pub ids: Vec<u8>,
    pub tokens: usize,
}

#[derive(Default)]
pub struct Contexts {
    contexts: Mutex<HashMap<u64, Context>>,
}

impl Contexts {
    pub fn extend(&self, rollout: u64, reset: bool, chunks: &[&[i32]]) {
        let mut contexts = self.contexts.lock();
        let context = contexts.entry(rollout).or_default();
        if reset {
            context.ids.clear();
            context.tokens = 0;
        }
        for chunk in chunks {
            crate::rollout::wire::push_ids(&mut context.ids, chunk);
            context.tokens += chunk.len();
        }
    }

    pub fn forget(&self, rollout: u64) {
        self.contexts.lock().remove(&rollout);
    }

    pub fn with<R>(&self, rollouts: &[u64], f: impl FnOnce(Vec<&[u8]>) -> R) -> Option<R> {
        let contexts = self.contexts.lock();
        let mut slices = Vec::with_capacity(rollouts.len());
        for rollout in rollouts {
            slices.push(contexts.get(rollout)?.ids.as_slice());
        }
        Some(f(slices))
    }

    pub fn len(&self) -> usize {
        self.contexts.lock().len()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }
}

/// Sampling counters, named as `RolloutEngine.sampling_metrics()` names them.
#[derive(Default, Debug, Clone)]
pub struct Metrics {
    pub requests: u64,
    pub prompts: u64,
    pub submitted_requests: u64,
    pub submit_seconds: f64,
    /// SubmitSamplingBatch calls made, those that hit their deadline, the
    /// time submissions waited for a free call slot, and submissions resent
    /// because their acknowledgement did not decode.
    pub submit_attempts: u64,
    pub submit_attempt_timeouts: u64,
    pub submit_wait_seconds: f64,
    pub undecodable_acknowledgements: u64,
    pub queue_seconds: f64,
    pub request_seconds: f64,
    pub inflight_requests: u64,
    pub inflight_prompts: u64,
    pub peak_inflight_prompts: u64,
    pub peak_batch_bytes_estimate: u64,
    pub completion_rpcs: u64,
    pub polled_handles: u64,
    pub pushed_results: u64,
    pub pushed_bytes: u64,
    pub not_pushed_results: u64,
    pub duplicate_results: u64,
    pub subscription_streams_opened: u64,
    pub subscription_reconnects: u64,
    pub subscription_fallbacks: u64,
    pub result_credit_bytes: u64,
    pub credit_wait_seconds: f64,
}

impl Metrics {
    pub fn items(&self) -> Vec<(&'static str, f64)> {
        vec![
            ("requests", self.requests as f64),
            ("prompts", self.prompts as f64),
            ("submitted_requests", self.submitted_requests as f64),
            ("submit_seconds", self.submit_seconds),
            ("submit_attempts", self.submit_attempts as f64),
            (
                "submit_attempt_timeouts",
                self.submit_attempt_timeouts as f64,
            ),
            ("submit_wait_seconds", self.submit_wait_seconds),
            (
                "undecodable_acknowledgements",
                self.undecodable_acknowledgements as f64,
            ),
            ("queue_seconds", self.queue_seconds),
            ("request_seconds", self.request_seconds),
            ("inflight_requests", self.inflight_requests as f64),
            ("inflight_prompts", self.inflight_prompts as f64),
            ("peak_inflight_prompts", self.peak_inflight_prompts as f64),
            (
                "peak_batch_bytes_estimate",
                self.peak_batch_bytes_estimate as f64,
            ),
            ("completion_rpcs", self.completion_rpcs as f64),
            ("polled_handles", self.polled_handles as f64),
            ("pushed_results", self.pushed_results as f64),
            ("pushed_bytes", self.pushed_bytes as f64),
            ("not_pushed_results", self.not_pushed_results as f64),
            ("duplicate_results", self.duplicate_results as f64),
            (
                "subscription_streams_opened",
                self.subscription_streams_opened as f64,
            ),
            (
                "subscription_reconnects",
                self.subscription_reconnects as f64,
            ),
            ("subscription_fallbacks", self.subscription_fallbacks as f64),
            ("result_credit_bytes", self.result_credit_bytes as f64),
            ("credit_wait_seconds", self.credit_wait_seconds),
        ]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn request(id: u64, group_priority: i64, length_priority: f64, counter: u64) -> Request {
        Request {
            id,
            rollout: id,
            group_priority,
            length_priority,
            counter,
            cap: 16,
            compat: String::new(),
            estimated_bytes: 256,
            seed: 0,
            kv_group: String::new(),
            pin: String::new(),
            anchor: String::new(),
            previous: String::new(),
            routing_chunk: None,
            queued_at: Instant::now(),
        }
    }

    #[test]
    fn queue_orders_as_the_python_priority_queue() {
        let mut queue = Queue::default();
        queue.push(request(1, 0, 0.0, 1));
        queue.push(request(2, 0, 50.0, 2));
        queue.push(request(3, -1, 0.0, 3));
        queue.push(request(4, 0, 50.0, 4));
        let order: Vec<u64> = std::iter::from_fn(|| queue.pop().map(|r| r.id)).collect();
        // Group priority first, then longer predicted length, then FIFO.
        assert_eq!(order, vec![3, 2, 4, 1]);
    }

    #[test]
    fn withdrawn_requests_never_submit() {
        let mut queue = Queue::default();
        queue.push(request(1, 0, 0.0, 1));
        queue.push(request(2, 0, 0.0, 2));
        assert!(queue.withdraw(2));
        let first = queue.pop().unwrap();
        assert!(queue.pop().is_none());
        assert!(queue.withdraw(1));
        assert!(queue.take(vec![first]).is_empty());
        assert!(!queue.withdraw(1));
        // A deferred request that was withdrawn is not put back.
        queue.push(request(3, 0, 0.0, 3));
        let third = queue.pop().unwrap();
        assert!(queue.withdraw(3));
        queue.defer(third);
        assert!(queue.is_empty());
    }

    #[test]
    fn slots_release_once_per_holder() {
        let slots = Slots::new(1);
        assert!(slots.try_acquire());
        slots.hold(7);
        assert!(!slots.try_acquire());
        slots.release(7);
        slots.release(7);
        assert_eq!(slots.available(), 1);
    }
}
