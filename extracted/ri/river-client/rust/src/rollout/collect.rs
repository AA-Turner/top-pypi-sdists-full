//! Result collection: every accepted sampling handle until its result, a
//! failure or its deadline. Handles are polled with `RetrieveSamplingResults`
//! (as `SamplingResultCollector`) or pushed over subscriptions (`push`).

use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};
use std::sync::Arc;
use std::time::{Duration, Instant};

use bytes::Bytes;
use parking_lot::Mutex;
use tokio::sync::Notify;
use tonic::transport::Channel;

use crate::rollout::config::Delivery;
use crate::rollout::core::Shared;
use crate::rollout::push::{self, Credit, ShardState};
use crate::rollout::state::Event;
use crate::rollout::transport::{self, Error, RawCodec};
use crate::rollout::wire::{self, Outcome};

pub const MAX_SAMPLING_BATCH: usize = 128;
const STREAMS_PER_CONNECTION: usize = 8;
// The scheduler sleeps until the next handle falls due, at least MIN_WAKE so
// handles falling due together share a sweep, and at most MAX_WAKE.
const MIN_WAKE: Duration = Duration::from_millis(10);
const MAX_WAKE: Duration = Duration::from_millis(50);
// Retries of a non-transient retrieval error before a handle fails.
const POLL_MAX_RETRIES: u32 = 6;
const INITIAL_DELAY: Duration = Duration::from_millis(500);
const MAX_DELAY: Duration = Duration::from_secs(5);

pub struct Entry {
    pub request: u64,
    pub batch: u64,
    pub deadline: Instant,
    pub next_poll: Instant,
    pub retries: u32,
    pub delay: Duration,
    /// In a snapshot, or received and settling.
    pub busy: bool,
    /// Never pushed: too large for the server to push, or aborted twice.
    pub poll_only: bool,
    pub aborts: u32,
    /// Its order in the poll queue; a stale queue item has another.
    pub order: u64,
    pub shard: Option<usize>,
}

pub struct BatchProgress {
    pub remaining: usize,
    pub started: Instant,
}

#[derive(Default)]
pub struct State {
    pub entries: HashMap<String, Entry>,
    /// Every polled handle not in a snapshot, as (next_poll, order, id).
    pub idle: BinaryHeap<Reverse<(Instant, u64, String)>>,
    pub order: u64,
    pub active: usize,
    pub expire_at: Option<Instant>,
    pub batches: HashMap<u64, BatchProgress>,
    pub shards: Vec<ShardState>,
    pub credit: Credit,
    /// Shards granted credit since they were last woken.
    pub granted_to: Vec<usize>,
    pub closed: bool,
}

pub struct Collector {
    pub shared: Arc<Shared>,
    pub state: Mutex<State>,
    pub notify: Notify,
    pub shard_notify: Vec<Notify>,
    connections: Mutex<Vec<(Channel, usize)>>,
    pub delivery: Delivery,
    pub max_poll_rpcs: usize,
    pub poll_interval: Duration,
    /// Polled result bytes Python has not drained, and their bound: retrieval
    /// streams stop reading at the bound, as pushed results stop at credit.
    poll_held: Mutex<u64>,
    poll_budget: u64,
    poll_room: Notify,
}

/// How a handle ended.
pub enum Resolution {
    Result {
        inference: Bytes,
        held: u64,
        shard: Option<usize>,
    },
    Failed(Error),
}

impl Collector {
    pub fn new(shared: Arc<Shared>) -> Arc<Self> {
        let native = shared.config.native.as_ref().expect("native sampling");
        let transport = &native.transport;
        let shards = match transport.delivery {
            Delivery::Push => transport.subscriptions.max(1),
            Delivery::Poll => 0,
        };
        let state = State {
            shards: (0..shards).map(|_| ShardState::default()).collect(),
            credit: Credit::new(transport.result_credit_bytes),
            ..State::default()
        };
        shared.metrics.lock().result_credit_bytes = transport.result_credit_bytes;
        Arc::new(Self {
            delivery: transport.delivery,
            max_poll_rpcs: transport.max_poll_rpcs.max(1),
            poll_interval: transport.poll_interval,
            shard_notify: (0..shards).map(|_| Notify::new()).collect(),
            state: Mutex::new(state),
            notify: Notify::new(),
            connections: Mutex::new(Vec::new()),
            poll_held: Mutex::new(0),
            poll_budget: transport.result_credit_bytes,
            poll_room: Notify::new(),
            shared,
        })
    }

    pub fn start(self: &Arc<Self>, runtime: &tokio::runtime::Handle) {
        runtime.spawn(self.clone().run());
        for index in 0..self.shard_notify.len() {
            runtime.spawn(push::run_shard(self.clone(), index));
        }
    }

