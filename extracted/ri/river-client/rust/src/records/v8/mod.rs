//! Storage version 8: immutable blobs in append-only files plus an index of
//! references to them (`python/river-client/docs/design-rl-state-store.md`).
//!
//! [`Store`] owns one directory's files, bytes and committed index. Blobs are
//! appended by per-key [`Store::write`] calls (a key is a rollout group: its
//! files die with it), read by reference, and named by a [`Store::commit`]:
//! heads (one per rollout: fields, span metadata and message references),
//! references the run state names, and the run state itself. A commit
//! syncs what was written, writes the index, and replaces the manifest
//! atomically; that replace is the commit point. A file is deleted whole when
//! nothing committed and nothing pinned names it (no compaction).

pub mod format;

use std::collections::{HashMap, HashSet};
use std::fs::{self, File, OpenOptions};
use std::io::Write;
use std::os::unix::fs::{FileExt, MetadataExt};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use std::time::Instant;

use rayon::prelude::*;

use super::error::Error;
use super::reader::{Read, Reader};
use super::refs::{check_name, segment_file};
pub use format::{Digest, Head, HeadEntry, Index, IndexRef, Ref, digest_from_hex, digest_hex};

pub const MANIFEST: &str = "trainer.json";
/// A key's file is finished, and a new one started, past this size.
pub const SEGMENT_BYTES: u64 = 1 << 30;
/// Writes up to this size are gathered into one write.
const GATHER_BYTES: usize = 8 << 20;

/// Where a commit stops when a test asks it to (`crash_at`): the process
/// exits there, as a kill would stop it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    HeadsWritten,
    Synced,
    IndexWritten,
    ManifestWritten,
    Replaced,
    Collected,
}

impl Phase {
    pub fn parse(name: &str) -> Option<Phase> {
        Some(match name {
            "heads_written" => Phase::HeadsWritten,
            "synced" => Phase::Synced,
            "index_written" => Phase::IndexWritten,
            "manifest_written" => Phase::ManifestWritten,
            "replaced" => Phase::Replaced,
            "collected" => Phase::Collected,
            _ => return None,
        })
    }
}

#[derive(Clone, Debug, Default)]
struct FileState {
    /// Bytes appended and complete: below every write still in flight (by
    /// this store's writers), or what an adopted file was found to hold.
    written: u64,
    /// The end of the last range reserved for a write, and the starts of
    /// those not finished: `written` advances only past finished writes, so
    /// a sync never marks bytes durable that a slower write has yet to
    /// fill.
    reserved: u64,
    in_flight: Vec<u64>,
    /// The tick of the last intern, adopt, registration or reservation: a
    /// commit's collection spares files touched since it started.
    stamp: u64,
    /// Bytes known durable.
    durable: u64,
    /// Bytes the committed index names (0: not committed).
    committed: u64,
    /// Committed references: heads reaching it, head records in it, state
    /// references, the index.
    count: u32,
    /// The file exists in this directory and this store may delete it.
    present: bool,
    /// Some key's current file.
    writing: bool,
    /// Deleted by a collection: a read or commit naming it never takes it
    /// for another store's file (only adopt brings it back).
    gone: bool,
    /// Brought in by `adopt`: another process appends to it, so a commit
    /// naming bytes past `written` looks at the file itself.
    adopted: bool,
    /// The sources `adopt` linked it in from (this directory's file was
    /// seen to be the inode of each): whole here, whatever becomes of them.
    /// Empty for a file found on restore, which may be a copy, and for a
    /// copy: the same name in another directory may be one of either.
    linked_from: Vec<PathBuf>,
    /// Copied in by `adopt` from here (across file systems), to `written`
    /// bytes.
    copied_from: Option<PathBuf>,
    /// The size an adopted file had when `flush_adopted` last wrote it back.
    flushed: u64,
    /// Bytes of it a commit's statistics have counted already.
    counted: u64,
    /// Created by this store's writers (not adopted, not found on restore).
    own: bool,
    /// Bumped when a collection deletes the file: a sync that read it
    /// before then leaves a file adopted again under the name alone.
    generation: u64,
}

/// A head as a commit takes it, references by file index.
#[derive(Clone, Debug)]
pub struct NewHead {
    pub id: String,
    pub key: Option<String>,
    pub fields: Vec<u8>,
    pub spans: Vec<Ref>,
    pub messages: Vec<Ref>,
    /// Further files the head reaches through its records: those of the
    /// arrays its span metadata names. They count as the head's for
    /// liveness.
    pub files: Vec<u32>,
    /// The arrays that span metadata written since the last commit names
    /// (those of committed metadata are committed already). Like spans and
    /// messages, each must be in a durable byte range of its file: a file
    /// another process appends to is brought up to them (copied across file
    /// systems) and synced. Their files join `files`.
    pub arrays: Vec<Ref>,
    /// Images the caller found in the rollout's content in memory; the head
    /// also keeps every image its committed head named (content written
    /// before, say released messages, need not be in memory).
    pub images: Vec<Digest>,
}

#[derive(Clone, Debug)]
struct Committed {
    entry: HeadEntry,
    /// File indexes the head reaches (its file table).
    files: Vec<u32>,
    /// The head record's file index.
    file: u32,
    images: Vec<Digest>,
}

#[derive(Clone, Debug, Default)]
pub struct CommitStats {
    /// Bytes this store's own writers appended that the commit made
    /// committed (blobs, heads, the index).
    pub written_bytes: u64,
    /// Bytes of adopted files (another process's or store object's writes)
    /// the commit made durable and committed: content, not copies. A file
    /// first seen by this commit counts whole, so the first commit after a
    /// resume or a long gap counts every live worker file it names.
    pub adopted_bytes: u64,
    pub index_bytes: u64,
    pub heads_written: usize,
    pub heads_unchanged: usize,
    pub deleted: Vec<String>,
    pub seconds: f64,
    /// Seconds to the end of each phase, from the commit's start: heads
    /// written, synced, index written, manifest written, replaced, collected.
    pub phases: Vec<(&'static str, f64)>,
}

/// A committed checkpoint, as references by file index.
#[derive(Clone, Debug, Default)]
pub struct Restored {
    pub state: Vec<u8>,
    pub state_refs: Vec<Ref>,
    pub ids: Vec<String>,
    pub keys: Vec<Option<String>>,
    pub fields: Vec<Vec<u8>>,
    pub spans: Vec<Ref>,
    pub span_starts: Vec<u64>,
    pub messages: Vec<Ref>,
    pub message_starts: Vec<u64>,
    /// Every file each head reaches (its file table: those of its
    /// references and the further files it named), so a rollout extended
    /// without loading can name them again.
    pub files: Vec<u32>,
    pub file_starts: Vec<u64>,
    /// Each head's images, packed the same way.
    pub images: Vec<Digest>,
    pub image_starts: Vec<u64>,
}

struct Current {
    file: u32,
    handle: Option<Arc<File>>,
    len: u64,
}

#[derive(Default)]
struct Writer {
    current: Option<Current>,
    tick: u64,
}

#[derive(Default)]
struct Inner {
    names: Vec<String>,
    by_name: HashMap<String, u32>,
    files: Vec<FileState>,
    heads: HashMap<String, Committed>,
    state_refs: Vec<Ref>,
    state_images: Vec<Digest>,
    index_file: Option<u32>,
    writers: HashMap<Option<String>, Writer>,
    /// The last file of each finished key: a later write to the key (heads
    /// a commit rewrites for a finished group) appends there instead of
    /// starting a file per save.
    last: HashMap<Option<String>, u32>,
    open_handles: usize,
    tick: u64,
    copied_bytes: u64,
}

impl Inner {
    fn intern(&mut self, name: &str) -> Result<u32, Error> {
        let i = match self.by_name.get(name) {
            Some(&i) => i,
            None => {
                check_name(name)?;
                let i = u32::try_from(self.names.len())
                    .map_err(|_| Error::invalid("too many files"))?;
                self.names.push(name.to_owned());
                self.by_name.insert(name.to_owned(), i);
                self.files.push(FileState::default());
                i
            }
        };
        self.touch(i);
        Ok(i)
    }

