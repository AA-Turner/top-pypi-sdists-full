//! Positional reads of record files, many at once.
//!
//! A shared file system answers one small read at a time slowly, and a
//! rollout's records are many small reads, so reads run concurrently on a
//! pool of their own and nearby reads of one file become one read. Open
//! files are kept in a bounded cache; a file stays readable while a read
//! holds it even if it is evicted or unlinked meanwhile.

use std::collections::HashMap;
use std::fs::File;
use std::os::unix::fs::FileExt;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex, OnceLock};

use rayon::prelude::*;

use super::error::Error;
use super::refs::segment_file;

/// Reads at once on the shared pool (`_READ_THREADS` in Python).
pub const READ_THREADS: usize = 64;
/// Reads of one file this close together become one read. Small enough
/// that the text reads of a run of records do not pull in the arrays
/// between them (a sampled span's arrays are about 100 KB and up), the
/// same gap `checkpoint._coalesced` uses.
pub const COALESCE_GAP: u64 = 64 << 10;
/// A merged read never grows past this, so reads stay parallel.
pub const MAX_MERGED: u64 = 16 << 20;
// One pread transfers at most about 2 GiB on Linux.
const READ_CHUNK: u64 = 1 << 30;

fn pool() -> &'static rayon::ThreadPool {
    static POOL: OnceLock<rayon::ThreadPool> = OnceLock::new();
    POOL.get_or_init(|| {
        rayon::ThreadPoolBuilder::new()
            .num_threads(READ_THREADS)
            .thread_name(|i| format!("river-record-read-{i}"))
            .build()
            .expect("start the record read pool")
    })
}

/// One read: `len` bytes of record file `name` from `offset`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Read {
    pub name: String,
    pub offset: u64,
    pub len: u64,
}

// A read's index and its bytes.
type Piece = (usize, Result<Vec<u8>, Error>);

pub struct Reader {
    directory: PathBuf,
    capacity: usize,
    files: Mutex<Files>,
}

#[derive(Default)]
struct Files {
    open: HashMap<String, (Arc<File>, u64)>,
    tick: u64,
}

impl Reader {
    /// `capacity` bounds the files kept open between reads.
    pub fn new(directory: impl Into<PathBuf>, capacity: usize) -> Reader {
        Reader {
            directory: directory.into(),
            capacity: capacity.max(1),
            files: Mutex::default(),
        }
    }

    pub fn directory(&self) -> &Path {
        &self.directory
    }

    fn file(&self, name: &str) -> Result<Arc<File>, Error> {
        {
            let mut files = self.files.lock().unwrap();
            files.tick += 1;
            let tick = files.tick;
            if let Some(entry) = files.open.get_mut(name) {
                entry.1 = tick;
                return Ok(entry.0.clone());
            }
        }
        // Opened outside the lock: on a shared file system an open costs
        // milliseconds, and other readers must not wait for it.
        let file = Arc::new(File::open(self.directory.join(segment_file(name)))?);
        let mut files = self.files.lock().unwrap();
        files.tick += 1;
        let tick = files.tick;
        let entry = files.open.entry(name.to_owned()).or_insert((file, tick));
        entry.1 = tick;
        let file = entry.0.clone();
        if files.open.len() > self.capacity {
            // Least recently used first; readers holding a file keep it open.
            let mut ticks: Vec<(u64, String)> = files
                .open
                .iter()
                .map(|(name, (_, tick))| (*tick, name.clone()))
                .collect();
            ticks.sort_unstable();
            let excess = files.open.len() - self.capacity;
            for (_, name) in ticks.into_iter().take(excess) {
                files.open.remove(&name);
            }
        }
        Ok(file)
    }

    /// Forget an open file, say after it was unlinked; reads in progress
    /// finish on their own handle.
    pub fn forget(&self, name: &str) {
        self.files.lock().unwrap().open.remove(name);
    }

    pub fn clear(&self) {
        self.files.lock().unwrap().open.clear();
    }

    /// Exactly `len` bytes from `offset`, failing on early end of file.
    pub fn read(&self, name: &str, offset: u64, len: u64) -> Result<Vec<u8>, Error> {
        let file = self.file(name)?;
        read_exact_at(&file, offset, len)
    }

    /// Every read, in order, run concurrently with nearby reads merged.
    pub fn read_many(&self, reads: &[Read]) -> Vec<Result<Vec<u8>, Error>> {
        self.read_many_with(reads, COALESCE_GAP, MAX_MERGED)
    }