    pub fn close(&self) {
        self.state.lock().closed = true;
        self.notify.notify_one();
        for notify in &self.shard_notify {
            notify.notify_one();
        }
    }

    /// Takes over a submitted batch's handles.
    pub fn register(&self, batch: u64, handles: Vec<(String, u64)>, deadline: Instant) {
        let now = Instant::now();
        let mut state = self.state.lock();
        state.batches.insert(
            batch,
            BatchProgress {
                remaining: handles.len(),
                started: now,
            },
        );
        state.expire_at = Some(state.expire_at.map_or(deadline, |at| at.min(deadline)));
        let shards = state.shards.len();
        for (id, request) in handles {
            state.order += 1;
            let order = state.order;
            let shard = (shards > 0).then(|| crc32fast::hash(id.as_bytes()) as usize % shards);
            state.entries.insert(
                id.clone(),
                Entry {
                    request,
                    batch,
                    deadline,
                    next_poll: now,
                    retries: 0,
                    delay: INITIAL_DELAY,
                    busy: false,
                    poll_only: false,
                    aborts: 0,
                    order,
                    shard,
                },
            );
            match shard {
                Some(index) => {
                    let polling = state.shards[index].polling(now);
                    state.shards[index].members.insert(id.clone());
                    state.shards[index].dirty = true;
                    if polling {
                        state.idle.push(Reverse((now, order, id)));
                    }
                }
                None => state.idle.push(Reverse((now, order, id))),
            }
        }
        drop(state);
        self.notify.notify_one();
        for notify in &self.shard_notify {
            notify.notify_one();
        }
    }

    /// Ends a handle and tells Python.
    pub fn resolve(&self, state: &mut State, id: &str, resolution: Resolution) {
        let Some(entry) = state.entries.remove(id) else {
            return;
        };
        let event = match resolution {
            Resolution::Result {
                inference,
                held,
                shard,
            } => Event::Result {
                request: entry.request,
                handle: id.to_owned(),
                inference,
                held,
                shard,
            },
            Resolution::Failed(error) => Event::Failed {
                request: entry.request,
                handle: Some(id.to_owned()),
                error,
            },
        };
        self.finish_batch_member(state, entry.batch);
        self.shared.events.emit(event);
    }

    fn finish_batch_member(&self, state: &mut State, batch: u64) {
        let Some(progress) = state.batches.get_mut(&batch) else {
            return;
        };
        progress.remaining -= 1;
        let mut metrics = self.shared.metrics.lock();
        metrics.inflight_prompts = metrics.inflight_prompts.saturating_sub(1);
        if progress.remaining == 0 {
            let started = progress.started;
            state.batches.remove(&batch);
            metrics.inflight_requests = metrics.inflight_requests.saturating_sub(1);
            metrics.request_seconds += started.elapsed().as_secs_f64();
        }
    }

    pub fn poll_drained(&self, bytes: u64) {
        let mut held = self.poll_held.lock();
        *held = held.saturating_sub(bytes);
        drop(held);
        self.poll_room.notify_waiters();
    }

    /// Waits until polled results Python has not drained fit the budget.
    async fn wait_for_poll_room(&self) {
        loop {
            let room = self.poll_room.notified();
            if *self.poll_held.lock() < self.poll_budget {
                return;
            }
            room.await;
        }
    }

    /// Fails every handle, as a lost session does.
    pub fn fail_all(&self, error: &Error) {
        let mut state = self.state.lock();
        let ids: Vec<String> = state.entries.keys().cloned().collect();
        for id in ids {
            self.resolve(&mut state, &id, Resolution::Failed(error.clone()));
        }
    }

    /// Retries a handle after `error`, or fails it; true when it retries.
    pub fn fail_or_retry(&self, state: &mut State, id: &str, error: Error, retry: bool) -> bool {
        let Some(entry) = state.entries.get_mut(id) else {
            return false;
        };
        if retry && error.kind == transport::ErrorKind::Connection {
            let status = error.status_name().unwrap_or("UNKNOWN");
            if !transport::terminal(status) {
                if !transport::transient(status) {
                    entry.retries += 1;
                }
                if entry.retries <= POLL_MAX_RETRIES {
                    entry.next_poll = Instant::now() + entry.delay;
                    entry.delay = (entry.delay * 2).min(MAX_DELAY);
                    return true;
                }
            }
        }
        self.resolve(state, id, Resolution::Failed(error));
        false
    }

    /// Puts a handle a subscription no longer delivers in the poll queue.
    pub fn requeue(&self, state: &mut State, id: &str) {
        state.order += 1;
        let order = state.order;
        let Some(entry) = state.entries.get_mut(id) else {
            return;
        };
        if entry.busy {
            return;
        }
        entry.order = order;
        let next = entry.next_poll;
        state.idle.push(Reverse((next, order, id.to_owned())));
        self.notify.notify_one();
    }