    fn touch(&mut self, file: u32) {
        self.tick += 1;
        self.files[file as usize].stamp = self.tick;
    }

    fn name(&self, file: u32) -> Result<&str, Error> {
        self.names
            .get(file as usize)
            .map(String::as_str)
            .ok_or_else(|| Error::invalid("unknown checkpoint file index"))
    }

    fn check(&self, r: &Ref, durable: bool) -> Result<(), Error> {
        let state = self
            .files
            .get(r.0 as usize)
            .ok_or_else(|| Error::invalid("unknown checkpoint file index"))?;
        let limit = if durable {
            state.durable
        } else {
            state.written
        };
        match r.1.checked_add(r.2) {
            Some(end) if end <= limit => Ok(()),
            _ => Err(Error::invalid(format!(
                "checkpoint reference past the {} bytes of {}",
                if durable { "durable" } else { "written" },
                self.names[r.0 as usize]
            ))),
        }
    }
}

pub struct Store {
    directory: PathBuf,
    durable: bool,
    max_handles: usize,
    inner: Mutex<Inner>,
    /// Signalled whenever a write finishes, for those waiting on `written`.
    finished: Condvar,
    commit: Mutex<()>,
    /// Held while a file is brought in (`adopt`) and while a
    /// collection decides what to delete and deletes it: a file adopted
    /// again is never unlinked by a collection that doomed it before.
    linking: Mutex<()>,
    /// Set while a commit runs: `flush_adopted` yields to it.
    committing: AtomicBool,
    reader: Reader,
    crash_at: Mutex<Option<Phase>>,
}

/// Clears `Store::committing` when a commit ends, however it ends.
struct Committing<'a>(&'a AtomicBool);

impl Drop for Committing<'_> {
    fn drop(&mut self) {
        self.0.store(false, Ordering::Release);
    }
}

fn sync_directory(directory: &Path) -> Result<(), Error> {
    File::open(directory)?.sync_all()?;
    Ok(())
}

impl Store {
    /// The store of `directory`; `durable` false skips every fsync.
    pub fn open(directory: impl Into<PathBuf>, durable: bool, max_handles: usize) -> Store {
        let directory = directory.into();
        Store {
            reader: Reader::new(directory.clone(), max_handles.max(1)),
            directory,
            durable,
            max_handles: max_handles.max(1),
            inner: Mutex::default(),
            finished: Condvar::new(),
            commit: Mutex::default(),
            linking: Mutex::default(),
            committing: AtomicBool::new(false),
            crash_at: Mutex::default(),
        }
    }

