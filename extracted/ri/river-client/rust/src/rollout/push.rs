//! Server-pushed results (`sampling_result_subscription_v1`), as
//! river-client's `_subscription.py` receives them.
//!
//! Handles are sharded over N `SubscribeSamplingResults` streams by CRC32 of
//! the request id, each stream on its own connection. One credit budget bounds
//! received results Python has not yet drained. Credit grants and delivery
//! acknowledgements travel together, at most one message per stream every
//! `FLUSH_DELAY`, so small DATA frames cannot exhaust an HTTP/2 peer's
//! per-connection frame budget. A stream the server cannot serve falls back to
//! polling for a minute; handles the server does not push (`too_large`), or
//! whose transfer aborted twice, are polled.

use std::collections::{HashSet, VecDeque};
use std::sync::Arc;
use std::time::{Duration, Instant};

use bytes::Bytes;
use prost::Message;
use tokio::sync::mpsc;
use tokio_stream::wrappers::UnboundedReceiverStream;
use tonic::Code;
use tonic::transport::Channel;

use crate::pb::river::api::v1 as pb;
use crate::rollout::collect::{Collector, Resolution, State};
use crate::rollout::transport::{self, Error, RawCodec};
use crate::rollout::wire::{self, Field, Outcome};

const WATCH_BATCH: usize = 1024;
const ACK_BATCH: usize = 4096;
const TRANSFER_RATE: f64 = (1u64 << 20) as f64;
const ABORTS_BEFORE_POLL: u32 = 2;
const FALLBACK: Duration = Duration::from_secs(60);
const FLUSH_DELAY: Duration = Duration::from_millis(20);
const ACK_RESEND_WINDOW: Duration = Duration::from_secs(1);
const SYNC_INTERVAL: Duration = Duration::from_secs(1);
/// Only a `result` response consumes credit: its field 1 key byte.
const RESULT_KEY: u8 = 0x0a;

#[derive(Default)]
pub struct ShardState {
    pub members: HashSet<String>,
    /// Members were added since the last sync: watch them now.
    pub dirty: bool,
    watched: HashSet<String>,
    pending_acks: Vec<String>,
    pending_credit: u64,
    /// Credit granted and not yet received.
    outstanding: u64,
    active: bool,
    open: bool,
    poll_until: Option<Instant>,
    announced: Option<(String, u64)>,
    sender: Option<mpsc::UnboundedSender<Bytes>>,
    flush_at: Option<Instant>,
    sent_acks: VecDeque<(Instant, Vec<String>)>,
    resent: HashSet<String>,
}

impl ShardState {
    pub fn polling(&self, now: Instant) -> bool {
        self.poll_until.is_some_and(|until| now < until)
    }

    fn send(&mut self, message: pb::sampling_subscription_request::Message) {
        if let Some(sender) = &self.sender {
            let request = pb::SamplingSubscriptionRequest {
                message: Some(message),
            };
            let _ = sender.send(Bytes::from(request.encode_to_vec()));
        }
    }

    /// Adds credit to the next message; it is flushed within `FLUSH_DELAY`.
    fn grant(&mut self, credit: u64) {
        if self.sender.is_none() {
            return;
        }
        self.pending_credit += credit;
        self.schedule_flush();
    }

    fn acknowledge(&mut self, request_id: String) {
        self.pending_acks.push(request_id);
        self.schedule_flush();
    }

    fn schedule_flush(&mut self) {
        if self.flush_at.is_none() && self.sender.is_some() {
            self.flush_at = Some(Instant::now() + FLUSH_DELAY);
        }
    }

    /// Sends pending credit with up to one batch of acknowledgements.
    fn send_pending(&mut self) {
        let take = self.pending_acks.len().min(ACK_BATCH);
        let delivered: Vec<String> = self.pending_acks.drain(..take).collect();
        if !delivered.is_empty() {
            let now = Instant::now();
            while self
                .sent_acks
                .front()
                .is_some_and(|(at, _)| *at + ACK_RESEND_WINDOW < now)
            {
                self.sent_acks.pop_front();
            }
            self.sent_acks.push_back((now, delivered.clone()));
        }
        let credit = std::mem::take(&mut self.pending_credit);
        if credit > 0 || !delivered.is_empty() {
            self.send(pb::sampling_subscription_request::Message::Credit(
                pb::SamplingCredit {
                    bytes: credit,
                    delivered,
                },
            ));
        }
    }

