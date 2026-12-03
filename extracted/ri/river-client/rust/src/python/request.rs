//! `river_client._ext.request`: `RequestBatch`, `Uploader` and `Upload`,
//! backward request bodies built and uploaded off the GIL. The contract with
//! `river_client.rl._native` and `river_client._native_request` is the
//! module's `PROTOCOL`; bump it with any change to the tuples below.

use std::fs::File;
use std::os::fd::FromRawFd;
use std::path::PathBuf;
use std::sync::{Arc, OnceLock};
use std::time::Duration;

use pyo3::exceptions::{PyException, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyString, PyTuple};
use tokio::runtime::Runtime;
use tokio::sync::{Semaphore, watch};

use crate::request::Error;
use crate::request::body::{Batch, Body, Envelope};
use crate::request::datum::{Column, Custom, Datum, FileRef, Generated, Source, Span, SpanDatum};
use crate::request::upload::{Endpoint, Plan, Uploader as RustUploader};

/// Datums `RequestBatch.encode` builds at once, across callers.
const ENCODE_THREADS: usize = 8;

pyo3::create_exception!(
    river_client._ext.request,
    BuildError,
    PyException,
    "Reading or encoding datums failed; build them in Python instead."
);
pyo3::create_exception!(
    river_client._ext.request,
    UploadError,
    PyException,
    "An upload call failed: args are (message, status code name, details)."
);

fn runtime() -> &'static Runtime {
    static RUNTIME: OnceLock<Runtime> = OnceLock::new();
    RUNTIME.get_or_init(|| {
        tokio::runtime::Builder::new_multi_thread()
            .worker_threads(4)
            .max_blocking_threads(64)
            .thread_name("river-request")
            .enable_all()
            .build()
            .expect("the data plane runtime starts")
    })
}

fn to_py(error: Error) -> PyErr {
    match error {
        Error::Invalid(message) => PyValueError::new_err(message),
        Error::Build(message) => BuildError::new_err(message),
        Error::Connection {
            code,
            details,
            context,
        } => UploadError::new_err((format!("{context} failed"), code, details)),
    }
}

/// `(file index, offset, bytes)` into `files`, or `bytes` held in memory.
fn source(value: &Bound<'_, PyAny>, files: &[FileRef]) -> PyResult<Source> {
    if let Ok(bytes) = value.cast::<PyBytes>() {
        return Ok(Source::Memory(Arc::from(bytes.as_bytes())));
    }
    let (file, offset, len): (usize, u64, usize) = value.extract()?;
    let file = files
        .get(file)
        .ok_or_else(|| PyValueError::new_err("array source names no file"))?
        .clone();
    Ok(Source::File { file, offset, len })
}

fn optional_source(value: &Bound<'_, PyAny>, files: &[FileRef]) -> PyResult<Option<Source>> {
    if value.is_none() {
        Ok(None)
    } else {
        source(value, files).map(Some)
    }
}

/// `(length, [token sources], None | (keep, logprobs, masses, topk ids,
/// topk logprobs))`.
fn span(value: &Bound<'_, PyAny>, files: &[FileRef]) -> PyResult<Span> {
    let tuple = value.cast::<PyTuple>()?;
    let len: usize = tuple.get_item(0)?.extract()?;
    let tokens = tuple
        .get_item(1)?
        .try_iter()?
        .map(|item| source(&item?, files))
        .collect::<PyResult<Vec<_>>>()?;
    let generated = tuple.get_item(2)?;
    let generated = if generated.is_none() {
        None
    } else {
        let generated = generated.cast::<PyTuple>()?;
        let ids = optional_source(&generated.get_item(3)?, files)?;
        let logprobs = optional_source(&generated.get_item(4)?, files)?;
        Some(Generated {
            keep: generated.get_item(0)?.extract()?,
            logprobs: source(&generated.get_item(1)?, files)?,
            masses: optional_source(&generated.get_item(2)?, files)?,
            topk: match (ids, logprobs) {
                (Some(ids), Some(logprobs)) => Some((ids, logprobs)),
                (None, None) => None,
                _ => {
                    return Err(PyValueError::new_err(
                        "top-k IDs and logprobs must be supplied together",
                    ));
                }
            },
        })
    };
    Ok(Span {
        len,
        tokens,
        generated,
    })
}

