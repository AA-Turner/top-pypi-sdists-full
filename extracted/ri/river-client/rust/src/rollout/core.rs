//! The core: admission, batching, submission and result collection, run on
//! its own Tokio runtime. Python enqueues requests and drains events; nothing
//! here calls into Python.

use std::os::unix::net::UnixStream;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::time::{Duration, Instant};

use bytes::Bytes;
use parking_lot::Mutex;
use tokio::runtime::Runtime;
use tokio::sync::Notify;

use crate::pb::river::api::v1 as pb;
use crate::rollout::collect::{Collector, MAX_SAMPLING_BATCH};
use crate::rollout::config::{Config, Native};
use crate::rollout::state::{Contexts, Event, Events, Metrics, Queue, Request, Slots};
use crate::rollout::submit;
use crate::rollout::transport::{self, Error, ProstCodec, RawCodec};
use crate::rollout::wire;

/// Batch slot holders live above every request id Python assigns.
const BATCH_HOLDER: u64 = 1 << 62;
/// One submission attempt's deadline, from when its call goes out: an
/// admission under load takes up to about 20 s.
const SUBMIT_ATTEMPT_TIMEOUT: Duration = Duration::from_secs(90);

pub struct Shared {
    pub config: Config,
    pub events: Events,
    pub metrics: Mutex<Metrics>,
    pub queue: Mutex<Queue>,
    pub queue_notify: Notify,
    pub slots: Slots,
    pub contexts: Contexts,
    /// Taken at close: the collector's tasks hold `Shared`, so it must not
    /// hold them back.
    collector: Mutex<Option<Arc<Collector>>>,
    pub closed: AtomicBool,
    batches: AtomicU64,
    submissions: submit::Pool,
}

impl Shared {
    pub fn native(&self) -> &Native {
        self.config.native.as_ref().expect("native sampling")
    }

    fn collector(&self) -> Option<Arc<Collector>> {
        self.collector.lock().clone()
    }
}

pub struct Core {
    pub shared: Arc<Shared>,
    runtime: Option<Runtime>,
}

impl Core {
    /// Starts the runtime; `waker` is written to whenever events arrive.
    pub fn start(config: Config, waker: UnixStream) -> Result<Self, Error> {
        waker
            .set_nonblocking(true)
            .map_err(|error| Error::invalid(format!("waker socket: {error}")))?;
        let runtime = tokio::runtime::Builder::new_multi_thread()
            .worker_threads(config.threads.max(1))
            .thread_name("river-rollout-core")
            .enable_all()
            .build()
            .map_err(|error| Error::invalid(format!("runtime: {error}")))?;
        let shared = Arc::new(Shared {
            slots: Slots::new(config.schedule.slots.max(1)),
            events: Events::new(waker),
            metrics: Mutex::new(Metrics::default()),
            queue: Mutex::new(Queue::default()),
            queue_notify: Notify::new(),
            contexts: Contexts::default(),
            collector: Mutex::new(None),
            closed: AtomicBool::new(false),
            batches: AtomicU64::new(0),
            submissions: submit::Pool::new(submit::CONNECTIONS, submit::PER_CONNECTION),
            config,
        });
        if shared.config.native.is_some() {
            let collector = Collector::new(shared.clone());
            collector.start(runtime.handle());
            *shared.collector.lock() = Some(collector);
        }
        runtime.spawn(dispatch(shared.clone()));
        Ok(Self {
            shared,
            runtime: Some(runtime),
        })
    }

    /// Queues requests together, so one dispatcher pass sees them all.
    pub fn enqueue_all(&self, requests: impl IntoIterator<Item = Request>) {
        let mut queue = self.shared.queue.lock();
        for request in requests {
            queue.push(request);
        }
        drop(queue);
        self.shared.queue_notify.notify_one();
    }

    /// Removes a request not yet submitted; false once it was.
    pub fn withdraw(&self, id: u64) -> bool {
        self.shared.queue.lock().withdraw(id)
    }

    pub fn release(&self, holder: u64) {
        self.shared.slots.release(holder);
    }

    pub fn extend(&self, rollout: u64, reset: bool, chunks: &[&[i32]]) {
        self.shared.contexts.extend(rollout, reset, chunks);
    }

    pub fn forget(&self, rollout: u64) {
        self.shared.contexts.forget(rollout);
    }

    /// Takes every event; returns pushed results' credit as they leave.
    pub fn drain(&self) -> Vec<Event> {
        let events = self.shared.events.take();
        if let Some(collector) = self.shared.collector() {
            for event in &events {
                if let Event::Result {
                    handle,
                    held,
                    shard,
                    ..
                } = event
                {
                    collector.delivered(*shard, handle, *held);
                }
            }
        }
        events
    }

