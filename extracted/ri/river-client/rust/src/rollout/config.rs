//! Engine configuration the Python engine hands the core at start.

use std::time::Duration;

/// Where a submission samples from: the oneof `source` of
/// `SubmitSamplingBatchRequest`.
#[derive(Clone, Debug, PartialEq)]
pub enum Source {
    /// `training`: a training model's live weights.
    Training {
        model_id: String,
        metrics_type: String,
    },
    /// `base`: a base model without adapters.
    Base {
        base_model: String,
        metrics_type: String,
    },
    /// `checkpoint`: saved weights.
    Checkpoint {
        checkpoint_path: String,
        base_model: String,
        metrics_type: String,
    },
}

impl Source {
    /// The `model_id` a retrieval or subscription names as a liveness hint.
    pub fn model_id(&self) -> Option<&str> {
        match self {
            Source::Training { model_id, .. } => Some(model_id),
            _ => None,
        }
    }
}

/// Fields every prompt of the run shares (`InferencePrompt`).
#[derive(Clone, Debug, PartialEq)]
pub struct Template {
    pub temperature: f64,
    pub top_p: f64,
    pub top_k: i64,
    pub stop: Vec<String>,
    /// Top-K width; set only when positive, as the Python client does.
    pub logprobs: Option<i64>,
    pub return_expert_routing: bool,
    pub return_sampling_log_mass: bool,
}

/// How the run picks and keeps policies (envelope fields 5 to 8).
#[derive(Clone, Debug, PartialEq)]
pub struct Policy {
    /// Send a batch's pin (a live model). A sampler bound to a fixed
    /// checkpoint ignores pins, so its batches never carry one.
    pub pins: bool,
    /// `policy_selection=latest_snapshot` for batches without a pin.
    pub latest_snapshot: bool,
    /// Bounded retained KV: `retained_kv_groups` and `kv_cache_policy`.
    pub retained_kv: Option<RetainedKv>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct RetainedKv {
    pub max_staleness: u32,
    pub refill_on_limit: bool,
}

/// `rl.Schedule`'s admission and batching limits.
#[derive(Clone, Debug)]
pub struct Schedule {
    pub max_batch: usize,
    pub window: Duration,
    pub max_batch_bytes: u64,
    /// `max_sample_requests`: prompts, or batches, outstanding at once.
    pub slots: usize,
    /// One slot per prompt (independent samples) rather than per batch.
    pub per_prompt: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Delivery {
    Poll,
    Push,
}

/// `TransportOptions` and the collector settings the engine derives.
#[derive(Clone, Debug)]
pub struct Transport {
    pub delivery: Delivery,
    pub max_poll_rpcs: usize,
    pub stream_window_bytes: u32,
    pub result_credit_bytes: u64,
    pub subscriptions: usize,
    pub poll_interval: Duration,
    /// A subscription silent this long (plus an announced result's transfer
    /// time) is reopened.
    pub silence: Duration,
}

/// Where and how to reach the River API.
#[derive(Clone, Debug)]
pub struct Endpoint {
    pub host: String,
    pub port: u16,
    pub tls: bool,
    pub metadata: Vec<(String, String)>,
    /// `Client(compression="gzip")`: compress requests (not subscriptions).
    pub gzip: bool,
    pub max_message_bytes: usize,
    pub enable_retries: bool,
}

/// Everything the core needs; built once per engine run.
#[derive(Clone, Debug)]
pub struct Config {
    pub endpoint: Endpoint,
    /// None when batches go back to Python's sampler (callback mode).
    pub native: Option<Native>,
    pub schedule: Schedule,
    pub threads: usize,
}

#[derive(Clone, Debug)]
pub struct Native {
    pub source: Source,
    pub template: Template,
    pub policy: Policy,
    pub transport: Transport,
    pub sample_timeout: Duration,
}
