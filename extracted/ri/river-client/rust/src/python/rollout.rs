//! `river_client._ext.rollout`: Python bindings for the Rust rollout core.
//! river-client's `rl/_rust.py` is the only caller; its contract is the
//! module's `PROTOCOL`.

use std::os::fd::BorrowedFd;
use std::os::unix::net::UnixStream;
use std::time::{Duration, Instant};

use pyo3::buffer::PyBuffer;
use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict, PyList, PyTuple};

use crate::rollout::config::{
    Config, Delivery, Endpoint, Native, Policy, RetainedKv, Schedule, Source, Template, Transport,
};
use crate::rollout::core;
use crate::rollout::state::{Event, Request};
use crate::rollout::transport::{Error, ErrorKind};

fn invalid(error: Error) -> PyErr {
    PyValueError::new_err(error.message)
}

fn item<'py, T: FromPyObjectOwned<'py>>(dict: &Bound<'py, PyDict>, key: &str) -> PyResult<T> {
    dict.get_item(key)?
        .ok_or_else(|| PyValueError::new_err(format!("core config lacks {key}")))?
        .extract()
        .map_err(Into::into)
}

fn optional<'py, T: FromPyObjectOwned<'py>>(
    dict: &Bound<'py, PyDict>,
    key: &str,
) -> PyResult<Option<T>> {
    match dict.get_item(key)? {
        Some(value) if !value.is_none() => Ok(Some(value.extract().map_err(Into::into)?)),
        _ => Ok(None),
    }
}

fn source(dict: &Bound<'_, PyDict>) -> PyResult<Source> {
    let kind: String = item(dict, "kind")?;
    let metrics_type: String = item(dict, "metrics_type")?;
    Ok(match kind.as_str() {
        "training" => Source::Training {
            model_id: item(dict, "model_id")?,
            metrics_type,
        },
        "base" => Source::Base {
            base_model: item(dict, "base_model")?,
            metrics_type,
        },
        "checkpoint" => Source::Checkpoint {
            checkpoint_path: item(dict, "checkpoint_path")?,
            base_model: item(dict, "base_model")?,
            metrics_type,
        },
        other => {
            return Err(PyValueError::new_err(format!(
                "unknown sampling source {other}"
            )));
        }
    })
}

fn config(dict: &Bound<'_, PyDict>) -> PyResult<Config> {
    let endpoint: Bound<'_, PyDict> = item(dict, "endpoint")?;
    let schedule: Bound<'_, PyDict> = item(dict, "schedule")?;
    let native = match optional::<Bound<'_, PyDict>>(dict, "native")? {
        None => None,
        Some(native) => {
            let template: Bound<'_, PyDict> = item(&native, "template")?;
            let policy: Bound<'_, PyDict> = item(&native, "policy")?;
            let transport: Bound<'_, PyDict> = item(&native, "transport")?;
            let retained_kv = optional::<Bound<'_, PyDict>>(&policy, "retained_kv")?
                .map(|kv| -> PyResult<RetainedKv> {
                    Ok(RetainedKv {
                        max_staleness: item(&kv, "max_staleness")?,
                        refill_on_limit: item(&kv, "refill_on_limit")?,
                    })
                })
                .transpose()?;
            let delivery: String = item(&transport, "delivery")?;
            Some(Native {
                source: source(&item(&native, "source")?)?,
                template: Template {
                    temperature: item(&template, "temperature")?,
                    top_p: item(&template, "top_p")?,
                    top_k: item(&template, "top_k")?,
                    stop: item(&template, "stop")?,
                    logprobs: optional(&template, "logprobs")?,
                    return_expert_routing: item(&template, "return_expert_routing")?,
                    return_sampling_log_mass: item(&template, "return_sampling_log_mass")?,
                },
                policy: Policy {
                    pins: item(&policy, "pins")?,
                    latest_snapshot: item(&policy, "latest_snapshot")?,
                    retained_kv,
                },
                transport: Transport {
                    delivery: match delivery.as_str() {
                        "poll" => Delivery::Poll,
                        "push" => Delivery::Push,
                        other => {
                            return Err(PyValueError::new_err(format!("unknown delivery {other}")));
                        }
                    },
                    max_poll_rpcs: item(&transport, "max_poll_rpcs")?,
                    stream_window_bytes: item(&transport, "stream_window_bytes")?,
                    result_credit_bytes: item(&transport, "result_credit_bytes")?,
                    subscriptions: item(&transport, "subscriptions")?,
                    poll_interval: Duration::from_secs_f64(item(&transport, "poll_interval")?),
                    silence: Duration::from_secs_f64(item(&transport, "silence")?),
                },
                sample_timeout: Duration::from_secs_f64(item(&native, "sample_timeout")?),
            })
        }
    };
    Ok(Config {
        endpoint: Endpoint {
            host: item(&endpoint, "host")?,
            port: item(&endpoint, "port")?,
            tls: item(&endpoint, "tls")?,
            metadata: item(&endpoint, "metadata")?,
            gzip: item(&endpoint, "gzip")?,
            max_message_bytes: item(&endpoint, "max_message_bytes")?,
            enable_retries: item(&endpoint, "enable_retries")?,
        },
        native,
        schedule: Schedule {
            max_batch: item(&schedule, "max_batch")?,
            window: Duration::from_secs_f64(item(&schedule, "window")?),
            max_batch_bytes: item(&schedule, "max_batch_bytes")?,
            slots: item(&schedule, "slots")?,
            per_prompt: item(&schedule, "per_prompt")?,
        },
        threads: item(dict, "threads")?,
    })
}