    pub fn fail_all(&self, error: &Error) {
        if let Some(collector) = self.shared.collector() {
            collector.fail_all(error);
        }
    }

    pub fn metrics(&self) -> (Metrics, usize) {
        let mut metrics = self.shared.metrics.lock().clone();
        if let Some(collector) = self.shared.collector() {
            metrics.credit_wait_seconds = collector.state.lock().credit.wait_seconds;
        }
        (metrics, self.shared.queue.lock().len())
    }

    pub fn runtime(&self) -> &tokio::runtime::Handle {
        self.runtime.as_ref().expect("running").handle()
    }

    pub fn close(&mut self) {
        if self.shared.closed.swap(true, Ordering::SeqCst) {
            return;
        }
        self.shared.queue_notify.notify_waiters();
        let collector = self.shared.collector.lock().take();
        if let Some(collector) = collector {
            collector.close();
        }
        if let Some(runtime) = self.runtime.take() {
            // Subscriptions send their last acknowledgements first.
            runtime.block_on(async { tokio::time::sleep(Duration::from_millis(50)).await });
            runtime.shutdown_timeout(Duration::from_secs(1));
        }
        // Nothing produces events now; results Python never drained go.
        drop(self.shared.events.take());
    }
}

impl Drop for Core {
    fn drop(&mut self) {
        self.close();
    }
}

/// Pops the next ready request, waiting for one.
async fn next_request(shared: &Shared) -> Option<Request> {
    loop {
        let notified = shared.queue_notify.notified();
        if shared.closed.load(Ordering::SeqCst) {
            return None;
        }
        if let Some(request) = shared.queue.lock().pop() {
            return Some(request);
        }
        notified.await;
    }
}

/// Forms batches as `RolloutEngine._dispatch_batch` does.
async fn dispatch(shared: Arc<Shared>) {
    let schedule = shared.config.schedule.clone();
    let per_prompt = schedule.per_prompt;
    let limit = if per_prompt {
        schedule.max_batch.min(MAX_SAMPLING_BATCH)
    } else {
        schedule.max_batch
    };
    loop {
        shared.slots.acquire().await;
        let Some(first) = next_request(&shared).await else {
            return;
        };
        let deadline = tokio::time::Instant::now() + schedule.window;
        let mut batch_bytes = first.estimated_bytes;
        let mut requests = vec![first];
        let mut deferred = Vec::new();
        while requests.len() < limit
            && batch_bytes < schedule.max_batch_bytes
            && (!per_prompt || shared.slots.available() > 0)
        {
            let popped = shared.queue.lock().pop();
            let request = match popped {
                Some(request) => request,
                None => {
                    let notified = shared.queue_notify.notified();
                    if let Some(request) = shared.queue.lock().pop() {
                        request
                    } else if tokio::time::timeout_at(deadline, notified).await.is_err()
                        || shared.closed.load(Ordering::SeqCst)
                    {
                        break;
                    } else {
                        continue;
                    }
                }
            };
            let first = &requests[0];
            if request.cap == first.cap && request.compat == first.compat {
                if batch_bytes + request.estimated_bytes > schedule.max_batch_bytes {
                    deferred.push(request);
                    break;
                }
                batch_bytes += request.estimated_bytes;
                requests.push(request);
                if per_prompt && !shared.slots.try_acquire() {
                    // Only this task acquires: the slot checked above is free.
                    unreachable!("a free slot was taken");
                }
            } else {
                deferred.push(request);
            }
        }
        // Slots are held before withdrawn requests are filtered out, so a
        // release Python sends for a withdrawn request is never lost.
        let batch = BATCH_HOLDER + shared.batches.fetch_add(1, Ordering::SeqCst);
        if per_prompt {
            for request in &requests {
                shared.slots.hold(request.id);
            }
        } else {
            shared.slots.hold(batch);
        }
        let formed: Vec<u64> = requests.iter().map(|request| request.id).collect();
        let requests = {
            let mut queue = shared.queue.lock();
            for request in deferred {
                queue.defer(request);
            }
            queue.take(requests)
        };
        if !shared.queue.lock().is_empty() {
            shared.queue_notify.notify_one();
        }
        if per_prompt {
            for id in formed
                .iter()
                .filter(|id| !requests.iter().any(|request| request.id == **id))
            {
                shared.slots.release(*id);
            }
        }
        if requests.is_empty() {
            if !per_prompt {
                shared.slots.release(batch);
            }
            continue;
        }
        record_start(&shared, &requests);
        if shared.config.native.is_some() {
            tokio::spawn(submit(shared.clone(), batch, requests));
        } else {
            shared.events.emit(Event::Batch {
                batch,
                requests: requests.iter().map(|request| request.id).collect(),
            });
        }
    }
}