    fn flush(&mut self) {
        self.flush_at = None;
        while (!self.pending_acks.is_empty() || self.pending_credit > 0) && self.sender.is_some() {
            self.send_pending();
        }
    }
}

/// One byte budget across every stream, served as `CreditAllocator` does.
pub struct Credit {
    pub budget: u64,
    granted: u64,
    held: u64,
    needs: VecDeque<(usize, u64, Instant)>,
    pub wait_seconds: f64,
}

impl Default for Credit {
    fn default() -> Self {
        Self::new(0)
    }
}

impl Credit {
    pub fn new(budget: u64) -> Self {
        Self {
            budget,
            granted: 0,
            held: 0,
            needs: VecDeque::new(),
            wait_seconds: 0.0,
        }
    }

    fn free(&self) -> u64 {
        self.budget.saturating_sub(self.granted + self.held)
    }
}

fn receive(state: &mut State, shard: usize, bytes: u64) {
    let used = bytes.min(state.shards[shard].outstanding);
    state.shards[shard].outstanding -= used;
    state.credit.granted -= used;
    state.credit.held += bytes;
}

fn release(state: &mut State, shard: usize, bytes: u64) {
    let bytes = bytes.min(state.shards[shard].outstanding);
    state.shards[shard].outstanding -= bytes;
    state.credit.granted -= bytes;
}

/// Received bytes were drained or dropped.
pub fn done(state: &mut State, bytes: u64) {
    state.credit.held = state.credit.held.saturating_sub(bytes);
    rebalance(state);
}

fn need(state: &mut State, shard: usize, bytes: u64) {
    state.credit.needs.retain(|(index, _, _)| *index != shard);
    state.credit.needs.push_back((shard, bytes, Instant::now()));
    rebalance(state);
}

fn detach(state: &mut State, shard: usize) {
    let outstanding = state.shards[shard].outstanding;
    release(state, shard, outstanding);
    state.credit.needs.retain(|(index, _, _)| *index != shard);
    rebalance(state);
}

/// Bytes to grant to meet a need now, or None if it must wait.
fn missing(state: &State, shard: usize, needed: u64) -> Option<u64> {
    let outstanding = state.shards[shard].outstanding;
    let missing = needed.saturating_sub(outstanding);
    let alone = state.credit.granted == outstanding && state.credit.held == 0;
    (state.credit.free() >= missing || alone).then_some(missing)
}

fn next_need(state: &State) -> Option<(usize, u64)> {
    for (index, (shard, needed, _)) in state.credit.needs.iter().enumerate() {
        if index > 0 && state.shards[*shard].outstanding == 0 {
            continue;
        }
        if let Some(missing) = missing(state, *shard, *needed) {
            return Some((index, missing));
        }
    }
    // Every granted byte sits with a waiting need and nothing waits to
    // drain: serve the oldest anyway, as a need larger than the budget is.
    if state.credit.held == 0 && !state.credit.needs.is_empty() {
        let waiting: u64 = state
            .credit
            .needs
            .iter()
            .map(|(shard, _, _)| state.shards[*shard].outstanding)
            .sum();
        if state.credit.granted == waiting {
            let (shard, needed, _) = state.credit.needs[0];
            return Some((0, needed.saturating_sub(state.shards[shard].outstanding)));
        }
    }
    None
}

fn grant(state: &mut State, shard: usize, bytes: u64) {
    if !state.granted_to.contains(&shard) {
        state.granted_to.push(shard);
    }
    state.shards[shard].outstanding += bytes;
    state.credit.granted += bytes;
    state.shards[shard].grant(bytes);
}

pub fn rebalance(state: &mut State) {
    let shards = &state.shards;
    state
        .credit
        .needs
        .retain(|(index, _, _)| shards[*index].open);
    while let Some((index, missing)) = next_need(state) {
        let (shard, _, since) = state.credit.needs.remove(index).expect("need");
        state.credit.wait_seconds += since.elapsed().as_secs_f64();
        if missing > 0 {
            grant(state, shard, missing);
        }
    }
    if !state.credit.needs.is_empty() {
        return;
    }
    let share = (state.credit.budget / state.shards.len().max(1) as u64).max(1);
    for index in 0..state.shards.len() {
        let shard = &state.shards[index];
        if shard.open && shard.active && shard.outstanding < share {
            let amount = (share - shard.outstanding).min(state.credit.free());
            if amount > 0 {
                grant(state, index, amount);
            }
        }
    }
}