type Queued = (
    u64,
    u64,
    i64,
    f64,
    u64,
    i64,
    u64,
    i64,
    (String, String, String, String, String),
    Option<i64>,
);

fn kind_name(kind: ErrorKind) -> &'static str {
    match kind {
        ErrorKind::Connection => "connection",
        ErrorKind::Timeout => "timeout",
        ErrorKind::River => "river",
        ErrorKind::Invalid => "invalid",
    }
}

/// The sampling runtime of one engine run.
#[pyclass(module = "river_client._ext.rollout")]
struct Core {
    core: core::Core,
}

#[pymethods]
impl Core {
    /// Starts the runtime. `waker_fd` is a socket the core writes a byte to
    /// whenever events wait; the core keeps its own duplicate.
    #[new]
    fn new(config_dict: &Bound<'_, PyDict>, waker_fd: i32) -> PyResult<Self> {
        let config = config(config_dict)?;
        // SAFETY: the caller owns `waker_fd` and keeps it open for this call;
        // the core holds its own duplicate from here on.
        let owned = unsafe { BorrowedFd::borrow_raw(waker_fd) }
            .try_clone_to_owned()
            .map_err(|error| PyRuntimeError::new_err(format!("waker fd: {error}")))?;
        let core = core::Core::start(config, UnixStream::from(owned)).map_err(invalid)?;
        Ok(Self { core })
    }

    /// Queues requests, each
    /// `(id, rollout, group_priority, length_priority, counter, cap,
    /// estimated_bytes, seed, (compat, kv_group, pin, anchor, previous),
    /// routing_start)`. `routing_start` is None for a whole-sequence routing
    /// capture, -1 for a chunk without a start, else the chunk's start.
    fn enqueue_many(&self, requests: Vec<Queued>) {
        let now = Instant::now();
        self.core.enqueue_all(requests.into_iter().map(
            |(
                id,
                rollout,
                group_priority,
                length_priority,
                counter,
                cap,
                estimated_bytes,
                seed,
                policy,
                routing_start,
            )| {
                let (compat, kv_group, pin, anchor, previous) = policy;
                Request {
                    id,
                    rollout,
                    group_priority,
                    length_priority,
                    counter,
                    cap,
                    compat,
                    estimated_bytes,
                    seed,
                    kv_group,
                    pin,
                    anchor,
                    previous,
                    routing_chunk: routing_start.map(|start| (start >= 0).then_some(start)),
                    queued_at: now,
                }
            },
        ));
    }