fn record_start(shared: &Shared, requests: &[Request]) {
    let now = Instant::now();
    let mut metrics = shared.metrics.lock();
    metrics.requests += 1;
    metrics.prompts += requests.len() as u64;
    let bytes: u64 = requests.iter().map(|request| request.estimated_bytes).sum();
    metrics.peak_batch_bytes_estimate = metrics.peak_batch_bytes_estimate.max(bytes);
    metrics.queue_seconds += requests
        .iter()
        .map(|request| {
            now.saturating_duration_since(request.queued_at)
                .as_secs_f64()
        })
        .sum::<f64>();
    metrics.inflight_requests += 1;
    metrics.inflight_prompts += requests.len() as u64;
    metrics.peak_inflight_prompts = metrics.peak_inflight_prompts.max(metrics.inflight_prompts);
}

/// Python finished a batch it sampled itself (callback mode).
pub fn finish_callback_batch(shared: &Shared, prompts: u64, seconds: f64) {
    let mut metrics = shared.metrics.lock();
    metrics.inflight_requests = metrics.inflight_requests.saturating_sub(1);
    metrics.inflight_prompts = metrics.inflight_prompts.saturating_sub(prompts);
    metrics.request_seconds += seconds;
}

fn encode(shared: &Shared, requests: &[Request], key: &str) -> Result<Bytes, Error> {
    let native = shared.native();
    let first = &requests[0];
    let (pin, latest_snapshot) = wire::header_policy(&native.policy, &first.pin);
    let groups: Vec<String> = requests
        .iter()
        .map(|request| request.kv_group.clone())
        .collect();
    // A pinned batch carries no retained KV, as the Python engine sends it
    // (retained KV is a segment-sampling mode, where only a request pinned to
    // a policy carries a pin). Its own pin decides, even when a fixed
    // checkpoint keeps the pin off the envelope.
    let retained = native
        .policy
        .retained_kv
        .as_ref()
        .filter(|_| first.pin.is_empty())
        .map(|kv| {
            (
                groups.as_slice(),
                wire::KvPolicy {
                    max_staleness: kv.max_staleness,
                    anchor_policy_id: &first.anchor,
                    refill_on_limit: kv.refill_on_limit,
                    previous_policy_id: &first.previous,
                },
            )
        });
    let header = wire::Header {
        idempotency_key: key,
        pinned_policy_id: pin,
        latest_snapshot,
        retained_kv: retained,
    };
    let rollouts: Vec<u64> = requests.iter().map(|request| request.rollout).collect();
    let body = shared
        .contexts
        .with(&rollouts, |contexts| {
            let prompts: Vec<wire::Prompt<'_>> = requests
                .iter()
                .zip(contexts)
                .map(|(request, ids)| wire::Prompt {
                    max_tokens: request.cap,
                    seed: request.seed,
                    ids,
                    routing_chunk: request.routing_chunk,
                    routing_key: &request.kv_group,
                })
                .collect();
            wire::encode_submission(&native.source, &native.template, &header, &prompts)
        })
        .ok_or_else(|| Error::invalid("a sampling request's rollout has no context"))?;
    if body.len() > shared.config.endpoint.max_message_bytes {
        return Err(Error::invalid(
            "Sampling submission exceeds the message limit; reduce the batch size",
        ));
    }
    Ok(body)
}