    /// Write back, between commits, what other processes appended to the
    /// files this store adopted, so the next commit's sync finds little left
    /// to write. Durability bookkeeping is unchanged: only a commit's own
    /// sync marks bytes durable (a write still in flight below the size seen
    /// here would not be covered). Runs several files at once, and stops as
    /// soon as a commit starts. Files deleted meanwhile are skipped. Returns
    /// the files written back and the bytes they had grown by.
    pub fn flush_adopted(&self) -> Result<(usize, u64), Error> {
        if !self.durable {
            return Ok((0, 0));
        }
        let candidates: Vec<(u32, String, u64)> = {
            let inner = self.inner.lock().unwrap();
            inner
                .files
                .iter()
                .enumerate()
                .filter(|(_, s)| s.adopted && s.present && !s.gone && s.copied_from.is_none())
                .map(|(file, s)| (file as u32, inner.names[file].clone(), s.flushed))
                .collect()
        };
        let flushed: Vec<(u32, u64, u64)> = candidates
            .par_iter()
            .with_max_len(1)
            .map(
                |(file, name, before)| -> Result<Option<(u32, u64, u64)>, Error> {
                    if self.committing.load(Ordering::Acquire) {
                        return Ok(None);
                    }
                    let handle = match File::open(self.path(name)) {
                        Ok(handle) => handle,
                        Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                            return Ok(None);
                        }
                        Err(error) => return Err(error.into()),
                    };
                    let size = handle.metadata()?.len();
                    if size <= *before {
                        return Ok(None);
                    }
                    handle.sync_data()?;
                    Ok(Some((*file, size, size - before)))
                },
            )
            .filter_map(Result::transpose)
            .collect::<Result<_, Error>>()?;
        let mut inner = self.inner.lock().unwrap();
        let mut bytes = 0;
        for &(file, size, grew) in &flushed {
            let state = &mut inner.files[file as usize];
            // A file collected (and reset) meanwhile keeps its reset state.
            if state.adopted && !state.gone {
                state.flushed = state.flushed.max(size);
            }
            bytes += grew;
        }
        Ok((flushed.len(), bytes))
    }

    pub fn directory(&self) -> &Path {
        &self.directory
    }

    /// Exit the process at `phase` of the next commits (tests).
    pub fn crash_at(&self, phase: Option<Phase>) {
        *self.crash_at.lock().unwrap() = phase;
    }

    fn reached(&self, phase: Phase) {
        if *self.crash_at.lock().unwrap() == Some(phase) {
            std::process::exit(9);
        }
    }

    fn path(&self, name: &str) -> PathBuf {
        self.directory.join(segment_file(name))
    }

    pub fn names(&self, files: &[u32]) -> Result<Vec<String>, Error> {
        let inner = self.inner.lock().unwrap();
        files
            .iter()
            .map(|&f| Ok(inner.name(f)?.to_owned()))
            .collect()
    }

    pub fn intern(&self, names: &[String]) -> Result<Vec<u32>, Error> {
        let mut inner = self.inner.lock().unwrap();
        names.iter().map(|n| inner.intern(n)).collect()
    }

    /// Bytes `adopt` copied because a link would cross file systems.
    pub fn copied_bytes(&self) -> u64 {
        self.inner.lock().unwrap().copied_bytes
    }

    /// Append `blobs` to `key`'s current file, in order; their references.
    /// A batch goes to one file.
    pub fn write(&self, key: Option<&str>, blobs: &[&[u8]]) -> Result<Vec<Ref>, Error> {
        let total: u64 = blobs.iter().map(|b| b.len() as u64).sum();
        // Reserve the range under the lock, write outside it: writers of
        // different keys never wait for each other's bytes.
        let (file, handle, start) = self.reserve(key, total)?;
        let mut offset = start;
        let mut gathered: Vec<u8> = Vec::new();
        let mut gathered_at = start;
        let mut refs = Vec::with_capacity(blobs.len());
        let write_result = (|| -> Result<(), Error> {
            for blob in blobs {
                refs.push((file, offset, blob.len() as u64));
                if blob.len() >= GATHER_BYTES {
                    if !gathered.is_empty() {
                        handle.write_all_at(&gathered, gathered_at)?;
                        gathered.clear();
                    }
                    handle.write_all_at(blob, offset)?;
                    offset += blob.len() as u64;
                    gathered_at = offset;
                    continue;
                }
                gathered.extend_from_slice(blob);
                offset += blob.len() as u64;
                if gathered.len() >= GATHER_BYTES {
                    handle.write_all_at(&gathered, gathered_at)?;
                    gathered.clear();
                    gathered_at = offset;
                }
            }
            if !gathered.is_empty() {
                handle.write_all_at(&gathered, gathered_at)?;
            }
            Ok(())
        })();
        self.complete(file, start);
        write_result?;
        // References name a completed prefix of their file: an earlier write
        // to it still in flight finishes first. Another process taking them
        // copies or syncs the file up to their end.
        self.wait_written(&HashMap::from([(file, offset)]));
        Ok(refs)
    }

    /// A write reserved at `start` of `file` finished (or failed: its range
    /// is never named, and the bytes after it may be).
    fn complete(&self, file: u32, start: u64) {
        let mut inner = self.inner.lock().unwrap();
        // A write finishing after a commit took its pins is spared by that
        // commit's collection, as one starting then would be.
        inner.tick += 1;
        let tick = inner.tick;
        let state = &mut inner.files[file as usize];
        state.stamp = tick;
        if let Some(i) = state.in_flight.iter().position(|&s| s == start) {
            state.in_flight.swap_remove(i);
        }
        let complete = state
            .in_flight
            .iter()
            .copied()
            .min()
            .unwrap_or(state.reserved);
        state.written = state.written.max(complete);
        drop(inner);
        self.finished.notify_all();
    }

    fn reserve(&self, key: Option<&str>, total: u64) -> Result<(u32, Arc<File>, u64), Error> {
        let mut inner = self.inner.lock().unwrap();
        inner.tick += 1;
        let tick = inner.tick;
        let key = key.map(str::to_owned);
        let rotate = matches!(
            inner.writers.get(&key).and_then(|w| w.current.as_ref()),
            Some(current) if current.len >= SEGMENT_BYTES
        );
        if rotate {
            self.finish(&mut inner, &key);
        }
        let needs_file = inner.writers.get(&key).is_none_or(|w| w.current.is_none());
        let resumed = if needs_file {
            inner.last.remove(&key).filter(|&file| {
                let state = &inner.files[file as usize];
                state.present && !state.writing && state.written < SEGMENT_BYTES
            })
        } else {
            None
        };
        if let Some(file) = resumed {
            let state = &inner.files[file as usize];
            let len = state.written.max(state.reserved);
            inner.files[file as usize].writing = true;
            inner.writers.entry(key.clone()).or_default().current = Some(Current {
                file,
                handle: None,
                len,
            });
        } else if needs_file {
            let name = format::new_name();
            let file = inner.intern(&name)?;
            let handle = OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(self.path(&name))?;
            let state = &mut inner.files[file as usize];
            state.present = true;
            state.writing = true;
            state.own = true;
            inner.open_handles += 1;
            inner.writers.entry(key.clone()).or_default().current = Some(Current {
                file,
                handle: Some(Arc::new(handle)),
                len: 0,
            });
        }
        let reopen = {
            let current = inner.writers[&key].current.as_ref().unwrap();
            current.handle.is_none().then_some(current.file)
        };
        if let Some(file) = reopen {
            let handle = OpenOptions::new()
                .write(true)
                .open(self.path(inner.name(file)?))?;
            inner.open_handles += 1;
            inner
                .writers
                .get_mut(&key)
                .unwrap()
                .current
                .as_mut()
                .unwrap()
                .handle = Some(Arc::new(handle));
        }
        let writer = inner.writers.get_mut(&key).unwrap();
        writer.tick = tick;
        let current = writer.current.as_mut().unwrap();
        let start = current.len;
        current.len += total;
        let out = (current.file, current.handle.clone().unwrap(), start);
        let state = &mut inner.files[out.0 as usize];
        state.reserved = start + total;
        state.in_flight.push(start);
        state.stamp = tick;
        self.make_room(&mut inner, &key);
        Ok(out)
    }

    /// Close the handles of the least recently written keys beyond
    /// `max_handles`; they reopen on their next write.
    fn make_room(&self, inner: &mut Inner, keep: &Option<String>) {
        while inner.open_handles > self.max_handles {
            let oldest = inner
                .writers
                .iter()
                .filter(|(k, w)| {
                    *k != keep && w.current.as_ref().is_some_and(|c| c.handle.is_some())
                })
                .min_by_key(|(_, w)| w.tick)
                .map(|(k, _)| k.clone());
            let Some(key) = oldest else { break };
            if let Some(current) = inner.writers.get_mut(&key).unwrap().current.as_mut() {
                current.handle = None;
            }
            inner.open_handles -= 1;
        }
    }

    fn finish(&self, inner: &mut Inner, key: &Option<String>) {
        if let Some(writer) = inner.writers.remove(key)
            && let Some(current) = writer.current
        {
            if current.handle.is_some() {
                inner.open_handles -= 1;
            }
            inner.files[current.file as usize].writing = false;
            inner.last.insert(key.clone(), current.file);
        }
    }

    /// Finish `key`'s file: its group writes no more.
    pub fn close_key(&self, key: Option<&str>) {
        let mut inner = self.inner.lock().unwrap();
        self.finish(&mut inner, &key.map(str::to_owned));
    }

    /// Make every file's appended bytes durable, several at once; the files
    /// synced and their durable lengths.
    pub fn sync(&self) -> Result<Vec<(String, u64)>, Error> {
        let pending = self.sync_pending();
        if self.durable {
            pending
                .par_iter()
                .with_max_len(1)
                .map(|(_, name, _, _)| -> Result<(), Error> {
                    // fsync through any descriptor of a file syncs it.
                    File::open(self.path(name))?.sync_data()?;
                    Ok(())
                })
                .collect::<Result<Vec<()>, Error>>()?;
        }
        Ok(self.synced(pending))
    }

    /// The files with bytes not yet durable: (file, name, written,
    /// generation).
    fn sync_pending(&self) -> Vec<(u32, String, u64, u64)> {
        let inner = self.inner.lock().unwrap();
        inner
            .files
            .iter()
            .enumerate()
            .filter(|(_, s)| s.present && s.written > s.durable)
            .map(|(i, s)| (i as u32, inner.names[i].clone(), s.written, s.generation))
            .collect()
    }

    /// Record the files `sync_pending` named as synced.
    fn synced(&self, pending: Vec<(u32, String, u64, u64)>) -> Vec<(String, u64)> {
        let mut inner = self.inner.lock().unwrap();
        for (file, _, written, generation) in &pending {
            let state = &mut inner.files[*file as usize];
            // Collected meanwhile (and maybe adopted again): what was synced
            // is not this file's.
            if state.generation == *generation && !state.gone {
                state.durable = state.durable.max(*written);
            }
        }
        pending
            .into_iter()
            .map(|(file, name, _, _)| {
                let durable = inner.files[file as usize].durable;
                (name, durable)
            })
            .collect()
    }

    /// Link another process's file in under its own name (copy it when a
    /// link would cross file systems), `durable` bytes durable.
    pub fn adopt(&self, path: &Path, durable: u64) -> Result<u32, Error> {
        self.adopt_with(path, durable, true)
    }

    /// Link another process's file in under its own name, refusing when the
    /// file system will not link it (`EXDEV`, which bind mounts can return
    /// on one device) instead of copying. A link shares the inode, so bytes
    /// referenced through it stay readable after the source is removed; a
    /// copy would be filled only when read, possibly after that.
    pub fn adopt_linked(&self, path: &Path) -> Result<u32, Error> {
        self.adopt_with(path, 0, false)
    }

    fn adopt_with(&self, path: &Path, durable: u64, may_copy: bool) -> Result<u32, Error> {
        let name = path
            .file_name()
            .and_then(|n| n.to_str())
            .and_then(|n| n.strip_prefix("trainer-segment-"))
            .and_then(|n| n.strip_suffix(".bin"))
            .ok_or_else(|| Error::invalid("not a checkpoint file"))?
            .to_owned();
        check_name(&name)?;
        let target = self.path(&name);
        let _linking = self.linking.lock().unwrap();
        let mut copied_from = None;
        let mut copied = 0;
        let mut found = 0;
        let mut linked = false;
        if target.exists() {
            match self.existing(path, &target, &name)? {
                Existing::Same => linked = true,
                Existing::Copy(_) if !may_copy => {
                    return Err(Error::unsupported(format!(
                        "{name} is a copy of {}, not a link to it",
                        path.display()
                    )));
                }
                Existing::Copy(len) => {
                    // A copy made across file systems before (by this store
                    // or one before a restart): later bytes are copied from
                    // the source as they become durable. Its bytes may not be
                    // durable yet (a process that died while copying).
                    if self.durable {
                        File::open(&target)?.sync_data()?;
                    }
                    if durable > len {
                        copied = copy_range(path, &target, len, durable)?;
                    }
                    copied_from = Some(path.to_owned());
                    found = len;
                }
                Existing::Different => {
                    return Err(Error::invalid(format!(
                        "a different file is already named {name}"
                    )));
                }
            }
        } else {
            match hard_link(path, &target) {
                Ok(()) => linked = true,
                Err(error) if error.raw_os_error() == Some(18) && !may_copy => {
                    return Err(Error::unsupported(format!(
                        "cannot link {} into {}: it is on another file system",
                        path.display(),
                        self.directory.display()
                    )));
                }
                Err(error) if error.raw_os_error() == Some(18) => {
                    // EXDEV: copy once under the same name, counted.
                    copied = copy_range(path, &target, 0, durable)?;
                    copied_from = Some(path.to_owned());
                }
                Err(error) => return Err(error.into()),
            }
        }
        let mut inner = self.inner.lock().unwrap();
        let file = inner.intern(&name)?;
        inner.copied_bytes += copied;
        let state = &mut inner.files[file as usize];
        if state.own && !state.gone {
            // One of this store's own files (sent back to it): its writers
            // keep tracking it.
            return Ok(file);
        }
        state.present = true;
        state.gone = false;
        state.adopted = true;
        if !linked {
            // Found to be a copy: of whatever it was linked from as well.
            state.linked_from.clear();
        } else if !state.linked_from.iter().any(|from| from == path) {
            state.linked_from.push(path.to_owned());
        }
        state.written = state.written.max(durable).max(found);
        state.durable = state.durable.max(durable).max(found);
        if copied_from.is_some() {
            state.copied_from = copied_from;
        }
        Ok(file)
    }

    /// What `target`, this directory's file `name`, is to the file at
    /// `source`. Call with the linking lock held.
    fn existing(&self, source: &Path, target: &Path, name: &str) -> Result<Existing, Error> {
        match existing(source, target) {
            // The sender removed its file, say on exit with references to it
            // still unread. A link this store holds has the bytes: with the
            // linking lock held, no collection is deleting it.
            Err(Error::Io(error))
                if error.kind() == std::io::ErrorKind::NotFound
                    && !source.exists()
                    && self.holds_link(name, source) =>
            {
                Ok(Existing::Same)
            }
            found => found,
        }
    }

    /// Whether this store holds the file at `source` whole in its directory
    /// as `name`: its own file, or one an adoption linked in from `source`.
    /// Not a copy, filled from its source as bytes become durable; not a
    /// file found on restore, which may be a copy made before the restart;
    /// not a link from another directory, whose file may be a copy of
    /// `source`'s.
    fn holds_link(&self, name: &str, source: &Path) -> bool {
        let inner = self.inner.lock().unwrap();
        inner.by_name.get(name).is_some_and(|&file| {
            let state = &inner.files[file as usize];
            state.present
                && !state.gone
                && state.copied_from.is_none()
                && (state.own || state.linked_from.iter().any(|from| from == source))
        })
    }

    /// The bytes at each reference, read together.
    pub fn read(&self, refs: &[Ref]) -> Result<Vec<Vec<u8>>, Error> {
        // An adopted file grows as its writer appends: references past what
        // this store has seen look at the file (reads need no durability).
        let mut wanted: HashMap<u32, u64> = HashMap::new();
        {
            let inner = self.inner.lock().unwrap();
            for r in refs {
                if inner.check(r, false).is_err() {
                    let end = r.1.saturating_add(r.2);
                    let entry = wanted.entry(r.0).or_insert(0);
                    *entry = (*entry).max(end);
                }
            }
        }
        if !wanted.is_empty() {
            self.refresh(&wanted)?;
            self.wait_written(&wanted);
        }
        let reads = {
            let inner = self.inner.lock().unwrap();
            refs.iter()
                .map(|r| {
                    inner.check(r, false)?;
                    Ok(Read {
                        name: inner.name(r.0)?.to_owned(),
                        offset: r.1,
                        len: r.2,
                    })
                })
                .collect::<Result<Vec<_>, Error>>()?
        };
        self.reader.read_many(&reads).into_iter().collect()
    }

    /// Commit a checkpoint (see the module docs). `keep` names rollouts
    /// whose committed heads stay as they are.
    pub fn commit(
        &self,
        heads: Vec<NewHead>,
        keep: &[String],
        state: &[u8],
        state_refs: &[Ref],
        state_images: &[Digest],
        pins: &HashSet<String>,
    ) -> Result<CommitStats, Error> {
        self.commit_since(heads, keep, state, state_refs, state_images, pins, None)
    }

    /// The current tick: take it before computing a commit's `pins` and
    /// pass it as `since`, so files touched while the pins were computed
    /// are spared too.
    pub fn begin(&self) -> u64 {
        let mut inner = self.inner.lock().unwrap();
        inner.tick += 1;
        inner.tick
    }

    /// `commit`, whose collection spares files touched at or after `since`
    /// (a `begin` tick taken before `pins` were computed) as well as those
    /// touched after the commit started.
    #[allow(clippy::too_many_arguments)]
    pub fn commit_since(
        &self,
        heads: Vec<NewHead>,
        keep: &[String],
        state: &[u8],
        state_refs: &[Ref],
        state_images: &[Digest],
        pins: &HashSet<String>,
        since: Option<u64>,
    ) -> Result<CommitStats, Error> {
        let _commit = self.commit.lock().unwrap();
        self.committing.store(true, Ordering::Release);
        let _committing = Committing(&self.committing);
        // Files touched from here on (adopted, written, registered on other
        // threads) are not in `pins`; collection spares them.
        let started_tick = {
            let mut inner = self.inner.lock().unwrap();
            inner.tick += 1;
            inner.tick
        };
        let started_tick = since.map_or(started_tick, |since| since.min(started_tick));
        format::check_state(state)?;
        let started = Instant::now();
        let mut stats = CommitStats::default();

        // Encode the changed heads; a head equal to its committed one is
        // kept, not written.
        let mut seen: HashSet<&str> = HashSet::new();
        for id in keep {
            if !seen.insert(id) {
                return Err(Error::invalid(format!("rollout {id} committed twice")));
            }
        }
        // Adopted files grow as their writers append; references past what
        // this store has seen look at the files themselves (the sync below
        // then makes those bytes durable through this directory's link,
        // the same inode as the writer's).
        let mut wanted: HashMap<u32, u64> = HashMap::new();
        for r in heads
            .iter()
            .flat_map(|h| h.spans.iter().chain(&h.messages).chain(&h.arrays))
            .chain(state_refs)
        {
            let end = r.1.saturating_add(r.2);
            let entry = wanted.entry(r.0).or_insert(0);
            *entry = (*entry).max(end);
        }
        self.refresh(&wanted)?;
        self.wait_written(&wanted);
        // Further files a head names that this store has not seen but that
        // are in its directory (written by another store object): adopted.
        let unseen: Vec<(u32, String)> = {
            let inner = self.inner.lock().unwrap();
            let mut seen = HashSet::new();
            heads
                .iter()
                .flat_map(|h| h.files.iter().copied().chain(h.arrays.iter().map(|r| r.0)))
                .filter(|&f| {
                    seen.insert(f)
                        && inner
                            .files
                            .get(f as usize)
                            .is_some_and(|s| !s.present && !s.gone)
                })
                .map(|f| (f, inner.names[f as usize].clone()))
                .collect()
        };
        for (file, name) in unseen {
            if self.path(&name).exists() {
                let mut inner = self.inner.lock().unwrap();
                let state = &mut inner.files[file as usize];
                state.present = true;
                state.adopted = true;
            }
        }
        let mut encoded = Vec::with_capacity(heads.len());
        {
            let inner = self.inner.lock().unwrap();
            for head in &heads {
                if !seen.insert(&head.id) {
                    return Err(Error::invalid(format!(
                        "rollout {} committed twice",
                        head.id
                    )));
                }
                let mut table: Vec<u32> = Vec::new();
                let mut local: HashMap<u32, u32> = HashMap::new();
                let mut localize = |refs: &[Ref]| -> Result<Vec<Ref>, Error> {
                    refs.iter()
                        .map(|r| {
                            inner.check(r, false)?;
                            let next = table.len() as u32;
                            let l = *local.entry(r.0).or_insert_with(|| {
                                table.push(r.0);
                                next
                            });
                            Ok((l, r.1, r.2))
                        })
                        .collect()
                };
                let spans = localize(&head.spans)?;
                let messages = localize(&head.messages)?;
                for r in &head.arrays {
                    inner.check(r, false)?;
                }
                for f in head
                    .files
                    .iter()
                    .copied()
                    .chain(head.arrays.iter().map(|r| r.0))
                {
                    if f as usize >= inner.files.len() {
                        return Err(Error::invalid("unknown checkpoint file index"));
                    }
                    if !inner.files[f as usize].present {
                        return Err(Error::invalid(format!(
                            "rollout {} names missing file {}",
                            head.id, inner.names[f as usize]
                        )));
                    }
                    if let std::collections::hash_map::Entry::Vacant(slot) = local.entry(f) {
                        slot.insert(table.len() as u32);
                        table.push(f);
                    }
                }
                let mut images = head.images.clone();
                if let Some(committed) = inner.heads.get(&head.id) {
                    images.extend_from_slice(&committed.images);
                }
                images.sort_unstable();
                images.dedup();
                let record = Head {
                    files: table
                        .iter()
                        .map(|&f| Ok(inner.name(f)?.to_owned()))
                        .collect::<Result<_, Error>>()?,
                    fields: head.fields.clone(),
                    spans,
                    messages,
                    images: images.clone(),
                }
                .encode()?;
                let hash = format::hash(&record);
                let unchanged = inner
                    .heads
                    .get(&head.id)
                    .filter(|c| c.entry.hash == hash && c.entry.at.2 == record.len() as u64);
                encoded.push((record, hash, table, unchanged.cloned(), images));
            }
        }
        let mut next: HashMap<String, Committed> = HashMap::with_capacity(keep.len() + heads.len());
        {
            let inner = self.inner.lock().unwrap();
            for id in keep {
                let committed = inner
                    .heads
                    .get(id)
                    .ok_or_else(|| Error::invalid(format!("rollout {id} has no committed head")))?;
                next.insert(id.clone(), committed.clone());
            }
        }
        // Heads go to their group's files, a batch per key.
        let mut by_key: HashMap<Option<String>, Vec<usize>> = HashMap::new();
        for (i, (_, _, _, unchanged, _)) in encoded.iter().enumerate() {
            if let Some(committed) = unchanged {
                stats.heads_unchanged += 1;
                next.insert(heads[i].id.clone(), committed.clone());
            } else {
                by_key.entry(heads[i].key.clone()).or_default().push(i);
            }
        }
        for (key, members) in &by_key {
            let blobs: Vec<&[u8]> = members.iter().map(|&i| encoded[i].0.as_slice()).collect();
            // A finished group's heads go to a file the commit finishes too:
            // nothing else writes to the key, and a file left open would
            // never be collected.
            let finished = !self.inner.lock().unwrap().writers.contains_key(key);
            let refs = self.write(key.as_deref(), &blobs);
            if finished {
                self.close_key(key.as_deref());
            }
            let refs = refs?;
            for (&i, at) in members.iter().zip(refs) {
                let (_, hash, table, _, images) = &encoded[i];
                next.insert(
                    heads[i].id.clone(),
                    Committed {
                        entry: HeadEntry {
                            id: heads[i].id.clone(),
                            key: heads[i].key.clone(),
                            at,
                            hash: *hash,
                        },
                        files: table.clone(),
                        file: at.0,
                        images: images.clone(),
                    },
                );
                stats.heads_written += 1;
            }
        }
        self.reached(Phase::HeadsWritten);
        stats
            .phases
            .push(("heads", started.elapsed().as_secs_f64()));

        self.sync()?;
        {
            let inner = self.inner.lock().unwrap();
            for committed in next.values() {
                inner.check(&committed.entry.at, true)?;
            }
            for (i, head) in heads.iter().enumerate() {
                if encoded[i].3.is_none() {
                    for r in head.spans.iter().chain(&head.messages).chain(&head.arrays) {
                        inner.check(r, true)?;
                    }
                }
            }
            for r in state_refs {
                inner.check(r, true)?;
            }
        }
        self.reached(Phase::Synced);
        stats
            .phases
            .push(("synced", started.elapsed().as_secs_f64()));

        // The index, in a file of its own: it dies when replaced.
        let (index_bytes, index_ref, index_file) = {
            let inner = self.inner.lock().unwrap();
            let mut positions: HashMap<u32, u32> = HashMap::new();
            let mut files: Vec<(String, u64)> = Vec::new();
            let mut position = |file: u32| -> Result<u32, Error> {
                if let Some(&p) = positions.get(&file) {
                    return Ok(p);
                }
                let p = files.len() as u32;
                files.push((
                    inner.name(file)?.to_owned(),
                    inner.files[file as usize].durable,
                ));
                positions.insert(file, p);
                Ok(p)
            };
            let mut entries: Vec<&Committed> = next.values().collect();
            entries.sort_by(|a, b| a.entry.id.cmp(&b.entry.id));
            let mut index = Index::default();
            for committed in &entries {
                for &f in &committed.files {
                    position(f)?;
                }
                let mut entry = committed.entry.clone();
                entry.at.0 = position(committed.file)?;
                index.heads.push(entry);
            }
            index.state_refs = state_refs
                .iter()
                .map(|r| Ok((position(r.0)?, r.1, r.2)))
                .collect::<Result<_, Error>>()?;
            let mut state_images = state_images.to_vec();
            state_images.sort_unstable();
            state_images.dedup();
            index.state_images = state_images;
            index.files = files;
            let bytes = index.encode()?;
            drop(inner);
            let name = format::new_name();
            let path = self.path(&name);
            let mut output = OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(&path)?;
            output.write_all(&bytes)?;
            if self.durable {
                output.sync_data()?;
            }
            let mut inner = self.inner.lock().unwrap();
            let file = inner.intern(&name)?;
            let state = &mut inner.files[file as usize];
            state.present = true;
            state.written = bytes.len() as u64;
            state.durable = bytes.len() as u64;
            let index_ref = IndexRef {
                name,
                offset: 0,
                len: bytes.len() as u64,
                hash: format::hash(&bytes),
            };
            (bytes.len() as u64, index_ref, file)
        };
        stats.index_bytes = index_bytes;
        self.reached(Phase::IndexWritten);
        stats
            .phases
            .push(("index", started.elapsed().as_secs_f64()));

        let manifest = format::manifest(&index_ref, state)?;
        let temporary = self
            .directory
            .join(format!("{MANIFEST}.{}.tmp", std::process::id()));
        {
            let mut output = File::create(&temporary)?;
            output.write_all(&manifest)?;
            if self.durable {
                output.sync_all()?;
            }
        }
        // Every file the new manifest names (segments, adopted links, the
        // index) must have a durable directory entry before the manifest is
        // replaced: syncing a file's contents does not persist its name, so a
        // crash after the rename could otherwise leave a manifest naming
        // missing files in place of the previous recoverable one.
        if self.durable {
            sync_directory(&self.directory)?;
        }
        self.reached(Phase::ManifestWritten);
        stats
            .phases
            .push(("manifest", started.elapsed().as_secs_f64()));
        fs::rename(&temporary, self.directory.join(MANIFEST))?;
        // The manifest names the new roots from here on: install them before
        // anything else can fail, so no collection takes what it names.
        {
            let mut inner = self.inner.lock().unwrap();
            inner.heads = next;
            inner.state_refs = state_refs.to_vec();
            inner.state_images = state_images.to_vec();
            inner.index_file = Some(index_file);
            recount(&mut inner);
            for state in inner.files.iter_mut() {
                // Since the last commit counted it, writes before this one
                // started included.
                let grew = state.written.saturating_sub(state.counted);
                state.counted = state.written;
                if state.adopted {
                    stats.adopted_bytes += grew;
                } else {
                    stats.written_bytes += grew;
                }
            }
        }
        if self.durable {
            sync_directory(&self.directory)?;
        }
        self.reached(Phase::Replaced);
        stats
            .phases
            .push(("replaced", started.elapsed().as_secs_f64()));

        stats.deleted = self.collect_before(pins, started_tick)?;
        self.reached(Phase::Collected);
        stats
            .phases
            .push(("collected", started.elapsed().as_secs_f64()));
        stats.seconds = started.elapsed().as_secs_f64();
        Ok(stats)
    }

    /// Bring adopted files' `written` up to their current size where a
    /// reference needs bytes past it, copying the tail of a file adopted
    /// across file systems.
    fn refresh(&self, wanted: &HashMap<u32, u64>) -> Result<(), Error> {
        let stale: Vec<(u32, String, u64, u64, Option<PathBuf>)> = {
            let mut inner = self.inner.lock().unwrap();
            let mut out = Vec::new();
            for (&file, &end) in wanted {
                let Some(state) = inner.files.get(file as usize) else {
                    continue;
                };
                // A file another process, or another store object, wrote in
                // this directory counts as adopted: not one this store's
                // writers fill.
                // Never a file this store's writers are filling: its
                // `written` follows their writes.
                let foreign = (state.adopted && state.in_flight.is_empty() && !state.writing)
                    || (!state.gone
                        && !state.writing
                        && state.reserved == 0
                        && state.in_flight.is_empty());
                if foreign && end > state.written {
                    out.push((
                        file,
                        inner.names[file as usize].clone(),
                        state.written,
                        end,
                        state.copied_from.clone(),
                    ));
                    inner.touch(file);
                }
            }
            out
        };
        // Up to the end of the references asked for, never the file's whole
        // size: the writer finished those bytes before it sent references to
        // them, but may still be writing past them, and a range taken now
        // would be copied, or marked durable, before it is filled.
        let found: Vec<(u32, u64, u64)> = stale
            .par_iter()
            .with_max_len(1)
            .map(
                |(file, name, have, end, from)| -> Result<(u32, u64, u64), Error> {
                    let source = from.clone().unwrap_or_else(|| self.path(name));
                    let size = match fs::metadata(&source) {
                        Ok(metadata) => metadata.len(),
                        // Not in this directory: the reference stays refused.
                        Err(error) if error.kind() == std::io::ErrorKind::NotFound => {
                            return Ok((*file, 0, 0));
                        }
                        Err(error) => return Err(error.into()),
                    };
                    let to = size.min(*end);
                    let copied = match from {
                        Some(from) if to > *have => copy_range(from, &self.path(name), *have, to)?,
                        _ => 0,
                    };
                    Ok((*file, to, copied))
                },
            )
            .collect::<Result<_, Error>>()?;
        let mut inner = self.inner.lock().unwrap();
        for (file, to, copied) in found {
            inner.copied_bytes += copied;
            let state = &mut inner.files[file as usize];
            if to > 0 {
                state.present = true;
                state.adopted = true;
            }
            state.written = state.written.max(to);
        }
        Ok(())
    }

    /// Wait until each file's `written` reaches the end asked for, where a
    /// write of this store is still filling an earlier range of it (the
    /// bytes asked for were written by a write that finished first).
    fn wait_written(&self, wanted: &HashMap<u32, u64>) {
        let mut inner = self.inner.lock().unwrap();
        loop {
            let waiting = wanted.iter().any(|(&file, &end)| {
                inner.files.get(file as usize).is_some_and(|s| {
                    end > s.written && end <= s.reserved && !s.in_flight.is_empty()
                })
            });
            if !waiting {
                return;
            }
            inner = self.finished.wait(inner).unwrap();
        }
    }

    /// Delete the files no committed reference and nothing in `pins` names,
    /// no writer is appending to, and this store knows to be its own.
    /// `collect`, sparing files touched at or after `since` (`begin`, taken
    /// before the pins were computed).
    pub fn collect_since(&self, pins: &HashSet<String>, since: u64) -> Result<Vec<String>, Error> {
        // Never while a commit runs: its new files (heads, the index) are
        // named only once it publishes.
        let _commit = self.commit.lock().unwrap();
        let before = {
            let mut inner = self.inner.lock().unwrap();
            inner.tick += 1;
            inner.tick
        };
        self.collect_before(pins, before.min(since))
    }

    pub fn collect(&self, pins: &HashSet<String>) -> Result<Vec<String>, Error> {
        let _commit = self.commit.lock().unwrap();
        let before = {
            let mut inner = self.inner.lock().unwrap();
            inner.tick += 1;
            inner.tick
        };
        self.collect_before(pins, before)
    }

    /// `collect`, sparing files touched at or after tick `before`: a file
    /// adopted, written or registered while a commit ran is not in the
    /// commit's pins, and may be named by the next.
    /// Call with the commit lock held.
    fn collect_before(&self, pins: &HashSet<String>, before: u64) -> Result<Vec<String>, Error> {
        let _linking = self.linking.lock().unwrap();
        // Doomed under the lock, and marked gone there: a writer can no
        // longer resume one of them, nor a reader find it.
        let doomed: Vec<String> = {
            let mut inner = self.inner.lock().unwrap();
            let doomed: Vec<u32> = inner
                .files
                .iter()
                .enumerate()
                .filter(|(i, s)| {
                    s.present
                        && s.count == 0
                        && !s.writing
                        && s.in_flight.is_empty()
                        && s.stamp < before
                        && !pins.contains(&inner.names[*i])
                })
                .map(|(i, _)| i as u32)
                .collect();
            for &file in &doomed {
                let generation = inner.files[file as usize].generation + 1;
                inner.files[file as usize] = FileState {
                    gone: true,
                    generation,
                    ..FileState::default()
                };
            }
            inner.last.retain(|_, file| !doomed.contains(file));
            doomed
                .iter()
                .map(|&file| inner.names[file as usize].clone())
                .collect()
        };
        for name in &doomed {
            match fs::remove_file(self.path(name)) {
                Ok(()) => {}
                Err(error) if error.kind() == std::io::ErrorKind::NotFound => {}
                Err(error) => return Err(error.into()),
            }
            self.reader.forget(name);
        }
        Ok(doomed)
    }

    /// The committed checkpoint, or None when the directory has none.
    pub fn restore(&self) -> Result<Option<Restored>, Error> {
        // Never beside a commit or a collection: it replaces the committed
        // roots they read and publish.
        let _commit = self.commit.lock().unwrap();
        let manifest = match fs::read(self.directory.join(MANIFEST)) {
            Ok(bytes) => bytes,
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Ok(None),
            Err(error) => return Err(error.into()),
        };
        if format::manifest_version(&manifest) != Some(8) {
            return Err(Error::unsupported(
                "the checkpoint is not storage version 8",
            ));
        }
        let (index_ref, state) = format::parse_manifest(&manifest)?;
        let index_bytes = self
            .reader
            .read(&index_ref.name, index_ref.offset, index_ref.len)?;
        if format::hash(&index_bytes) != index_ref.hash {
            return Err(Error::invalid("checkpoint index checksum mismatch"));
        }
        let index = Index::decode(&index_bytes)?;
        let reads: Vec<Read> = index
            .heads
            .iter()
            .map(|h| Read {
                name: index.files[h.at.0 as usize].0.clone(),
                offset: h.at.1,
                len: h.at.2,
            })
            .collect();
        for (head, read) in index.heads.iter().zip(&reads) {
            let committed = index.files[head.at.0 as usize].1;
            if read
                .offset
                .checked_add(read.len)
                .is_none_or(|end| end > committed)
            {
                return Err(Error::invalid(
                    "checkpoint head past its file's committed bytes",
                ));
            }
        }
        let records = self.reader.read_many(&reads);

        let mut inner = self.inner.lock().unwrap();
        let mut global = Vec::with_capacity(index.files.len());
        for (name, committed) in &index.files {
            let file = inner.intern(name)?;
            let state = &mut inner.files[file as usize];
            state.present = true;
            state.committed = *committed;
            state.written = state.written.max(*committed);
            state.durable = state.durable.max(*committed);
            // Counted by the commit that wrote it.
            state.counted = state.counted.max(*committed);
            global.push(file);
        }
        let mut out = Restored {
            state,
            span_starts: vec![0],
            message_starts: vec![0],
            file_starts: vec![0],
            image_starts: vec![0],
            ..Restored::default()
        };
        let mut heads = HashMap::with_capacity(index.heads.len());
        for (entry, record) in index.heads.iter().zip(records) {
            let record = record?;
            if format::hash(&record) != entry.hash {
                return Err(Error::invalid(format!(
                    "checkpoint head of rollout {} checksum mismatch",
                    entry.id
                )));
            }
            let head = Head::decode(&record)?;
            let table: Vec<u32> = head
                .files
                .iter()
                .map(|n| inner.intern(n))
                .collect::<Result<_, Error>>()?;
            let globalize = |refs: &[Ref], inner: &Inner| -> Result<Vec<Ref>, Error> {
                refs.iter()
                    .map(|r| {
                        let g = (table[r.0 as usize], r.1, r.2);
                        let committed = inner.files[g.0 as usize].committed;
                        if g.1.checked_add(g.2).is_none_or(|end| end > committed) {
                            return Err(Error::invalid(
                                "checkpoint reference past its file's committed bytes",
                            ));
                        }
                        Ok(g)
                    })
                    .collect()
            };
            out.spans.extend(globalize(&head.spans, &inner)?);
            out.messages.extend(globalize(&head.messages, &inner)?);
            out.span_starts.push(out.spans.len() as u64);
            out.message_starts.push(out.messages.len() as u64);
            out.files.extend(&table);
            out.file_starts.push(out.files.len() as u64);
            out.images.extend(&head.images);
            out.image_starts.push(out.images.len() as u64);
            out.ids.push(entry.id.clone());
            out.keys.push(entry.key.clone());
            out.fields.push(head.fields);
            let file = global[entry.at.0 as usize];
            heads.insert(
                entry.id.clone(),
                Committed {
                    entry: HeadEntry {
                        at: (file, entry.at.1, entry.at.2),
                        ..entry.clone()
                    },
                    files: table,
                    file,
                    images: head.images.clone(),
                },
            );
        }
        out.state_refs = index
            .state_refs
            .iter()
            .map(|r| (global[r.0 as usize], r.1, r.2))
            .collect();
        for r in &out.state_refs {
            let committed = inner.files[r.0 as usize].committed;
            if r.1.checked_add(r.2).is_none_or(|end| end > committed) {
                return Err(Error::invalid(
                    "checkpoint reference past its file's committed bytes",
                ));
            }
        }
        inner.heads = heads;
        inner.state_refs = out.state_refs.clone();
        inner.state_images = index.state_images.clone();
        inner.index_file = Some(inner.intern(&index_ref.name)?);
        let index_file = inner.index_file.unwrap();
        inner.files[index_file as usize].present = true;
        // Files of this directory the committed index does not name are
        // left by an interrupted save or by files their checkpoint dropped:
        // this store owns them, and `collect` deletes them unless pinned.
        for entry in fs::read_dir(&self.directory)? {
            let entry = entry?;
            let Some(name) = entry
                .file_name()
                .to_str()
                .and_then(|n| n.strip_prefix("trainer-segment-"))
                .and_then(|n| n.strip_suffix(".bin"))
                .map(str::to_owned)
            else {
                continue;
            };
            if check_name(&name).is_ok() {
                let file = inner.intern(&name)?;
                inner.files[file as usize].present = true;
            }
        }
        recount(&mut inner);
        Ok(Some(out))
    }

    /// Every image a committed head or the committed state names.
    pub fn live_images(&self) -> Vec<Digest> {
        let inner = self.inner.lock().unwrap();
        let mut out: Vec<Digest> = inner
            .heads
            .values()
            .flat_map(|c| c.images.iter().copied())
            .chain(inner.state_images.iter().copied())
            .collect();
        out.sort_unstable();
        out.dedup();
        out
    }

    pub fn close(&self) {
        let mut inner = self.inner.lock().unwrap();
        let keys: Vec<Option<String>> = inner.writers.keys().cloned().collect();
        for key in keys {
            self.finish(&mut inner, &key);
        }
        drop(inner);
        self.reader.clear();
    }
}

