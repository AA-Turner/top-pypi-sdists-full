use std::sync::{Arc, OnceLock};

use parking_lot::Mutex;

#[cfg(target_arch = "x86_64")]
mod sha_ni;

const TAPE_WIDTH: usize = 8;
const MIN_BYTES: usize = 128 * 1024;
const MAX_BYTES: usize = 1024 * 1024;

struct Job {
    body: Arc<Vec<u8>>,
    digest: OnceLock<[u8; 32]>,
}

#[derive(Clone, Copy)]
enum Backend {
    #[cfg(target_arch = "x86_64")]
    ShaNi(sha_ni::ShaNi),
    Tape,
}

impl Backend {
    fn detect() -> Self {
        #[cfg(target_arch = "x86_64")]
        if let Some(cpu) = sha_ni::ShaNi::detect() {
            return Self::ShaNi(cpu);
        }
        Self::Tape
    }

    fn hash_ready(self, waiting: &mut Vec<Arc<Job>>) {
        match self {
            #[cfg(target_arch = "x86_64")]
            Self::ShaNi(cpu) => hash_ready(waiting, |inputs| cpu.hash(inputs)),
            Self::Tape => hash_ready::<TAPE_WIDTH>(waiting, |inputs| {
                let mut output = [[0; 32]; TAPE_WIDTH];
                tape_sha256::hash_many(&inputs, &mut output);
                output
            }),
        }
    }
}

/// Only bodies already holding a download slot and byte permit can enter this
/// queue. Each caller yields at most once, even for an incomplete batch.
pub(super) struct HashBatch {
    backend: Backend,
    waiting: Mutex<Vec<Arc<Job>>>,
}

impl HashBatch {
    pub(super) fn new() -> Self {
        Self {
            backend: Backend::detect(),
            waiting: Mutex::default(),
        }
    }

    pub(super) async fn try_batch(&self, body: &Arc<Vec<u8>>) -> Option<[u8; 32]> {
        if !(MIN_BYTES..=MAX_BYTES).contains(&body.len()) {
            return None;
        }

        let job = {
            // If another thread is hashing, do independent work instead.
            let mut waiting = self.waiting.try_lock()?;
            let job = Arc::new(Job {
                body: Arc::clone(body),
                digest: OnceLock::new(),
            });
            waiting.push(Arc::clone(&job));
            self.backend.hash_ready(&mut waiting);
            job
        };

        // Unregister before releasing the caller's permits, including when a
        // deadline cancels the download. No background task retains the body.
        let pending = scopeguard::guard(&job, |job| {
            if job.digest.get().is_none() {
                self.waiting.lock().retain(|other| !Arc::ptr_eq(job, other));
            }
        });
        if pending.digest.get().is_none() {
            tokio::task::yield_now().await;
        }
        // A concurrent batch can finish while removal is waiting for the lock.
        drop(pending);
        job.digest.get().copied()
    }
}

fn hash_ready<const WIDTH: usize>(
    waiting: &mut Vec<Arc<Job>>,
    hash: impl FnOnce([&[u8]; WIDTH]) -> [[u8; 32]; WIDTH],
) {
    if waiting.len() < WIDTH {
        return;
    }
    // At most MAX_DOWNLOAD_CONCURRENCY (16) jobs. Keep the longest lane
    // within 25% of the shortest so one outlier cannot stall a whole batch.
    waiting.sort_unstable_by_key(|job| job.body.len());
    let Some(start) = waiting
        .windows(WIDTH)
        .position(|group| group[WIDTH - 1].body.len() * 4 <= group[0].body.len() * 5)
    else {
        return;
    };
    let jobs = &waiting[start..start + WIDTH];
    let inputs: [&[u8]; WIDTH] = std::array::from_fn(|i| jobs[i].body.as_slice());
    let output = hash(inputs);
    for (job, digest) in waiting.drain(start..start + WIDTH).zip(output) {
        let _ = job.digest.set(digest);
    }
}

#[cfg(test)]
#[path = "__tests__/batch_sha256_tests.rs"]
mod tests;