    /// Appends int32 token arrays to a rollout's context; `reset` starts it
    /// over.
    fn extend(
        &self,
        py: Python<'_>,
        rollout: u64,
        reset: bool,
        chunks: &Bound<'_, PyList>,
    ) -> PyResult<()> {
        let mut buffers = Vec::with_capacity(chunks.len());
        for chunk in chunks.iter() {
            let buffer = PyBuffer::<i32>::get(&chunk)?;
            if !buffer.is_c_contiguous() || buffer.dimensions() != 1 {
                return Err(PyValueError::new_err(
                    "token chunks must be 1-D contiguous int32 arrays",
                ));
            }
            buffers.push(buffer);
        }
        let slices: Vec<&[i32]> = buffers
            .iter()
            .map(|buffer| {
                // SAFETY: a contiguous 1-D int32 buffer of item_count items;
                // the buffers stay acquired, and readonly, until we return.
                unsafe {
                    std::slice::from_raw_parts(buffer.buf_ptr().cast::<i32>(), buffer.item_count())
                }
            })
            .collect();
        py.detach(|| self.core.extend(rollout, reset, &slices));
        drop(slices);
        drop(buffers);
        Ok(())
    }

    fn forget(&self, rollout: u64) {
        self.core.forget(rollout);
    }

    /// Removes a request not yet submitted; False once it was.
    fn withdraw(&self, id: u64) -> bool {
        self.core.withdraw(id)
    }

    /// Releases the admission slot a request or a batch holds.
    fn release(&self, holder: u64) {
        self.core.release(holder);
    }

    /// Python finished sampling a batch the core handed it.
    fn finish_batch(&self, prompts: u64, seconds: f64) {
        core::finish_callback_batch(&self.core.shared, prompts, seconds);
    }

    /// Fails every outstanding handle, as a lost session does.
    #[pyo3(signature = (message, status=None))]
    fn fail_all(&self, message: String, status: Option<String>) {
        self.core.fail_all(&Error {
            kind: ErrorKind::Connection,
            message,
            status,
            details: None,
        });
    }

    /// Every waiting event, as tuples:
    /// `("result", request, handle, inference_bytes)`,
    /// `("failed", request, handle, kind, message, status, details)` or
    /// `("batch", batch, [request, ...])`.
    fn drain<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyList>> {
        let events = self.core.drain();
        let list = PyList::empty(py);
        for event in events {
            let tuple = match event {
                Event::Result {
                    request,
                    handle,
                    inference,
                    ..
                } => PyTuple::new(
                    py,
                    [
                        "result".into_pyobject(py)?.into_any(),
                        request.into_pyobject(py)?.into_any(),
                        handle.into_pyobject(py)?.into_any(),
                        PyBytes::new(py, &inference).into_any(),
                    ],
                )?,
                Event::Failed {
                    request,
                    handle,
                    error,
                } => PyTuple::new(
                    py,
                    [
                        "failed".into_pyobject(py)?.into_any(),
                        request.into_pyobject(py)?.into_any(),
                        handle.into_pyobject(py)?.into_any(),
                        kind_name(error.kind).into_pyobject(py)?.into_any(),
                        error.message.into_pyobject(py)?.into_any(),
                        error.status.into_pyobject(py)?.into_any(),
                        error.details.into_pyobject(py)?.into_any(),
                    ],
                )?,
                Event::Batch { batch, requests } => PyTuple::new(
                    py,
                    [
                        "batch".into_pyobject(py)?.into_any(),
                        batch.into_pyobject(py)?.into_any(),
                        requests.into_pyobject(py)?.into_any(),
                    ],
                )?,
            };
            list.append(tuple)?;
        }
        Ok(list)
    }

    /// Sampling counters and the number of ready requests.
    fn metrics<'py>(&self, py: Python<'py>) -> PyResult<(Bound<'py, PyDict>, usize)> {
        let (metrics, ready) = self.core.metrics();
        let dict = PyDict::new(py);
        for (key, value) in metrics.items() {
            if value.fract() == 0.0 && !key.ends_with("seconds") {
                dict.set_item(key, value as u64)?;
            } else {
                dict.set_item(key, value)?;
            }
        }
        Ok((dict, ready))
    }

    fn close(&mut self, py: Python<'_>) {
        py.detach(|| self.core.close());
    }
}

/// Adds the rollout core's classes to `river_client._ext.rollout`.
pub fn register(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<Core>()?;
    Ok(())
}
