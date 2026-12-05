//! Python access to observation archives.
//!
//! An observation archive is a corpus directory (`observations.rdb`) whose
//! trajectories each hold the oracle evaluations a consumer recorded. The
//! [`crate::archive::ObservationArchive`] writer stores one single-frame
//! trajectory per row, but any corpus is read the same way: every
//! `(traj_id, frame_idx)` key is one observation, in key order.
//!
//! `ArchiveReader` opens the corpus read-only and returns each observation
//! as a `readcon.ConFrame` parsed from the stored CON text, so the frame
//! carries the JSON metadata line (energy, units, sections) and works with
//! `coords_array`, `forces_array`, `write_con` and the ASE helpers.
//! `ObservationArchive` is the Python face of the Rust writer.

use std::path::{Path, PathBuf};

use pyo3::create_exception;
use pyo3::exceptions::{
    PyFileNotFoundError, PyImportError, PyIndexError, PyKeyError, PyRuntimeError, PyValueError,
};
use pyo3::prelude::*;
use pyo3::types::PyDict;

use crate::archive::ObservationArchive;
use crate::corpus::ConCorpus;
use crate::error::Error;
use crate::keys::FrameKey;

create_exception!(
    readcon_db,
    ArchiveError,
    PyRuntimeError,
    "An observation archive could not be opened, read or written."
);

/// Corpus directory inside an archive directory.
const ARCHIVE_CORPUS: &str = "observations.rdb";
/// LMDB data file that marks a corpus directory.
const DATA_FILE: &str = "data.mdb";

/// The corpus directory for `path`: `path` itself when it holds
/// `data.mdb`, else `path/observations.rdb` when that does.
fn resolve_corpus_dir(path: &Path) -> PyResult<PathBuf> {
    if path.join(DATA_FILE).is_file() {
        return Ok(path.to_path_buf());
    }
    let nested = path.join(ARCHIVE_CORPUS);
    if nested.join(DATA_FILE).is_file() {
        return Ok(nested);
    }
    if !path.exists() {
        return Err(PyFileNotFoundError::new_err(format!(
            "observation archive not found: {}",
            path.display()
        )));
    }
    Err(ArchiveError::new_err(format!(
        "not an observation archive: neither {} nor {} contains {DATA_FILE}",
        path.display(),
        nested.display()
    )))
}

fn key_label(key: FrameKey) -> String {
    format!("(traj_id={}, frame_idx={})", key.traj_id, key.frame_idx)
}

/// `order[i]` is the stored row of caller atom `i`, from the stored atom ids.
///
/// The archive writer stores caller index `i` as the `atom_id` of that atom,
/// and CON groups atoms by type, so the ids are a permutation of `0..n`.
fn caller_order(atom_ids: &[u64]) -> Result<Vec<usize>, String> {
    let n = atom_ids.len();
    let mut order = vec![usize::MAX; n];
    for (stored, &id) in atom_ids.iter().enumerate() {
        let caller = usize::try_from(id)
            .ok()
            .filter(|&c| c < n)
            .ok_or_else(|| format!("atom id {id} is out of range for {n} atoms"))?;
        if order[caller] != usize::MAX {
            return Err(format!("atom id {id} appears more than once"));
        }
        order[caller] = stored;
    }
    Ok(order)
}