/// Submits a batch, retrying the same envelope, and hands its handles to the
/// collector.
async fn submit(shared: Arc<Shared>, batch: u64, requests: Vec<Request>) {
    let started = Instant::now();
    let native = shared.native();
    let deadline = started + native.sample_timeout;
    let key = uuid::Uuid::new_v4().to_string();
    let latest_snapshot = wire::header_policy(&native.policy, &requests[0].pin).1;
    let outcome = async {
        let body = encode(&shared, &requests, &key)?;
        let endpoint = &shared.config.endpoint;
        let mut delay = Duration::from_millis(500);
        loop {
            if deadline.saturating_duration_since(Instant::now()).is_zero() {
                return Err(Error::timeout("Sampling submission timed out"));
            }
            // A call slot first, so the call never queues inside the channel;
            // the attempt's deadline starts once it has one.
            let waited = Instant::now();
            let slot = shared.submissions.acquire().await;
            shared.metrics.lock().submit_wait_seconds += waited.elapsed().as_secs_f64();
            let remaining = deadline.saturating_duration_since(Instant::now());
            if remaining.is_zero() {
                return Err(Error::timeout("Sampling submission timed out"));
            }
            let connection = shared.submissions.connection(slot.index);
            let channel = connection.channel(endpoint)?;
            let mut grpc = transport::grpc(channel, endpoint, true);
            let timeout = remaining.min(SUBMIT_ATTEMPT_TIMEOUT);
            // A latest-snapshot request is sent only over a connection whose
            // server advertises it: an older replica would ignore the field
            // and sample ordered.
            let outcome =
                if latest_snapshot && !connection.latest_snapshot_capable.load(Ordering::SeqCst) {
                    let asked =
                        tokio::time::timeout(timeout, capabilities(&mut grpc, endpoint, timeout))
                            .await
                            .unwrap_or_else(|_| {
                                Err(tonic::Status::deadline_exceeded(
                                    "Capability query timed out",
                                ))
                            });
                    match asked {
                        Ok(features) => {
                            if !features.iter().any(|f| f == "sampling_latest_snapshot_v1") {
                                return Err(Error::river(
                                    "Server requires sampling_latest_snapshot_v1",
                                ));
                            }
                            connection
                                .latest_snapshot_capable
                                .store(true, Ordering::SeqCst);
                            continue;
                        }
                        Err(status) => Err(status),
                    }
                } else {
                    shared.metrics.lock().submit_attempts += 1;
                    let attempt = async {
                        grpc.ready()
                            .await
                            .map_err(|error| tonic::Status::unavailable(error.to_string()))?;
                        let request = transport::request(endpoint, body.clone(), Some(timeout));
                        let path = http::uri::PathAndQuery::from_static(transport::SUBMIT_PATH);
                        let reply = grpc.unary(request, path, RawCodec).await?;
                        submit::acknowledgement(reply.into_inner())
                    };
                    tokio::time::timeout(timeout, attempt)
                        .await
                        .unwrap_or_else(|_| {
                            Err(tonic::Status::deadline_exceeded("Submission timed out"))
                        })
                };
            drop(slot);
            match outcome {
                Ok(ids) => {
                    let unique: std::collections::HashSet<&String> = ids.iter().collect();
                    if ids.len() != requests.len()
                        || unique.len() != ids.len()
                        || ids.iter().any(String::is_empty)
                    {
                        return Err(Error::river("Invalid sampling batch acknowledgement"));
                    }
                    return Ok(ids);
                }
                Err(status) => {
                    {
                        let mut metrics = shared.metrics.lock();
                        match status.code() {
                            tonic::Code::DeadlineExceeded => metrics.submit_attempt_timeouts += 1,
                            tonic::Code::DataLoss => metrics.undecodable_acknowledgements += 1,
                            _ => {}
                        }
                    }
                    let error = Error::from_status(&status, "Submitting independent samples");
                    if !endpoint.enable_retries || !transport::retry_submission(status.code()) {
                        return Err(error);
                    }
                    let wait = delay.min(deadline.saturating_duration_since(Instant::now()));
                    tokio::time::sleep(wait).await;
                    delay = (delay * 2).min(Duration::from_secs(5));
                }
            }
        }
    }
    .await;
    {
        let mut metrics = shared.metrics.lock();
        metrics.submitted_requests += 1;
        metrics.submit_seconds += started.elapsed().as_secs_f64();
    }
    match outcome {
        Ok(ids) => {
            let Some(collector) = shared.collector() else {
                return;
            };
            let handles = ids
                .into_iter()
                .zip(requests.iter().map(|request| request.id))
                .collect();
            collector.register(batch, handles, deadline);
        }
        Err(error) => {
            {
                let mut metrics = shared.metrics.lock();
                metrics.inflight_requests = metrics.inflight_requests.saturating_sub(1);
                metrics.inflight_prompts = metrics
                    .inflight_prompts
                    .saturating_sub(requests.len() as u64);
                metrics.request_seconds += started.elapsed().as_secs_f64();
            }
            shared
                .events
                .emit_all(requests.iter().map(|request| Event::Failed {
                    request: request.id,
                    handle: None,
                    error: error.clone(),
                }));
        }
    }
}

/// The server's advertised features, asked over the submission connection.
async fn capabilities(
    grpc: &mut tonic::client::Grpc<tonic::transport::Channel>,
    endpoint: &crate::rollout::config::Endpoint,
    timeout: Duration,
) -> Result<Vec<String>, tonic::Status> {
    grpc.ready()
        .await
        .map_err(|error| tonic::Status::unavailable(error.to_string()))?;
    let request = transport::request(endpoint, Bytes::new(), Some(timeout));
    let path = http::uri::PathAndQuery::from_static(transport::CAPABILITIES_PATH);
    let response = grpc
        .unary(
            request,
            path,
            ProstCodec::<pb::GetServerCapabilitiesResponse>::default(),
        )
        .await?;
    Ok(response.into_inner().features)
}