    pub fn read_many_with(
        &self,
        reads: &[Read],
        gap: u64,
        max_merged: u64,
    ) -> Vec<Result<Vec<u8>, Error>> {
        if reads.is_empty() {
            return Vec::new();
        }
        let mut order: Vec<usize> = (0..reads.len()).collect();
        order.sort_unstable_by(|&a, &b| {
            (reads[a].name.as_str(), reads[a].offset)
                .cmp(&(reads[b].name.as_str(), reads[b].offset))
        });
        // Merged reads: (name, start, end, indices of the reads inside).
        let mut merged: Vec<(&str, u64, u64, Vec<usize>)> = Vec::new();
        for index in order {
            let read = &reads[index];
            let end = read.offset + read.len;
            if let Some(last) = merged.last_mut()
                && last.0 == read.name
                && read.offset <= last.2.saturating_add(gap)
                && end.max(last.2) - last.1 <= max_merged
            {
                last.2 = last.2.max(end);
                last.3.push(index);
                continue;
            }
            merged.push((read.name.as_str(), read.offset, end, vec![index]));
        }
        let pieces: Vec<Vec<Piece>> = pool().install(|| {
            merged
                .par_iter()
                .map(
                    |(name, start, end, indices)| match self.read(name, *start, end - start) {
                        Ok(data) => indices
                            .iter()
                            .map(|&i| {
                                let from = (reads[i].offset - start) as usize;
                                (i, Ok(data[from..from + reads[i].len as usize].to_vec()))
                            })
                            .collect(),
                        // One bad read must not fail its neighbours: retry alone.
                        Err(_) => indices
                            .iter()
                            .map(|&i| (i, self.read(&reads[i].name, reads[i].offset, reads[i].len)))
                            .collect(),
                    },
                )
                .collect()
        });
        let mut results: Vec<Option<Result<Vec<u8>, Error>>> =
            (0..reads.len()).map(|_| None).collect();
        for (i, result) in pieces.into_iter().flatten() {
            results[i] = Some(result);
        }
        results
            .into_iter()
            .map(|r| r.expect("every read has a result"))
            .collect()
    }
}

/// Run `f` over `items` on the read pool, in order.
pub fn parallel_map<T: Sync, R: Send>(items: &[T], f: impl Fn(&T) -> R + Sync + Send) -> Vec<R> {
    pool().install(|| items.par_iter().map(f).collect())
}

pub fn read_exact_at(file: &File, mut offset: u64, len: u64) -> Result<Vec<u8>, Error> {
    let mut data = vec![0u8; len as usize];
    let mut filled = 0usize;
    while (filled as u64) < len {
        let want = (len - filled as u64).min(READ_CHUNK) as usize;
        let got = file.read_at(&mut data[filled..filled + want], offset)?;
        if got == 0 {
            return Err(Error::invalid("checkpoint segment ended before its record"));
        }
        filled += got;
        offset += got as u64;
    }
    Ok(data)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Write;

    fn file(dir: &Path, name: &str, data: &[u8]) {
        let mut f = File::create(dir.join(segment_file(name))).unwrap();
        f.write_all(data).unwrap();
    }

    #[test]
    fn read_many_returns_each_read_in_order() {
        let dir = tempfile::tempdir().unwrap();
        let a = "a".repeat(32);
        let b = "b".repeat(32);
        let data: Vec<u8> = (0..=255u8).cycle().take(100_000).collect();
        file(dir.path(), &a, &data);
        file(dir.path(), &b, &data[..1000]);
        let reader = Reader::new(dir.path(), 1);
        let reads = vec![
            Read {
                name: a.clone(),
                offset: 90_000,
                len: 10,
            },
            Read {
                name: b.clone(),
                offset: 5,
                len: 7,
            },
            Read {
                name: a.clone(),
                offset: 3,
                len: 100,
            },
            Read {
                name: a.clone(),
                offset: 50,
                len: 100,
            },
            Read {
                name: b.clone(),
                offset: 990,
                len: 20,
            },
            Read {
                name: a.clone(),
                offset: 0,
                len: 0,
            },
        ];
        for (gap, max) in [(0, 1), (COALESCE_GAP, MAX_MERGED), (1 << 30, 1 << 30)] {
            let out = reader.read_many_with(&reads, gap, max);
            assert_eq!(out[0].as_ref().unwrap(), &data[90_000..90_010]);
            assert_eq!(out[1].as_ref().unwrap(), &data[5..12]);
            assert_eq!(out[2].as_ref().unwrap(), &data[3..103]);
            assert_eq!(out[3].as_ref().unwrap(), &data[50..150]);
            assert!(matches!(out[4], Err(Error::Invalid(_))));
            assert!(out[5].as_ref().unwrap().is_empty());
        }
    }

    #[test]
    fn evicted_or_unlinked_files_stay_readable_by_holders() {
        let dir = tempfile::tempdir().unwrap();
        let names: Vec<String> = (0..4).map(|i| format!("{i:032x}")).collect();
        for name in &names {
            file(dir.path(), name, name.as_bytes());
        }
        let reader = Reader::new(dir.path(), 2);
        for name in &names {
            assert_eq!(reader.read(name, 0, 32).unwrap(), name.as_bytes());
        }
        assert!(reader.files.lock().unwrap().open.len() <= 2);
        let held = reader.file(&names[3]).unwrap();
        std::fs::remove_file(dir.path().join(segment_file(&names[3]))).unwrap();
        assert_eq!(read_exact_at(&held, 0, 32).unwrap(), names[3].as_bytes());
    }
}