impl Collector {
    /// Python took a result: return its bytes to the budget, and
    /// acknowledge a pushed one.
    pub fn delivered(&self, shard: Option<usize>, handle: &str, held: u64) {
        let Some(shard) = shard else {
            self.poll_drained(held);
            return;
        };
        let mut state = self.state.lock();
        if let Some(shard_state) = state.shards.get_mut(shard) {
            shard_state.acknowledge(handle.to_owned());
        }
        done(&mut state, held);
        self.wake_granted(&mut state);
    }

    /// Wakes the shards credit was granted to, to schedule their flush.
    fn wake_granted(&self, state: &mut State) {
        for shard in std::mem::take(&mut state.granted_to) {
            self.shard_notify[shard].notify_one();
        }
    }
}

/// Watches due members and forgets resolved or polled ones.
fn sync(state: &mut State, shard: usize, now: Instant) {
    if state.shards[shard].sender.is_none() {
        return;
    }
    let mut watch = Vec::new();
    let mut forget = Vec::new();
    let members: Vec<String> = state.shards[shard].members.iter().cloned().collect();
    for id in members {
        let (gone, due) = match state.entries.get(&id) {
            None => (true, false),
            Some(entry) if entry.poll_only => (true, false),
            Some(entry) => (false, !entry.busy && entry.next_poll <= now),
        };
        let shard_state = &mut state.shards[shard];
        if gone {
            shard_state.members.remove(&id);
            if shard_state.watched.remove(&id) {
                forget.push(id);
            }
        } else if due && !shard_state.watched.contains(&id) {
            shard_state.watched.insert(id.clone());
            watch.push(id);
        }
    }
    let shard_state = &mut state.shards[shard];
    for chunk in forget.chunks(WATCH_BATCH) {
        shard_state.send(pb::sampling_subscription_request::Message::Forget(
            pb::SamplingHandles {
                request_ids: chunk.to_vec(),
            },
        ));
    }
    for chunk in watch.chunks(WATCH_BATCH) {
        shard_state.send(pb::sampling_subscription_request::Message::Watch(
            pb::SamplingHandles {
                request_ids: chunk.to_vec(),
            },
        ));
    }
}

/// Drops members that resolved or went to polling.
fn prune(state: &mut State, shard: usize) {
    let entries = &state.entries;
    state.shards[shard]
        .members
        .retain(|id| entries.get(id).is_some_and(|entry| !entry.poll_only));
}

/// Keeps one subscription open while the shard has handles.
pub async fn run_shard(collector: Arc<Collector>, shard: usize) {
    let mut backoff = Duration::from_millis(500);
    let mut channel: Option<Channel> = None;
    loop {
        let notified = collector.shard_notify[shard].notified();
        let wait = {
            let mut state = collector.state.lock();
            if state.closed && state.shards[shard].pending_acks.is_empty() {
                return;
            }
            prune(&mut state, shard);
            let now = Instant::now();
            let shard_state = &state.shards[shard];
            if let Some(until) = shard_state.poll_until.filter(|until| now < *until) {
                Some(until.saturating_duration_since(now).min(SYNC_INTERVAL))
            } else if shard_state.members.is_empty() && shard_state.pending_acks.is_empty() {
                Some(SYNC_INTERVAL)
            } else {
                None
            }
        };
        if let Some(wait) = wait {
            tokio::select! {
                () = notified => {}
                () = tokio::time::sleep(wait) => {}
            }
            continue;
        }
        if channel.is_none() {
            match transport::channel(
                &collector.shared.config.endpoint,
                Some(collector.shared.native().transport.stream_window_bytes),
            ) {
                Ok(new) => channel = Some(new),
                Err(error) => {
                    fail(&collector, shard, &error);
                    tokio::time::sleep(backoff).await;
                    continue;
                }
            }
        }
        match stream(&collector, shard, channel.clone().expect("channel")).await {
            Ok(()) => backoff = Duration::from_millis(500),
            Err(status) => {
                let code = status.code();
                if matches!(code, Code::Unimplemented | Code::ResourceExhausted) {
                    // An older replica or a full subscription limit: poll a while.
                    collector.shared.metrics.lock().subscription_fallbacks += 1;
                    let mut state = collector.state.lock();
                    state.shards[shard].poll_until = Some(Instant::now() + FALLBACK);
                    let members: Vec<String> =
                        state.shards[shard].members.iter().cloned().collect();
                    for id in members {
                        collector.requeue(&mut state, &id);
                    }
                    continue;
                }
                if transport::terminal(transport::code_name(code)) {
                    fail(
                        &collector,
                        shard,
                        &Error::from_status(&status, "Receiving samples"),
                    );
                    continue;
                }
                collector.shared.metrics.lock().subscription_reconnects += 1;
                tokio::time::sleep(backoff).await;
                backoff = (backoff * 2).min(Duration::from_secs(5));
            }
        }
    }
}