/// `("encoded", payload, payload without routing | None)`, or
/// `(advantage, denominator, routing handle bytes | None, masses, loss_mask,
/// top-K width | None, [spans], None | (custom columns, graph))`.
fn datum(value: &Bound<'_, PyAny>, files: &[FileRef]) -> PyResult<Datum> {
    let tuple = value.cast::<PyTuple>()?;
    let first = tuple.get_item(0)?;
    if first.is_instance_of::<PyString>() {
        if first.extract::<String>()? != "encoded" {
            return Err(PyValueError::new_err("unknown datum kind"));
        }
        return Ok(Datum::Encoded {
            payload: source(&tuple.get_item(1)?, files)?,
            without_routing: optional_source(&tuple.get_item(2)?, files)?,
        });
    }
    let handle = tuple.get_item(2)?;
    let custom = tuple.get_item(7)?;
    let custom = if custom.is_none() {
        None
    } else {
        let (names, graph): (Vec<String>, Vec<u8>) = custom.extract()?;
        let columns = names
            .iter()
            .map(|name| match name.as_str() {
                "targets" => Ok(Column::Targets),
                "old_logprobs" => Ok(Column::OldLogprobs),
                "advantages" => Ok(Column::Advantages),
                "mask" => Ok(Column::Mask),
                other => Err(PyValueError::new_err(format!(
                    "{other} is not a default RL custom-loss input"
                ))),
            })
            .collect::<PyResult<Vec<_>>>()?;
        Some(Custom {
            columns,
            graph: Arc::from(graph),
        })
    };
    Ok(Datum::Spans(SpanDatum {
        advantage: tuple.get_item(0)?.extract()?,
        denominator: tuple.get_item(1)?.extract()?,
        routing_handle: if handle.is_none() {
            None
        } else {
            Some(Arc::from(handle.cast::<PyBytes>()?.as_bytes()))
        },
        masses: tuple.get_item(3)?.extract()?,
        loss_mask: tuple.get_item(4)?.extract()?,
        topk: tuple.get_item(5)?.extract()?,
        spans: tuple
            .get_item(6)?
            .try_iter()?
            .map(|item| span(&item?, files))
            .collect::<PyResult<Vec<_>>>()?,
        custom,
    }))
}

/// A request's datums, described without their arrays.
#[pyclass(module = "river_client._ext.request", frozen)]
struct RequestBatch {
    batch: Batch,
}

#[pymethods]
impl RequestBatch {
    /// `files` are, per file, a path (opened only while a datum reading it
    /// is encoded) or a descriptor this batch takes ownership of (it closes
    /// it); `datums` are the tuples `datum` reads.
    #[new]
    fn new(files: &Bound<'_, PyAny>, datums: &Bound<'_, PyAny>) -> PyResult<Self> {
        let mut owned = Vec::new();
        let mut paths = Vec::new();
        for file in files.try_iter()? {
            let file = file?;
            if let Ok(fd) = file.extract::<i32>() {
                // SAFETY: the caller passes descriptors it duplicated for us
                // and never uses again; each is owned exactly once from here.
                let file = FileRef::Open(Arc::new(unsafe { File::from_raw_fd(fd) }));
                owned.push(file.clone());
                paths.push(file);
            } else {
                let path: PathBuf = file.extract()?;
                paths.push(FileRef::Path(Arc::from(path.as_path())));
            }
        }
        let datums = datums
            .try_iter()?
            .map(|item| datum(&item?, &paths))
            .collect::<PyResult<Vec<_>>>()?;
        drop(owned);
        Ok(RequestBatch {
            batch: Batch::new(datums, true).map_err(to_py)?,
        })
    }

    fn __len__(&self) -> usize {
        self.batch.len()
    }

    /// Each datum's `ForwardBackwardInput.data` entry size, in bytes.
    fn field_sizes(&self) -> Vec<usize> {
        self.batch.field_sizes()
    }

    /// Per datum: "spans" (built here from its spans) or "encoded" (a
    /// payload Python encoded).
    fn kinds(&self) -> Vec<&'static str> {
        (0..self.batch.len())
            .map(|index| match self.batch.datum(index) {
                Datum::Spans(_) => "spans",
                Datum::Encoded { .. } => "encoded",
            })
            .collect()
    }

    fn slice(&self, start: usize, stop: usize) -> PyResult<Self> {
        Ok(RequestBatch {
            batch: self.batch.slice(start, stop).map_err(to_py)?,
        })
    }

    fn without_routing(&self) -> Self {
        RequestBatch {
            batch: self.batch.without_routing(),
        }
    }

    /// The serialized request: `head` (fields before the input), the
    /// input's tag and length, the datums, `input` (the input's other
    /// fields) and `tail` (the request's later fields). Built without the
    /// GIL, `ENCODE_THREADS` datums at a time.
    fn encode<'py>(
        &self,
        py: Python<'py>,
        head: &[u8],
        input: &[u8],
        tail: &[u8],
    ) -> PyResult<Bound<'py, PyBytes>> {
        static THREADS: OnceLock<Arc<Semaphore>> = OnceLock::new();
        let threads = THREADS
            .get_or_init(|| Arc::new(Semaphore::new(ENCODE_THREADS)))
            .clone();
        let body = body(self, head, input, tail);
        let encoded = py
            .detach(|| runtime().block_on(body.encode(ENCODE_THREADS, threads)))
            .map_err(to_py)?;
        Ok(PyBytes::new(py, &encoded))
    }
}