    /// Whether a subscription delivers this handle rather than a poll.
    fn pushed(state: &State, entry: &Entry, now: Instant) -> bool {
        match entry.shard {
            Some(index) if !entry.poll_only => !state.shards[index].polling(now),
            _ => false,
        }
    }

    async fn run(self: Arc<Self>) {
        loop {
            let notified = self.notify.notified();
            let wake = {
                let state = self.state.lock();
                if state.closed {
                    return;
                }
                let now = Instant::now();
                let mut wake = state.expire_at;
                if state.active < self.max_poll_rpcs
                    && let Some(Reverse((at, _, _))) = state.idle.peek()
                {
                    wake = Some(wake.map_or(*at, |w| w.min(*at)));
                }
                wake.map_or(MAX_WAKE, |at| at.saturating_duration_since(now))
                    .clamp(MIN_WAKE, MAX_WAKE)
            };
            tokio::select! {
                () = notified => {}
                () = tokio::time::sleep(wake) => {}
            }
            self.poll_due();
        }
    }

    fn expire(&self, state: &mut State, now: Instant) {
        state.expire_at = None;
        let expired: Vec<String> = state
            .entries
            .iter()
            .filter(|(_, entry)| now >= entry.deadline)
            .map(|(id, _)| id.clone())
            .collect();
        for id in expired {
            let error = Error::timeout("Sampling timed out");
            self.resolve(state, &id, Resolution::Failed(error));
        }
        state.expire_at = state.entries.values().map(|entry| entry.deadline).min();
    }

    fn poll_due(self: &Arc<Self>) {
        let mut state = self.state.lock();
        let now = Instant::now();
        if state.expire_at.is_some_and(|at| now >= at) {
            self.expire(&mut state, now);
        }
        if state.active >= self.max_poll_rpcs {
            return;
        }
        let mut due = Vec::new();
        while let Some(Reverse((at, _, _))) = state.idle.peek() {
            if *at > now {
                break;
            }
            let Reverse(item) = state.idle.pop().expect("peeked");
            let Some(entry) = state.entries.get(&item.2) else {
                continue;
            };
            if entry.order != item.1 || entry.busy {
                continue;
            }
            if Self::pushed(&state, entry, now) {
                // A subscription delivers it until something hands it back.
                continue;
            }
            due.push(item);
        }
        let mut chunks: Vec<Vec<String>> = Vec::new();
        for chunk in due.chunks(MAX_SAMPLING_BATCH) {
            if state.active >= self.max_poll_rpcs {
                break;
            }
            let ids: Vec<String> = chunk.iter().map(|item| item.2.clone()).collect();
            for id in &ids {
                if let Some(entry) = state.entries.get_mut(id) {
                    entry.busy = true;
                }
            }
            state.active += 1;
            chunks.push(ids);
        }
        for item in due {
            if state.entries.get(&item.2).is_some_and(|entry| !entry.busy) {
                state.idle.push(Reverse(item));
            }
        }
        drop(state);
        for ids in chunks {
            tokio::spawn(self.clone().snapshot(ids));
        }
    }

    /// A poll connection: the least busy, or a new one when all are full.
    fn connection(&self) -> Result<(usize, Channel), Error> {
        let mut connections = self.connections.lock();
        if let Some((index, (channel, streams))) = connections
            .iter_mut()
            .enumerate()
            .min_by_key(|(_, (_, streams))| *streams)
            .filter(|(_, (_, streams))| *streams < STREAMS_PER_CONNECTION)
        {
            *streams += 1;
            return Ok((index, channel.clone()));
        }
        let native = self.shared.native();
        let channel = transport::channel(
            &self.shared.config.endpoint,
            Some(native.transport.stream_window_bytes),
        )?;
        connections.push((channel.clone(), 1));
        Ok((connections.len() - 1, channel))
    }

    fn connection_done(&self, index: usize) {
        if let Some((_, streams)) = self.connections.lock().get_mut(index) {
            *streams = streams.saturating_sub(1);
        }
    }