/// Fails the handles still awaiting delivery.
fn fail(collector: &Collector, shard: usize, error: &Error) {
    let mut state = collector.state.lock();
    let members: Vec<String> = state.shards[shard].members.iter().cloned().collect();
    for id in members {
        if state.entries.get(&id).is_some_and(|entry| !entry.busy) {
            collector.resolve(&mut state, &id, Resolution::Failed(error.clone()));
            state.shards[shard].members.remove(&id);
        }
    }
    state.shards[shard].pending_acks.clear();
}

async fn stream(
    collector: &Arc<Collector>,
    shard: usize,
    channel: Channel,
) -> Result<(), tonic::Status> {
    let native = collector.shared.native();
    let endpoint = &collector.shared.config.endpoint;
    let (sender, receiver) = mpsc::unbounded_channel::<Bytes>();
    let open = pb::SamplingSubscriptionRequest {
        message: Some(pb::sampling_subscription_request::Message::Open(
            pb::SamplingSubscriptionOpen {
                model_id: native.source.model_id().map(str::to_owned),
                credit_bytes: 0,
                max_duration_seconds: 0,
            },
        )),
    };
    sender
        .send(Bytes::from(open.encode_to_vec()))
        .expect("open receiver");
    // Uncompressed: the server refuses compressed subscriptions.
    let mut grpc = transport::grpc(channel, endpoint, false);
    grpc.ready()
        .await
        .map_err(|error| tonic::Status::unavailable(error.to_string()))?;
    let request = transport::request(endpoint, UnboundedReceiverStream::new(receiver), None);
    let path = http::uri::PathAndQuery::from_static(transport::SUBSCRIBE_PATH);
    collector.shared.metrics.lock().subscription_streams_opened += 1;
    // The stream's first messages are queued before the call starts: a
    // server may send nothing, headers included, until it has handles.
    {
        let mut state = collector.state.lock();
        let shard_state = &mut state.shards[shard];
        shard_state.sender = Some(sender);
        shard_state.watched.clear();
        shard_state.announced = None;
        shard_state.outstanding = 0;
        shard_state.active = true;
        shard_state.open = true;
        shard_state.sent_acks.clear();
        while !shard_state.pending_acks.is_empty() {
            shard_state.send_pending();
        }
        sync(&mut state, shard, Instant::now());
        if state.shards[shard].members.is_empty() || state.closed {
            // Opened only to deliver acknowledgements: end once they are sent.
            state.shards[shard].sender = None;
        }
        rebalance(&mut state);
    }
    let result = async {
        let silence = collector.shared.native().transport.silence;
        // A server may hold its response headers until it has a message, so
        // silence counts from the call's start.
        let call = tokio::time::timeout(silence, grpc.streaming(request, path, RawCodec)).await;
        let Ok(call) = call else {
            collector.shared.metrics.lock().subscription_reconnects += 1;
            return Ok(());
        };
        let mut responses = call?.into_inner();
        let mut last_sync = Instant::now();
        // Silence counts from the last message received, whatever else wakes
        // the loop (registrations, flushes, sync ticks).
        let mut last_message = Instant::now();
        loop {
            let notified = collector.shard_notify[shard].notified();
            let (deadline, flush_at) = {
                let state = collector.state.lock();
                let shard_state = &state.shards[shard];
                let transfer = shard_state
                    .announced
                    .as_ref()
                    .map_or(0.0, |(_, bytes)| *bytes as f64 / TRANSFER_RATE);
                (
                    last_message + silence + Duration::from_secs_f64(transfer),
                    shard_state.flush_at,
                )
            };
            let flush = async {
                match flush_at {
                    Some(at) => tokio::time::sleep_until(at.into()).await,
                    None => std::future::pending().await,
                }
            };
            let next_sync = last_sync + SYNC_INTERVAL;
            tokio::select! {
                message = responses.message() => {
                    last_message = Instant::now();
                    match message {
                        Err(status) => {
                            note_abort(collector, shard);
                            return Err(status);
                        }
                        // The server ended with OK: lifetime or rotation.
                        Ok(None) => return Ok(()),
                        Ok(Some(frame)) => on_message(collector, shard, frame),
                    }
                }
                () = tokio::time::sleep_until(deadline.into()) => {
                    collector.shared.metrics.lock().subscription_reconnects += 1;
                    note_abort(collector, shard);
                    return Ok(());
                }
                () = flush => collector.state.lock().shards[shard].flush(),
                () = notified => {}
                () = tokio::time::sleep_until(next_sync.into()) => {}
            }
            // A message may have moved credit to other shards.
            collector.wake_granted(&mut collector.state.lock());
            let now = Instant::now();
            let mut state = collector.state.lock();
            if state.shards[shard].dirty || now >= next_sync {
                state.shards[shard].dirty = false;
                sync(&mut state, shard, now);
                last_sync = now;
                if state.closed && state.shards[shard].sender.is_some() {
                    state.shards[shard].flush();
                    state.shards[shard].sender = None;
                }
            }
        }
    }
    .await;
    let mut state = collector.state.lock();
    let shard_state = &mut state.shards[shard];
    shard_state.open = false;
    shard_state.sender = None;
    shard_state.flush_at = None;
    shard_state.pending_credit = 0;
    // Handles this stream watched are re-watched by the next one.
    shard_state.watched.clear();
    // The server may not have read the last acknowledgements: send recent
    // ones again, once.
    let recent = Instant::now() - ACK_RESEND_WINDOW;
    let again: Vec<String> = shard_state
        .sent_acks
        .iter()
        .filter(|(at, _)| *at >= recent)
        .flat_map(|(_, ids)| ids.iter())
        .filter(|id| !shard_state.resent.contains(*id))
        .cloned()
        .collect();
    shard_state.resent = again.iter().cloned().collect();
    shard_state.pending_acks.extend(again);
    shard_state.sent_acks.clear();
    detach(&mut state, shard);
    result
}