fn import_readcon(py: Python<'_>) -> PyResult<Bound<'_, PyModule>> {
    py.import("readcon").map_err(|e| {
        let err = PyImportError::new_err(
            "reading observations as frames needs the readcon package (pip install readcon)",
        );
        err.set_cause(py, Some(e));
        err
    })
}

/// Parse the CON text of one observation into a `readcon.ConFrame`.
fn parse_frame(py: Python<'_>, key: FrameKey, text: &str) -> PyResult<Py<PyAny>> {
    let readcon = import_readcon(py)?;
    let kwargs = PyDict::new(py);
    kwargs.set_item("n_threads", 1)?;
    let wrap = |e: PyErr| {
        let err = ArchiveError::new_err(format!(
            "observation {}: stored CON text did not parse",
            key_label(key)
        ));
        err.set_cause(py, Some(e));
        err
    };
    let frames = readcon
        .call_method("read_con_string", (text,), Some(&kwargs))
        .map_err(wrap)?;
    let n = frames.len()?;
    if n != 1 {
        return Err(ArchiveError::new_err(format!(
            "observation {}: stored CON text holds {n} frames, expected 1",
            key_label(key)
        )));
    }
    Ok(frames.get_item(0)?.unbind())
}

/// One stored observation: its key, its CON text and the parsed frame.
///
/// ``frame`` is a ``readcon.ConFrame`` in stored (type-grouped CON) order.
/// ``energy`` and ``metadata`` read the frame's JSON metadata line.
/// ``caller_order`` maps back to the order the writer was given:
/// ``obs.frame.coords_array()[obs.caller_order]``.
#[pyclass(name = "Observation", module = "readcon_db", frozen)]
pub(crate) struct PyObservation {
    /// Trajectory id of this observation.
    #[pyo3(get)]
    traj_id: u64,
    /// Frame index inside its trajectory.
    #[pyo3(get)]
    frame_idx: u32,
    /// Position in the reader's key order.
    #[pyo3(get)]
    index: usize,
    /// Stored CON text, byte for byte.
    #[pyo3(get)]
    text: String,
    /// Parsed `readcon.ConFrame`.
    #[pyo3(get)]
    frame: Py<PyAny>,
}

#[pymethods]
impl PyObservation {
    /// ``(traj_id, frame_idx)``.
    #[getter]
    fn key(&self) -> (u64, u32) {
        (self.traj_id, self.frame_idx)
    }

    /// Total energy from the metadata line, or ``None``.
    #[getter]
    fn energy(&self, py: Python<'_>) -> PyResult<Option<f64>> {
        self.frame.bind(py).getattr("energy")?.extract()
    }

    /// The frame's JSON metadata line as a dict.
    #[getter]
    fn metadata(&self, py: Python<'_>) -> PyResult<Py<PyAny>> {
        Ok(self.frame.bind(py).getattr("metadata")?.unbind())
    }

    /// Number of atoms.
    #[getter]
    fn natoms(&self, py: Python<'_>) -> PyResult<usize> {
        self.frame.bind(py).len()
    }

    /// Stored row of each caller atom, from the stored ``atom_id`` values.
    ///
    /// Index ``coords_array()`` or ``forces_array()`` with it to get rows in
    /// the order the writer was given. Raises ``ValueError`` when the atom
    /// ids are not a permutation of ``0..natoms``.
    #[getter]
    fn caller_order(&self, py: Python<'_>) -> PyResult<Vec<usize>> {
        let ids: Vec<u64> = self
            .frame
            .bind(py)
            .call_method0("atom_ids_array")?
            .call_method0("tolist")?
            .extract()?;
        caller_order(&ids).map_err(|m| {
            PyValueError::new_err(format!(
                "observation {}: {m}",
                key_label(FrameKey {
                    traj_id: self.traj_id,
                    frame_idx: self.frame_idx
                })
            ))
        })
    }

    fn __repr__(&self, py: Python<'_>) -> String {
        let energy = self
            .energy(py)
            .ok()
            .flatten()
            .map_or_else(|| "None".to_string(), |e| format!("{e:?}"));
        format!(
            "Observation(index={}, traj_id={}, frame_idx={}, energy={energy})",
            self.index, self.traj_id, self.frame_idx
        )
    }
}

/// Read-only view of an observation archive.
///
/// ``path`` is the corpus directory (``observations.rdb``, holding
/// ``data.mdb``) or the archive directory that contains it. A missing path
/// raises ``FileNotFoundError``; a path that is not a corpus raises
/// ``ArchiveError``.
///
/// Observations are the stored ``(traj_id, frame_idx)`` keys in ascending
/// order. The key list is taken when the archive is opened; ``refresh()``
/// takes it again while a writer in another process is still appending.
/// Use it as a context manager, or call ``close()``.
#[pyclass(name = "ArchiveReader", module = "readcon_db")]
pub(crate) struct PyArchiveReader {
    corpus: Option<ConCorpus>,
    dir: PathBuf,
    keys: Vec<FrameKey>,
}

impl PyArchiveReader {
    fn corpus(&self) -> PyResult<&ConCorpus> {
        self.corpus.as_ref().ok_or_else(|| {
            PyValueError::new_err(format!(
                "observation archive {} is closed",
                self.dir.display()
            ))
        })
    }

    fn archive_err(&self, e: Error) -> PyErr {
        ArchiveError::new_err(format!("observation archive {}: {e}", self.dir.display()))
    }

    fn scan_keys(&self, py: Python<'_>) -> PyResult<Vec<FrameKey>> {
        let corpus = self.corpus()?;
        py.detach(|| corpus.list_frame_keys())
            .map_err(|e| self.archive_err(e))
    }

    fn position(&self, key: FrameKey) -> Option<usize> {
        self.keys.binary_search(&key).ok()
    }

    /// Positions of the `traj_id` keys in the snapshot, in frame order.
    fn trajectory_range(&self, traj_id: u64) -> std::ops::Range<usize> {
        let lo = self.keys.partition_point(|k| k.traj_id < traj_id);
        let hi = self.keys.partition_point(|k| k.traj_id <= traj_id);
        lo..hi
    }

    fn read_text(&self, py: Python<'_>, key: FrameKey) -> PyResult<String> {
        let corpus = self.corpus()?;
        py.detach(|| corpus.get_frame_text(key))
            .map_err(|e| match e {
                Error::MissingFrame(_) => PyKeyError::new_err(format!(
                    "no observation {} in {}",
                    key_label(key),
                    self.dir.display()
                )),
                other => self.archive_err(other),
            })
    }

    fn observation_at(
        &self,
        py: Python<'_>,
        index: usize,
        key: FrameKey,
    ) -> PyResult<PyObservation> {
        let text = self.read_text(py, key)?;
        let frame = parse_frame(py, key, &text)?;
        Ok(PyObservation {
            traj_id: key.traj_id,
            frame_idx: key.frame_idx,
            index,
            text,
            frame,
        })
    }

    fn observation_by_key(&self, py: Python<'_>, key: FrameKey) -> PyResult<PyObservation> {
        self.corpus()?;
        let index = self.position(key).ok_or_else(|| {
            PyKeyError::new_err(format!(
                "no observation {} in {}",
                key_label(key),
                self.dir.display()
            ))
        })?;
        self.observation_at(py, index, key)
    }
}

#[pymethods]
impl PyArchiveReader {
    #[new]
    fn new(py: Python<'_>, path: PathBuf) -> PyResult<Self> {
        let dir = resolve_corpus_dir(&path)?;
        let corpus = py.detach(|| ConCorpus::open_readonly(&dir)).map_err(|e| {
            ArchiveError::new_err(format!(
                "cannot open observation archive {}: {e}",
                dir.display()
            ))
        })?;
        let mut reader = Self {
            corpus: Some(corpus),
            dir,
            keys: Vec::new(),
        };
        reader.keys = reader.scan_keys(py)?;
        Ok(reader)
    }

    /// Corpus directory that was opened, as a string.
    #[getter]
    fn path(&self) -> String {
        self.dir.display().to_string()
    }

    /// ``True`` after ``close()``.
    #[getter]
    fn closed(&self) -> bool {
        self.corpus.is_none()
    }

    /// Close the LMDB environment. Later reads raise ``ValueError``.
    fn close(&mut self, py: Python<'_>) {
        if let Some(corpus) = self.corpus.take() {
            py.detach(|| corpus.close());
        }
    }

    fn __enter__(slf: Py<Self>) -> Py<Self> {
        slf
    }

    fn __exit__(
        &mut self,
        py: Python<'_>,
        _exc_type: Py<PyAny>,
        _exc: Py<PyAny>,
        _tb: Py<PyAny>,
    ) -> bool {
        self.close(py);
        false
    }

    /// Take the key list again and return the new observation count.
    fn refresh(&mut self, py: Python<'_>) -> PyResult<usize> {
        self.keys = self.scan_keys(py)?;
        Ok(self.keys.len())
    }

    /// Number of observations (stored frames).
    fn __len__(&self) -> PyResult<usize> {
        self.corpus()?;
        Ok(self.keys.len())
    }

    /// Number of trajectories.
    #[getter]
    fn n_trajectories(&self) -> PyResult<usize> {
        Ok(self.trajectory_ids()?.len())
    }

    /// ``(traj_id, frame_idx)`` of every observation, in order.
    fn keys(&self) -> PyResult<Vec<(u64, u32)>> {
        self.corpus()?;
        Ok(self.keys.iter().map(|k| (k.traj_id, k.frame_idx)).collect())
    }

    /// Trajectory ids in ascending order.
    fn trajectory_ids(&self) -> PyResult<Vec<u64>> {
        self.corpus()?;
        let mut ids: Vec<u64> = self.keys.iter().map(|k| k.traj_id).collect();
        ids.dedup();
        Ok(ids)
    }

    /// Frames stored for ``traj_id``. Raises ``KeyError`` for an unknown id.
    fn n_frames(&self, traj_id: u64) -> PyResult<usize> {
        self.corpus()?;
        match self.trajectory_range(traj_id).len() {
            0 => Err(PyKeyError::new_err(format!("no trajectory {traj_id}"))),
            n => Ok(n),
        }
    }

    /// Source label the writer gave ``traj_id`` (``observation-archive``
    /// for the archive writer). Raises ``KeyError`` for an unknown id.
    fn source(&self, traj_id: u64) -> PyResult<String> {
        let corpus = self.corpus()?;
        corpus
            .traj_meta(traj_id)
            .map_err(|e| self.archive_err(e))?
            .map(|m| m.source)
            .ok_or_else(|| PyKeyError::new_err(format!("no trajectory {traj_id}")))
    }

    /// Metadata dict the writer set on ``traj_id`` (for example a run
    /// summary), or ``None``. Raises ``KeyError`` for an unknown id.
    fn trajectory_metadata(&self, py: Python<'_>, traj_id: u64) -> PyResult<Option<Py<PyAny>>> {
        let corpus = self.corpus()?;
        let meta = corpus
            .traj_meta(traj_id)
            .map_err(|e| self.archive_err(e))?
            .ok_or_else(|| PyKeyError::new_err(format!("no trajectory {traj_id}")))?;
        meta.metadata
            .map(|v| crate::python::json_to_py(py, &v))
            .transpose()
    }

    fn __contains__(&self, key: (u64, u32)) -> PyResult<bool> {
        self.corpus()?;
        Ok(self
            .position(FrameKey {
                traj_id: key.0,
                frame_idx: key.1,
            })
            .is_some())
    }

    /// Observation at position ``index`` (negative counts from the end).
    fn __getitem__(&self, py: Python<'_>, index: isize) -> PyResult<PyObservation> {
        self.corpus()?;
        let n = self.keys.len();
        let pos = if index < 0 {
            n.checked_sub(index.unsigned_abs())
        } else {
            Some(index.unsigned_abs()).filter(|&i| i < n)
        }
        .ok_or_else(|| {
            PyIndexError::new_err(format!(
                "observation index {index} out of range for {n} observations"
            ))
        })?;
        self.observation_at(py, pos, self.keys[pos])
    }

    /// Iterate observations in key order over the current key list.
    fn __iter__(slf: Bound<'_, Self>) -> PyResult<PyArchiveIterator> {
        let keys = {
            let reader = slf.borrow();
            reader.corpus()?;
            reader.keys.clone()
        };
        Ok(PyArchiveIterator {
            reader: slf.unbind(),
            keys,
            pos: 0,
        })
    }

    /// Observation ``(traj_id, frame_idx)``. Raises ``KeyError`` when absent.
    #[pyo3(signature = (traj_id, frame_idx=0))]
    fn get(&self, py: Python<'_>, traj_id: u64, frame_idx: u32) -> PyResult<PyObservation> {
        self.observation_by_key(py, FrameKey { traj_id, frame_idx })
    }

    /// The ``readcon.ConFrame`` of ``(traj_id, frame_idx)``.
    #[pyo3(signature = (traj_id, frame_idx=0))]
    fn frame(&self, py: Python<'_>, traj_id: u64, frame_idx: u32) -> PyResult<Py<PyAny>> {
        let key = FrameKey { traj_id, frame_idx };
        let text = self.read_text(py, key)?;
        parse_frame(py, key, &text)
    }

    /// Stored CON text of ``(traj_id, frame_idx)``. Does not need ``readcon``.
    #[pyo3(signature = (traj_id, frame_idx=0))]
    fn text(&self, py: Python<'_>, traj_id: u64, frame_idx: u32) -> PyResult<String> {
        self.read_text(py, FrameKey { traj_id, frame_idx })
    }

    /// Every observation of ``traj_id`` in frame order. ``KeyError`` when absent.
    fn trajectory(&self, py: Python<'_>, traj_id: u64) -> PyResult<Vec<PyObservation>> {
        self.corpus()?;
        let range = self.trajectory_range(traj_id);
        if range.is_empty() {
            return Err(PyKeyError::new_err(format!("no trajectory {traj_id}")));
        }
        range
            .map(|i| self.observation_at(py, i, self.keys[i]))
            .collect()
    }

    fn __repr__(&self) -> String {
        if self.corpus.is_none() {
            return format!(
                "ArchiveReader({:?}, closed)",
                self.dir.display().to_string()
            );
        }
        format!(
            "ArchiveReader({:?}, observations={})",
            self.dir.display().to_string(),
            self.keys.len()
        )
    }
}

/// Iterator over an ``ArchiveReader``'s observations.
#[pyclass(name = "ArchiveIterator", module = "readcon_db")]
pub(crate) struct PyArchiveIterator {
    reader: Py<PyArchiveReader>,
    keys: Vec<FrameKey>,
    pos: usize,
}

#[pymethods]
impl PyArchiveIterator {
    fn __iter__(slf: Py<Self>) -> Py<Self> {
        slf
    }

    fn __next__(&mut self, py: Python<'_>) -> PyResult<Option<PyObservation>> {
        let Some(&key) = self.keys.get(self.pos) else {
            return Ok(None);
        };
        let index = self.pos;
        self.pos += 1;
        let reader = self.reader.bind(py).borrow();
        reader.observation_at(py, index, key).map(Some)
    }

    fn __len__(&self) -> usize {
        self.keys.len() - self.pos
    }
}

/// Writer for an observation archive at ``dir`` (``dir/observations.rdb``).
///
/// ``atomic_numbers`` fixes the composition in caller order and ``cell`` the
/// three orthorhombic box lengths. ``append`` queues one evaluation for a
/// background writer thread and returns; ``flush`` waits until the queue is
/// on disk. Each row is stored as its own single-frame trajectory, with
/// trajectory ids continuing across restarts. Close the writer before an
/// ``ArchiveReader`` opens the same archive in the same process.
#[pyclass(name = "ObservationArchive", module = "readcon_db")]
pub(crate) struct PyObservationArchive {
    inner: Option<ObservationArchive>,
    dir: PathBuf,
}

/// Flatten `(n, 3)` rows or a flat sequence of `3 * n` floats. A numpy
/// array is read through `tolist()`.
fn flat_xyz(values: &Bound<'_, PyAny>, what: &str) -> PyResult<Vec<f64>> {
    let listed;
    let values = if values.hasattr("tolist")? {
        listed = values.call_method0("tolist")?;
        &listed
    } else {
        values
    };
    if let Ok(flat) = values.extract::<Vec<f64>>() {
        return Ok(flat);
    }
    let rows: Vec<[f64; 3]> = values.extract().map_err(|_| {
        PyValueError::new_err(format!(
            "{what} must be (natoms, 3) rows or 3 * natoms floats"
        ))
    })?;
    Ok(rows.into_iter().flatten().collect())
}

impl PyObservationArchive {
    fn inner(&self) -> PyResult<&ObservationArchive> {
        self.inner.as_ref().ok_or_else(|| {
            PyValueError::new_err(format!(
                "observation archive {} is closed",
                self.dir.display()
            ))
        })
    }
}

#[pymethods]
impl PyObservationArchive {
    #[new]
    fn new(
        py: Python<'_>,
        dir: PathBuf,
        atomic_numbers: Vec<u32>,
        cell: [f64; 3],
    ) -> PyResult<Self> {
        if atomic_numbers.is_empty() {
            return Err(PyValueError::new_err("atomic_numbers is empty"));
        }
        let open_dir = dir.clone();
        let inner = py
            .detach(move || ObservationArchive::open(open_dir, atomic_numbers, cell))
            .map_err(|e| {
                ArchiveError::new_err(format!(
                    "cannot open observation archive {}: {e}",
                    dir.display()
                ))
            })?;
        Ok(Self {
            inner: Some(inner),
            dir,
        })
    }

    /// Archive directory.
    #[getter]
    fn path(&self) -> String {
        self.dir.display().to_string()
    }

    /// Atoms per row.
    #[getter]
    fn natoms(&self) -> PyResult<usize> {
        Ok(self.inner()?.natoms())
    }

    /// Queue one evaluation in caller atom order. Returns immediately.
    fn append(
        &self,
        positions: &Bound<'_, PyAny>,
        forces: &Bound<'_, PyAny>,
        energy: f64,
    ) -> PyResult<()> {
        let inner = self.inner()?;
        let positions = flat_xyz(positions, "positions")?;
        let forces = flat_xyz(forces, "forces")?;
        let want = 3 * inner.natoms();
        if positions.len() != want || forces.len() != want {
            return Err(PyValueError::new_err(format!(
                "expected {want} position and force values, got {} and {}",
                positions.len(),
                forces.len()
            )));
        }
        if inner.append(&positions, &forces, energy) {
            Ok(())
        } else {
            Err(ArchiveError::new_err(format!(
                "observation archive {} is not accepting rows",
                self.dir.display()
            )))
        }
    }

    /// Block until every queued row is committed or counted as dropped.
    fn flush(&self, py: Python<'_>) -> PyResult<()> {
        let inner = self.inner()?;
        py.detach(|| inner.flush());
        Ok(())
    }

    /// Rows committed, including earlier runs.
    #[getter]
    fn committed(&self) -> PyResult<u64> {
        Ok(self.inner()?.committed())
    }

    /// Rows accepted by ``append``, including rows still queued.
    #[getter]
    fn appended(&self) -> PyResult<u64> {
        Ok(self.inner()?.appended())
    }

    /// Rows the writer thread could not store.
    #[getter]
    fn dropped(&self) -> PyResult<u64> {
        Ok(self.inner()?.dropped())
    }

    /// Committed row ``index`` in caller order: ``(positions, forces, energy)``.
    #[allow(clippy::type_complexity)]
    fn fetch(
        &self,
        py: Python<'_>,
        index: u64,
    ) -> PyResult<(Vec<(f64, f64, f64)>, Vec<(f64, f64, f64)>, f64)> {
        let inner = self.inner()?;
        let (pos, frc, energy) = py.detach(|| inner.fetch(index)).map_err(|e| match e {
            Error::MissingFrame(_) => PyIndexError::new_err(format!("no archive row {index}")),
            other => ArchiveError::new_err(format!(
                "observation archive {}: {other}",
                self.dir.display()
            )),
        })?;
        let rows = |v: Vec<f64>| v.chunks_exact(3).map(|c| (c[0], c[1], c[2])).collect();
        Ok((rows(pos), rows(frc), energy))
    }

    /// Drain the queue and close the archive.
    fn close(&mut self, py: Python<'_>) {
        if let Some(inner) = self.inner.take() {
            py.detach(move || drop(inner));
        }
    }

    fn __enter__(slf: Py<Self>) -> Py<Self> {
        slf
    }

    fn __exit__(
        &mut self,
        py: Python<'_>,
        _exc_type: Py<PyAny>,
        _exc: Py<PyAny>,
        _tb: Py<PyAny>,
    ) -> bool {
        self.close(py);
        false
    }
}

/// Add the archive classes to the module.
pub(crate) fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PyArchiveReader>()?;
    m.add_class::<PyArchiveIterator>()?;
    m.add_class::<PyObservation>()?;
    m.add_class::<PyObservationArchive>()?;
    m.add("ArchiveError", m.py().get_type::<ArchiveError>())?;
    Ok(())
}