/// Committed reference counts from the committed heads and state; a
/// committed file's committed length is its durable length at the commit,
/// which the index recorded.
fn recount(inner: &mut Inner) {
    let Inner {
        files,
        heads,
        state_refs,
        index_file,
        ..
    } = inner;
    for state in files.iter_mut() {
        state.count = 0;
    }
    for committed in heads.values() {
        for &f in &committed.files {
            files[f as usize].count += 1;
        }
        files[committed.file as usize].count += 1;
    }
    for r in state_refs.iter() {
        files[r.0 as usize].count += 1;
    }
    if let Some(index) = index_file {
        files[*index as usize].count += 1;
    }
    for state in files.iter_mut() {
        state.committed = if state.count > 0 { state.durable } else { 0 };
    }
}

/// What an existing `target` is to the file at `source`.
enum Existing {
    /// The same inode.
    Same,
    /// A copy of the source's first bytes, this many (a copy adopted across
    /// file systems, before a restart perhaps).
    Copy(u64),
    /// Another file.
    Different,
}

fn existing(source: &Path, target: &Path) -> Result<Existing, Error> {
    let (ms, mt) = (fs::metadata(source)?, fs::metadata(target)?);
    if ms.dev() == mt.dev() && ms.ino() == mt.ino() {
        return Ok(Existing::Same);
    }
    if mt.len() > ms.len() {
        return Ok(Existing::Different);
    }
    let (fs_, ft) = (File::open(source)?, File::open(target)?);
    let mut x = vec![0u8; 8 << 20];
    let mut y = vec![0u8; 8 << 20];
    let mut offset = 0;
    while offset < mt.len() {
        let n = (mt.len() - offset).min(x.len() as u64) as usize;
        fs_.read_exact_at(&mut x[..n], offset)?;
        ft.read_exact_at(&mut y[..n], offset)?;
        if x[..n] != y[..n] {
            return Ok(Existing::Different);
        }
        offset += n as u64;
    }
    Ok(Existing::Copy(mt.len()))
}