/// A result announced but not received counts toward polling it.
fn note_abort(collector: &Collector, shard: usize) {
    let mut state = collector.state.lock();
    let Some((id, _)) = state.shards[shard].announced.take() else {
        return;
    };
    let Some(entry) = state.entries.get_mut(&id) else {
        return;
    };
    entry.aborts += 1;
    if entry.aborts >= ABORTS_BEFORE_POLL {
        entry.poll_only = true;
        collector.requeue(&mut state, &id);
    }
}

fn on_message(collector: &Collector, shard: usize, frame: Bytes) {
    let mut state = collector.state.lock();
    let size = frame.len() as u64;
    if frame.first() == Some(&RESULT_KEY) {
        receive(&mut state, shard, size);
        state.shards[shard].announced = None;
        let result = wire::fields(&frame).and_then(|fields| {
            fields
                .into_iter()
                .find_map(|(field, value)| match (field, value) {
                    (1, Field::Len(result)) => Some(result),
                    _ => None,
                })
        });
        let parsed = result.and_then(|result| wire::sampling_result(&frame, result));
        let mut metrics = collector.shared.metrics.lock();
        metrics.pushed_bytes += size;
        let Some((id, outcome)) = parsed else {
            drop(metrics);
            done(&mut state, size);
            return;
        };
        let live = state.entries.get(&id).is_some_and(|entry| !entry.busy);
        if !live {
            metrics.duplicate_results += 1;
            drop(metrics);
            state.shards[shard].watched.remove(&id);
            state.shards[shard].acknowledge(id);
            done(&mut state, size);
            return;
        }
        metrics.pushed_results += 1;
        drop(metrics);
        state.shards[shard].watched.remove(&id);
        state.shards[shard].members.remove(&id);
        match outcome {
            Outcome::Inference(inference) => {
                // Credit returns when Python drains it (`Collector::delivered`).
                let resolution = Resolution::Result {
                    inference,
                    held: size,
                    shard: Some(shard),
                };
                collector.resolve(&mut state, &id, resolution);
            }
            Outcome::Failed { category, message } => {
                let error = Error::river(format!("{category}: {message}"));
                collector.resolve(&mut state, &id, Resolution::Failed(error));
                done(&mut state, size);
            }
            Outcome::Error { code, message } => {
                let error = Error::retrieval(code, message);
                if transport::terminal(error.status_name().unwrap_or("UNKNOWN")) {
                    collector.resolve(&mut state, &id, Resolution::Failed(error));
                } else if collector.fail_or_retry(&mut state, &id, error, true) {
                    // Watched again after the backoff, or polled while polling.
                    state.shards[shard].members.insert(id.clone());
                    state.shards[shard].dirty = true;
                    collector.requeue(&mut state, &id);
                }
                done(&mut state, size);
            }
            Outcome::Pending | Outcome::Missing => {
                let error = Error::river("Missing sampling result");
                collector.resolve(&mut state, &id, Resolution::Failed(error));
                done(&mut state, size);
            }
        }
        return;
    }
    let Ok(response) = pb::SamplingSubscriptionResponse::decode(frame) else {
        return;
    };
    use pb::sampling_subscription_response::Message as Kind;
    match response.message {
        Some(Kind::Credit(report)) => {
            release(&mut state, shard, report.released_bytes);
            if report.needed_bytes > 0 {
                state.shards[shard].active = true;
                need(&mut state, shard, report.needed_bytes);
            } else {
                // The stream had nothing to send; it asks again when it does.
                state.shards[shard].active = false;
                rebalance(&mut state);
            }
            let wait = state.credit.wait_seconds;
            collector.shared.metrics.lock().credit_wait_seconds = wait;
        }
        Some(Kind::Start(start)) => {
            state.shards[shard].announced = Some((start.request_id, start.bytes));
        }
        Some(Kind::TooLarge(too_large)) => {
            let id = too_large.request_id;
            state.shards[shard].watched.remove(&id);
            if state.shards[shard].members.remove(&id)
                && let Some(entry) = state.entries.get_mut(&id)
            {
                entry.poll_only = true;
                collector.shared.metrics.lock().not_pushed_results += 1;
                collector.requeue(&mut state, &id);
            }
        }
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A collector state with `n` open, active shards and `budget` credit.
    fn state(budget: u64, n: usize) -> State {
        let mut state = State {
            shards: (0..n).map(|_| ShardState::default()).collect(),
            credit: Credit::new(budget),
            ..State::default()
        };
        for shard in &mut state.shards {
            shard.open = true;
            shard.active = true;
        }
        state
    }

    fn outstanding(state: &State) -> Vec<u64> {
        state.shards.iter().map(|shard| shard.outstanding).collect()
    }

    // The same cases as river-client's CreditAllocatorTests.
    #[test]
    fn grants_stay_within_the_budget_and_needs_come_first() {
        let mut state = state(1000, 2);
        rebalance(&mut state);
        assert_eq!(outstanding(&state), vec![500, 500]);
        // Shard 0 receives 400 bytes, still undrained: nothing more is free.
        receive(&mut state, 0, 400);
        rebalance(&mut state);
        assert_eq!(state.credit.granted + state.credit.held, 1000);
        // Shard 1 needs 700: it hands back its 500 and waits for 700 free.
        release(&mut state, 1, 500);
        need(&mut state, 1, 700);
        assert_eq!(state.shards[1].outstanding, 0);
        // While the need waits, freed bytes are not lent to shard 0.
        done(&mut state, 400);
        assert_eq!(state.shards[1].outstanding, 700);
        assert!(state.credit.granted + state.credit.held <= 1000);
    }

    #[test]
    fn a_need_larger_than_the_budget_waits_until_nothing_is_held() {
        let mut state = state(100, 2);
        state.shards[1].active = false;
        receive(&mut state, 1, 50);
        need(&mut state, 0, 500);
        assert_eq!(state.shards[0].outstanding, 0);
        done(&mut state, 50);
        assert_eq!(state.shards[0].outstanding, 500);
    }

    #[test]
    fn a_later_need_holding_partial_credit_is_not_blocked() {
        let mut state = state(1000, 2);
        grant(&mut state, 1, 200);
        need(&mut state, 0, 900);
        need(&mut state, 1, 600);
        assert_eq!(
            state.shards[1].outstanding, 600,
            "the remainder fits: it goes first"
        );
        assert_eq!(state.shards[0].outstanding, 0);
        assert!(state.credit.granted + state.credit.held <= 1000);
        receive(&mut state, 1, 600);
        done(&mut state, 600);
        assert_eq!(state.shards[0].outstanding, 900);
    }

    #[test]
    fn needs_that_all_hold_partial_credit_still_progress() {
        let mut state = state(1000, 3);
        grant(&mut state, 1, 300);
        grant(&mut state, 2, 300);
        need(&mut state, 0, 900);
        need(&mut state, 1, 900);
        need(&mut state, 2, 900);
        assert_eq!(state.shards[0].outstanding, 900);
        assert!(state.credit.granted <= 1000 + 600);
        receive(&mut state, 0, 900);
        done(&mut state, 900);
        assert_eq!(state.shards[1].outstanding, 900);
    }
}