fn body(batch: &RequestBatch, head: &[u8], input: &[u8], tail: &[u8]) -> Arc<Body> {
    Arc::new(Body {
        batch: batch.batch.clone(),
        envelope: Envelope {
            head: head.to_vec().into(),
            input: input.to_vec().into(),
            tail: tail.to_vec().into(),
        },
    })
}

/// Builds request bodies and uploads them, on the data plane's runtime.
#[pyclass(module = "river_client._ext.request", frozen)]
struct Uploader {
    uploader: Arc<RustUploader>,
}

#[pymethods]
impl Uploader {
    /// `threads` datums encode at once across uploads, each upload
    /// `window` ahead of what it sends; `budget_bytes` caps chunk buffers.
    #[new]
    #[pyo3(signature = (host, port, tls, gzip=false, threads=8, window=2, budget_bytes=2 << 30))]
    fn new(
        host: String,
        port: u16,
        tls: bool,
        gzip: bool,
        threads: usize,
        window: usize,
        budget_bytes: usize,
    ) -> Self {
        Uploader {
            uploader: Arc::new(RustUploader::new(
                Endpoint {
                    host,
                    port,
                    tls,
                    gzip,
                },
                threads,
                window,
                budget_bytes,
            )),
        }
    }

    /// Starts uploading the body to session `upload_id`; see `Upload`.
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature = (batch, head, input, tail, *, total_size, upload_id, chunk_bytes, chunk_count, parallelism, retries, timeout, metadata))]
    fn upload(
        &self,
        batch: &RequestBatch,
        head: &[u8],
        input: &[u8],
        tail: &[u8],
        total_size: usize,
        upload_id: String,
        chunk_bytes: usize,
        chunk_count: usize,
        parallelism: usize,
        retries: usize,
        timeout: f64,
        metadata: Vec<(String, String)>,
    ) -> Upload {
        let body = body(batch, head, input, tail);
        let plan = Plan {
            total_size,
            upload_id,
            chunk_bytes,
            chunk_count,
            parallelism,
            retries: retries.max(1),
            timeout: Duration::from_secs_f64(timeout),
            metadata,
        };
        let (sender, receiver) = watch::channel(None);
        let upload = self.uploader.clone().upload(body, plan);
        // A panic drops `sender`, which `wait` reports as a build failure.
        let handle = runtime().spawn(async move {
            let _ = sender.send(Some(upload.await));
        });
        Upload {
            result: receiver,
            handle,
        }
    }

    /// Seconds before an upload retries a failed chunk; grows per attempt.
    #[getter]
    fn retry_pause(&self) -> f64 {
        self.uploader.retry_pause.as_secs_f64()
    }
}

/// An upload in flight. Dropping it stops it.
#[pyclass(module = "river_client._ext.request", frozen)]
struct Upload {
    result: watch::Receiver<Option<Result<(), Error>>>,
    handle: tokio::task::JoinHandle<()>,
}

#[pymethods]
impl Upload {
    fn done(&self) -> bool {
        self.result.borrow().is_some()
    }

    /// Waits up to `timeout` seconds (None: until it ends) without the
    /// GIL. True once every chunk is acknowledged; False on timeout.
    /// Raises the upload's failure.
    #[pyo3(signature = (timeout=None))]
    fn wait(&self, py: Python<'_>, timeout: Option<f64>) -> PyResult<bool> {
        let mut result = self.result.clone();
        let outcome = py.detach(|| {
            runtime().block_on(async {
                let ready = result.wait_for(Option::is_some);
                match timeout {
                    None => ready.await.ok().map(|value| value.clone()),
                    Some(seconds) => {
                        match tokio::time::timeout(Duration::from_secs_f64(seconds), ready).await {
                            Ok(value) => value.ok().map(|value| value.clone()),
                            Err(_) => Some(None),
                        }
                    }
                }
            })
        });
        match outcome {
            Some(Some(Ok(()))) => Ok(true),
            Some(Some(Err(error))) => Err(to_py(error)),
            Some(None) => Ok(false),
            None => Err(BuildError::new_err("upload stopped without a result")),
        }
    }

    fn cancel(&self) {
        self.handle.abort();
    }
}

impl Drop for Upload {
    fn drop(&mut self) {
        self.handle.abort();
    }
}

pub fn register(module: &Bound<'_, PyModule>) -> PyResult<()> {
    let py = module.py();
    module.add("BuildError", py.get_type::<BuildError>())?;
    module.add("UploadError", py.get_type::<UploadError>())?;
    module.add_class::<RequestBatch>()?;
    module.add_class::<Uploader>()?;
    module.add_class::<Upload>()?;
    Ok(())
}
