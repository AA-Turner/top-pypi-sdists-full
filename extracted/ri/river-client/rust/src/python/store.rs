//! `river_client._ext.store.Store`: the storage version 8 checkpoint store
//! (`crate::records::v8`), wrapped by `river_client.rl.store`.
//!
//! References cross this boundary as little-endian int64 bytes, three per
//! reference (file index, offset, length), which Python views as an (n, 3)
//! array without copying. Every call that touches files releases the GIL.

use std::collections::HashSet;
use std::path::PathBuf;

use pyo3::buffer::PyBuffer;
use pyo3::exceptions::{PyOSError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict, PyList};

use crate::records::Error;
use crate::records::v8::{Digest, NewHead, Phase, Ref, Store, digest_from_hex, digest_hex};

fn digests(hexes: &[String]) -> PyResult<Vec<Digest>> {
    hexes
        .iter()
        .map(|h| digest_from_hex(h).map_err(py_error))
        .collect()
}

fn py_error(error: Error) -> PyErr {
    match error {
        Error::Io(error) => PyOSError::new_err(error.to_string()),
        Error::Invalid(message) | Error::Unsupported(message) => PyValueError::new_err(message),
    }
}

fn refs_bytes(refs: &[Ref]) -> Vec<u8> {
    let mut out = Vec::with_capacity(refs.len() * 24);
    for &(file, offset, len) in refs {
        out.extend_from_slice(&(file as i64).to_le_bytes());
        out.extend_from_slice(&(offset as i64).to_le_bytes());
        out.extend_from_slice(&(len as i64).to_le_bytes());
    }
    out
}

fn parse_refs(bytes: &[u8]) -> PyResult<Vec<Ref>> {
    if !bytes.len().is_multiple_of(24) {
        return Err(PyValueError::new_err("references must be int64 (n, 3)"));
    }
    bytes
        .chunks_exact(24)
        .map(|row| {
            let field = |i: usize| i64::from_le_bytes(row[i * 8..i * 8 + 8].try_into().unwrap());
            let (file, offset, len) = (field(0), field(1), field(2));
            if file < 0 || file > u32::MAX as i64 || offset < 0 || len < 0 {
                return Err(PyValueError::new_err("invalid checkpoint reference"));
            }
            Ok((file as u32, offset as u64, len as u64))
        })
        .collect()
}

fn u64_bytes(values: &[u64]) -> Vec<u8> {
    values
        .iter()
        .flat_map(|v| (*v as i64).to_le_bytes())
        .collect()
}

#[pyclass(name = "Store", module = "river_client._ext.store", frozen)]
pub struct PyStore {
    store: Store,
}

impl PyStore {
    /// The pinned names, and the tick a callable was called after: a file
    /// adopted or written while it runs is spared by the collection that
    /// follows.
    fn pins(&self, pins: &Bound<'_, PyAny>) -> PyResult<(HashSet<String>, Option<u64>)> {
        let (named, since) = if pins.is_callable() {
            let since = self.store.begin();
            (pins.call0()?, Some(since))
        } else {
            (pins.clone(), None)
        };
        let names = named
            .try_iter()?
            .map(|name| name?.extract::<String>())
            .collect::<PyResult<HashSet<String>>>()?;
        Ok((names, since))
    }
}

#[pymethods]
impl PyStore {
    #[new]
    #[pyo3(signature = (directory, *, durable = true, max_handles = 256))]
    fn new(directory: PathBuf, durable: bool, max_handles: usize) -> Self {
        PyStore {
            store: Store::open(directory, durable, max_handles),
        }
    }

    fn names(&self, files: Vec<u32>) -> PyResult<Vec<String>> {
        self.store.names(&files).map_err(py_error)
    }

    fn intern(&self, names: Vec<String>) -> PyResult<Vec<u32>> {
        self.store.intern(&names).map_err(py_error)
    }

