//! Keep the SDK's shared runtime local to the current process.
//! After fork, concurrent callers in the child must agree on one replacement
//! for the inherited runtime state. Preload in a single-threaded parent and
//! construct SDKs in the children.

use crate::log_d;
use arc_swap::{ArcSwap, Guard};
use parking_lot::Mutex;
use std::sync::{Arc, OnceLock};
use tokio::runtime::Runtime;

const TAG: &str = "StatsigGlobal";

static ONCE: OnceLock<ArcSwap<StatsigGlobal>> = OnceLock::new();

pub struct StatsigGlobal {
    pub tokio_runtime: Mutex<Option<Arc<Runtime>>>,
    pub pid: u32,
}

impl StatsigGlobal {
    pub fn get() -> Arc<StatsigGlobal> {
        let ptr = ONCE.get_or_init(|| ArcSwap::from_pointee(StatsigGlobal::new()));

        let current = ptr.load_full();
        if current.pid != current_pid() {
            return Self::reset_after_fork(ptr, current);
        }

        current
    }

    fn reset_after_fork(ptr: &ArcSwap<Self>, inherited: Arc<Self>) -> Arc<Self> {
        let child = Arc::new(Self::new());
        let previous = ptr.compare_and_swap(&inherited, Arc::clone(&child));
        if Arc::ptr_eq(&previous, &inherited) {
            // Dropping an inherited Tokio runtime can deadlock on a parent thread's lock.
            std::mem::forget(inherited);
            child
        } else {
            Guard::into_inner(previous)
        }
    }

    pub fn reset() {
        let mut did_init = false;

        let ptr = ONCE.get_or_init(|| {
            did_init = true;
            ArcSwap::from_pointee(StatsigGlobal::new())
        });

        if did_init {
            return;
        }

        let current = ptr.load_full();
        if current.pid != current_pid() {
            Self::reset_after_fork(ptr, current);
            return;
        }
        drop(current);

        log_d!(TAG, "Resetting StatsigGlobal");
        let previous = ptr.swap(Arc::new(StatsigGlobal::new()));
        #[cfg(not(feature = "custom_network_provider"))]
        crate::networking::providers::reset_pooled_transport(&previous);
        // Release cached clients before dropping their runtime, including before a planned fork.
        drop(previous);
    }

    fn new() -> Self {
        Self {
            tokio_runtime: Mutex::new(None),
            pid: current_pid(),
        }
    }
}

#[inline]
fn current_pid() -> u32 {
    #[cfg(not(target_family = "wasm"))]
    return std::process::id();

    #[cfg(target_family = "wasm")]
    return 0;
}

#[cfg(test)]
mod tests;