    async fn snapshot(self: Arc<Self>, ids: Vec<String>) {
        {
            let mut metrics = self.shared.metrics.lock();
            metrics.completion_rpcs += 1;
            metrics.polled_handles += ids.len() as u64;
        }
        let mut open: HashMap<String, ()> = ids.iter().map(|id| (id.clone(), ())).collect();
        let mut retrying: Vec<String> = Vec::new();
        let mut connection = None;
        let outcome: Result<(), (Error, bool)> = async {
            let remaining = {
                let state = self.state.lock();
                ids.iter()
                    .filter_map(|id| state.entries.get(id))
                    .map(|entry| entry.deadline)
                    .max()
                    .map(|deadline| deadline.saturating_duration_since(Instant::now()))
                    .unwrap_or_default()
            };
            if remaining.is_zero() {
                return Err((
                    Error::timeout("Sampling timed out before result retrieval"),
                    false,
                ));
            }
            let native = self.shared.native();
            let refs: Vec<&str> = ids.iter().map(String::as_str).collect();
            let body = wire::encode_retrieve(&refs, native.source.model_id());
            let (index, channel) = self.connection().map_err(|error| (error, false))?;
            connection = Some(index);
            let endpoint = &self.shared.config.endpoint;
            let mut grpc = transport::grpc(channel, endpoint, true);
            let status_error =
                |status: tonic::Status| (Error::from_status(&status, "Retrieving samples"), true);
            grpc.ready()
                .await
                .map_err(|error| status_error(tonic::Status::unavailable(error.to_string())))?;
            // The call's timeout covers its headers; this one bounds reading
            // the whole snapshot, so a stalled body cannot hold a poll slot.
            let timeout = remaining.min(Duration::from_secs(30));
            let until = tokio::time::Instant::now() + timeout;
            let expired = || status_error(tonic::Status::deadline_exceeded("Retrieval timed out"));
            let request = transport::request(endpoint, body, Some(timeout));
            let path = http::uri::PathAndQuery::from_static(transport::RETRIEVE_PATH);
            let mut stream =
                tokio::time::timeout_at(until, grpc.server_streaming(request, path, RawCodec))
                    .await
                    .map_err(|_| expired())?
                    .map_err(status_error)?
                    .into_inner();
            let mut seen = 0usize;
            loop {
                self.wait_for_poll_room().await;
                let message = tokio::time::timeout_at(until, stream.message())
                    .await
                    .map_err(|_| expired())?;
                let Some(frame) = message.map_err(status_error)? else {
                    break;
                };
                let Some((id, outcome)) = wire::sampling_result(&frame, &frame) else {
                    return Err((
                        Error::river("Invalid sampling snapshot: undecodable result"),
                        false,
                    ));
                };
                if open.remove(&id).is_none() {
                    return Err((
                        Error::river("Invalid sampling snapshot: unknown or duplicate handle"),
                        false,
                    ));
                }
                seen += 1;
                let mut state = self.state.lock();
                if !state.entries.contains_key(&id) {
                    continue;
                }
                match outcome {
                    Outcome::Pending => {
                        open.insert(id, ());
                    }
                    Outcome::Inference(inference) => {
                        let held = frame.len() as u64;
                        *self.poll_held.lock() += held;
                        let resolution = Resolution::Result {
                            inference,
                            held,
                            shard: None,
                        };
                        self.resolve(&mut state, &id, resolution);
                    }
                    Outcome::Failed { category, message } => {
                        let error = Error::river(format!("{category}: {message}"));
                        self.resolve(&mut state, &id, Resolution::Failed(error));
                    }
                    Outcome::Error { code, message } => {
                        let error = Error::retrieval(code, message);
                        if transport::terminal(error.status_name().unwrap_or("UNKNOWN")) {
                            self.resolve(&mut state, &id, Resolution::Failed(error));
                        } else if self.fail_or_retry(&mut state, &id, error, true) {
                            open.insert(id.clone(), ());
                            retrying.push(id);
                        }
                    }
                    Outcome::Missing => {
                        let error = Error::river("Missing sampling result");
                        self.resolve(&mut state, &id, Resolution::Failed(error));
                    }
                }
            }
            if seen != ids.len() {
                return Err((Error::river("Incomplete sampling snapshot"), false));
            }
            Ok(())
        }
        .await;
        if let Some(index) = connection {
            self.connection_done(index);
        }
        let mut state = self.state.lock();
        if let Err((error, retry)) = outcome {
            let failed: Vec<&String> = ids
                .iter()
                .filter(|id| open.contains_key(*id) && !retrying.contains(id))
                .collect();
            for id in failed {
                if state.entries.contains_key(id)
                    && self.fail_or_retry(&mut state, id, error.clone(), retry)
                {
                    retrying.push(id.clone());
                }
            }
        }
        // Return the snapshot's pending handles to the poll queue.
        let now = Instant::now();
        for id in &ids {
            state.order += 1;
            let order = state.order;
            let interval = self.poll_interval;
            let Some(entry) = state.entries.get_mut(id) else {
                continue;
            };
            entry.busy = false;
            if !retrying.contains(id) {
                entry.retries = 0;
                entry.delay = INITIAL_DELAY;
                entry.next_poll = now + interval;
            }
            entry.order = order;
            let next = entry.next_poll;
            state.idle.push(Reverse((next, order, id.clone())));
        }
        state.active -= 1;
        drop(state);
        self.notify.notify_one();
    }
}