/// Copy bytes [from, to) of `source` into `target` at the same offsets.
#[cfg(not(test))]
fn hard_link(source: &Path, target: &Path) -> std::io::Result<()> {
    fs::hard_link(source, target)
}

#[cfg(test)]
thread_local! {
    /// Tests: fail every link with `EXDEV`, as a link across file systems
    /// (or bind mounts of one device) does.
    pub(crate) static LINKS_CROSS_FILE_SYSTEMS: std::cell::Cell<bool> =
        const { std::cell::Cell::new(false) };
}

#[cfg(test)]
fn hard_link(source: &Path, target: &Path) -> std::io::Result<()> {
    if LINKS_CROSS_FILE_SYSTEMS.with(std::cell::Cell::get) {
        return Err(std::io::Error::from_raw_os_error(18));
    }
    fs::hard_link(source, target)
}

fn copy_range(source: &Path, target: &Path, from: u64, to: u64) -> Result<u64, Error> {
    let input = File::open(source)?;
    let output = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(false)
        .open(target)?;
    let mut buffer = vec![0u8; 8 << 20];
    let mut at = from;
    while at < to {
        let n = (to - at).min(buffer.len() as u64) as usize;
        input.read_exact_at(&mut buffer[..n], at)?;
        output.write_all_at(&buffer[..n], at)?;
        at += n as u64;
    }
    output.sync_data()?;
    Ok(to - from)
}

#[cfg(test)]
mod tests;