    /// Append each buffer (C-contiguous bytes) to `key`'s files; the
    /// references as int64 bytes. Each is copied before the GIL is released:
    /// Python code may change a buffer's memory meanwhile, even through a
    /// read-only view of it.
    #[pyo3(signature = (key, blobs))]
    fn write<'py>(
        &self,
        py: Python<'py>,
        key: Option<String>,
        blobs: Vec<PyBuffer<u8>>,
    ) -> PyResult<Bound<'py, PyBytes>> {
        for buffer in &blobs {
            if !buffer.is_c_contiguous() {
                return Err(PyValueError::new_err("blobs must be C-contiguous"));
            }
        }
        let copies: Vec<Vec<u8>> = blobs
            .iter()
            .map(|b| b.to_vec(py))
            .collect::<PyResult<_>>()?;
        let slices: Vec<&[u8]> = copies.iter().map(Vec::as_slice).collect();
        let refs = py
            .detach(|| self.store.write(key.as_deref(), &slices))
            .map_err(py_error)?;
        drop(slices);
        Ok(PyBytes::new(py, &refs_bytes(&refs)))
    }

    /// Make every appended byte durable; (name, durable length) of each file
    /// synced.
    fn sync(&self, py: Python<'_>) -> PyResult<Vec<(String, u64)>> {
        py.detach(|| self.store.sync()).map_err(py_error)
    }

    /// Write back what other processes appended to adopted files, off the
    /// GIL, yielding to a commit; (files, bytes) written back.
    fn flush_adopted(&self, py: Python<'_>) -> PyResult<(usize, u64)> {
        py.detach(|| self.store.flush_adopted()).map_err(py_error)
    }

    #[pyo3(signature = (key))]
    fn close_key(&self, key: Option<String>) {
        self.store.close_key(key.as_deref());
    }

    fn adopt(&self, py: Python<'_>, path: PathBuf, durable_length: u64) -> PyResult<u32> {
        py.detach(|| self.store.adopt(&path, durable_length))
            .map_err(py_error)
    }

    fn adopt_linked(&self, py: Python<'_>, path: PathBuf) -> PyResult<u32> {
        py.detach(|| self.store.adopt_linked(&path))
            .map_err(py_error)
    }

    fn copied_bytes(&self) -> u64 {
        self.store.copied_bytes()
    }

    /// The bytes at each reference (int64 bytes), read together.
    fn read<'py>(&self, py: Python<'py>, refs: &[u8]) -> PyResult<Bound<'py, PyList>> {
        let refs = parse_refs(refs)?;
        let blobs = py.detach(|| self.store.read(&refs)).map_err(py_error)?;
        PyList::new(py, blobs.iter().map(|b| PyBytes::new(py, b)))
    }

    /// Commit; `heads` are (rollout id, key, fields, span refs, message
    /// refs, further file indexes, array refs, image digests) with
    /// references as int64 bytes and digests as sha256 hex.
    #[allow(clippy::type_complexity, clippy::too_many_arguments)]
    fn commit<'py>(
        &self,
        py: Python<'py>,
        heads: Vec<(
            String,
            Option<String>,
            Vec<u8>,
            Vec<u8>,
            Vec<u8>,
            Vec<u32>,
            Vec<u8>,
            Vec<String>,
        )>,
        keep: Vec<String>,
        state: Vec<u8>,
        state_refs: Vec<u8>,
        state_images: Vec<String>,
        pins: Bound<'py, PyAny>,
    ) -> PyResult<Bound<'py, PyDict>> {
        let (pins, since) = self.pins(&pins)?;
        let heads = heads
            .into_iter()
            .map(
                |(id, key, fields, spans, messages, files, arrays, images)| {
                    Ok(NewHead {
                        id,
                        key,
                        fields,
                        spans: parse_refs(&spans)?,
                        messages: parse_refs(&messages)?,
                        files,
                        arrays: parse_refs(&arrays)?,
                        images: digests(&images)?,
                    })
                },
            )
            .collect::<PyResult<Vec<_>>>()?;
        let state_refs = parse_refs(&state_refs)?;
        let state_images = digests(&state_images)?;
        let stats = py
            .detach(|| {
                self.store.commit_since(
                    heads,
                    &keep,
                    &state,
                    &state_refs,
                    &state_images,
                    &pins,
                    since,
                )
            })
            .map_err(py_error)?;
        let out = PyDict::new(py);
        out.set_item("written_bytes", stats.written_bytes)?;
        out.set_item("adopted_bytes", stats.adopted_bytes)?;
        out.set_item("index_bytes", stats.index_bytes)?;
        out.set_item("heads_written", stats.heads_written)?;
        out.set_item("heads_unchanged", stats.heads_unchanged)?;
        out.set_item("deleted", stats.deleted)?;
        out.set_item("seconds", stats.seconds)?;
        out.set_item("phases", stats.phases.clone())?;
        Ok(out)
    }

    /// Every image (sha256 hex) a committed head or the committed state
    /// names.
    fn live_images(&self) -> Vec<String> {
        self.store.live_images().iter().map(digest_hex).collect()
    }

    /// `pins` as for `commit`: names, or a callable called after the
    /// collection's tick is taken.
    fn collect(&self, py: Python<'_>, pins: Bound<'_, PyAny>) -> PyResult<Vec<String>> {
        let (pins, since) = self.pins(&pins)?;
        py.detach(|| match since {
            Some(since) => self.store.collect_since(&pins, since),
            None => self.store.collect(&pins),
        })
        .map_err(py_error)
    }

    /// The committed checkpoint as a dict (`Restored`'s fields): references,
    /// file indexes and starts as int64 bytes, image digests as 32 raw bytes
    /// each; None without a checkpoint.
    fn restore<'py>(&self, py: Python<'py>) -> PyResult<Option<Bound<'py, PyAny>>> {
        let Some(r) = py.detach(|| self.store.restore()).map_err(py_error)? else {
            return Ok(None);
        };
        let out = PyDict::new(py);
        out.set_item("state", PyBytes::new(py, &r.state))?;
        out.set_item("state_refs", PyBytes::new(py, &refs_bytes(&r.state_refs)))?;
        out.set_item("rollout_ids", r.ids)?;
        out.set_item("keys", r.keys)?;
        out.set_item(
            "fields",
            PyList::new(py, r.fields.iter().map(|f| PyBytes::new(py, f)))?,
        )?;
        out.set_item("spans", PyBytes::new(py, &refs_bytes(&r.spans)))?;
        out.set_item("span_starts", PyBytes::new(py, &u64_bytes(&r.span_starts)))?;
        out.set_item("messages", PyBytes::new(py, &refs_bytes(&r.messages)))?;
        out.set_item(
            "message_starts",
            PyBytes::new(py, &u64_bytes(&r.message_starts)),
        )?;
        let files: Vec<u64> = r.files.iter().map(|&f| f as u64).collect();
        out.set_item("files", PyBytes::new(py, &u64_bytes(&files)))?;
        out.set_item("file_starts", PyBytes::new(py, &u64_bytes(&r.file_starts)))?;
        out.set_item("images", PyBytes::new(py, &r.images.concat()))?;
        out.set_item(
            "image_starts",
            PyBytes::new(py, &u64_bytes(&r.image_starts)),
        )?;
        Ok(Some(out.into_any()))
    }

    /// Tests: exit the process at a commit phase (None: never).
    #[pyo3(signature = (phase))]
    fn _crash_at(&self, phase: Option<&str>) -> PyResult<()> {
        let phase = match phase {
            None => None,
            Some(name) => {
                Some(Phase::parse(name).ok_or_else(|| PyValueError::new_err("unknown phase"))?)
            }
        };
        self.store.crash_at(phase);
        Ok(())
    }

    fn close(&self) {
        self.store.close();
    }
}

pub fn register(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<PyStore>()?;
    module.add("STORAGE_VERSION", 8)?;
    Ok(())
}
