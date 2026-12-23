use super::{DeferredConfig, LazyConfigResolver, MAX_CONFIG_LOADS, retry_delay};
use crate::interned_string::InternedString;
use std::{
    collections::HashMap,
    sync::{Arc, Weak, atomic::Ordering},
    time::{Duration, Instant},
};
use tokio::{
    runtime::Handle,
    sync::Notify,
    task::{AbortHandle, JoinSet},
};

#[cfg(all(test, not(feature = "custom_network_provider")))]
#[path = "__tests__/lazy_dynamic_config_refresh_worker_tests.rs"]
mod tests;

struct Refresh {
    config: Weak<DeferredConfig>,
    running: bool,
    retry_at: Option<Instant>,
}

struct Worker {
    runtime_id: tokio::runtime::Id,
    task: AbortHandle,
}

#[derive(Default)]
pub(super) struct RefreshQueue {
    pending: parking_lot::Mutex<HashMap<InternedString, Refresh>>,
    worker: parking_lot::Mutex<Option<Worker>>,
    changed: Notify,
}

impl RefreshQueue {
    pub(super) fn replace(&self, configs: Vec<(InternedString, Arc<DeferredConfig>)>) {
        let mut pending = self.pending.lock();
        let mut previous = std::mem::take(&mut *pending);
        for (name, config) in configs {
            let old = previous
                .remove(&name)
                .filter(|old| Weak::ptr_eq(&old.config, &Arc::downgrade(&config)));
            pending.insert(
                name,
                old.unwrap_or_else(|| Refresh {
                    config: Arc::downgrade(&config),
                    running: false,
                    retry_at: None,
                }),
            );
        }
        drop(pending);
        self.changed.notify_one();
    }

    pub(super) fn start(self: &Arc<Self>, resolver: &Arc<LazyConfigResolver>) {
        if resolver.closed.load(Ordering::Acquire) {
            return;
        }
        if let Ok(runtime) = resolver.runtime.get_handle() {
            self.start_on(resolver, &runtime, Instant::now() + Duration::from_secs(5));
        }
    }

    pub(super) fn start_on(
        self: &Arc<Self>,
        resolver: &Arc<LazyConfigResolver>,
        runtime: &Handle,
        deadline: Instant,
    ) {
        let Some(mut worker) = self.worker.try_lock_until(deadline) else {
            return;
        };
        if resolver.closed.load(Ordering::Acquire) {
            return;
        }
        if let Some(existing) = worker.as_ref() {
            if existing.runtime_id == runtime.id() && !existing.task.is_finished() {
                return;
            }
            existing.task.abort();
        }
        // A pre-fork reset drops the old executor. Keep the queue, but register
        // exactly one consumer on its replacement, including concurrent callers.
        let queue = Arc::clone(self);
        let weak_resolver = Arc::downgrade(resolver);
        let task = resolver.runtime.try_spawn_on_with_abort_handle(
            runtime,
            deadline,
            "lazy_dynamic_config_refresh",
            move |shutdown| async move {
                let mut tasks = JoinSet::new();
                loop {
                    let Some(resolver) = weak_resolver.upgrade() else {
                        break;
                    };
                    if resolver.closed.load(Ordering::Acquire) {
                        break;
                    }
                    let mut next_retry = None;
                    let mut work = Vec::new();
                    {
                        let mut pending = queue.pending.lock();
                        pending.retain(|_, entry| entry.config.upgrade().is_some());
                        for (name, entry) in pending.iter_mut() {
                            if entry.running {
                                continue;
                            }
                            if let Some(deadline) =
                                entry.retry_at.filter(|time| *time > Instant::now())
                            {
                                next_retry = Some(
                                    next_retry.map_or(deadline, |time: Instant| time.min(deadline)),
                                );
                                continue;
                            }
                            if tasks.len() + work.len() == MAX_CONFIG_LOADS {
                                continue;
                            }
                            let Some(config) = entry.config.upgrade() else {
                                continue;
                            };
                            entry.running = true;
                            work.push((name.clone(), config));
                        }
                    }
                    // No application callback, logging, or network operation runs under the queue lock.
                    for (name, config) in work {
                        let resolver = Arc::clone(&resolver);
                        let completion = RefreshCompletion {
                            queue: Arc::clone(&queue),
                            name: name.clone(),
                            config: Arc::downgrade(&config),
                            retry_at: None,
                            finished: false,
                        };
                        tasks.spawn(async move {
                            let mut completion = completion;
                            let (finished, retry_at) = resolver.refresh(&name, &config).await;
                            completion.finished = finished;
                            completion.retry_at = retry_at;
                        });
                    }
                    drop(resolver);
                    tokio::select! {
                        _ = shutdown.notified() => break,
                        _ = queue.changed.notified() => {},
                        _ = tasks.join_next(), if !tasks.is_empty() => {},
                        _ = async {
                            match next_retry {
                                Some(deadline) => tokio::time::sleep_until(deadline.into()).await,
                                None => std::future::pending::<()>().await,
                            }
                        } => {},
                    }
                }
                // Dropping JoinSet cancels refresh work; slots are never published into a newer revision.
            },
        );
        *worker = task.map(|task| Worker {
            runtime_id: runtime.id(),
            task,
        });
    }
}

struct RefreshCompletion {
    queue: Arc<RefreshQueue>,
    name: InternedString,
    config: Weak<DeferredConfig>,
    retry_at: Option<Instant>,
    finished: bool,
}

impl Drop for RefreshCompletion {
    fn drop(&mut self) {
        let mut pending = self.queue.pending.lock();
        if pending
            .get(&self.name)
            .is_some_and(|entry| Weak::ptr_eq(&entry.config, &self.config))
        {
            if self.finished {
                pending.remove(&self.name);
            } else if let Some(entry) = pending.get_mut(&self.name) {
                entry.running = false;
                entry.retry_at = Some(
                    self.retry_at
                        .unwrap_or_else(|| Instant::now() + retry_delay(1)),
                );
            }
        }
        drop(pending);
        self.queue.changed.notify_one();
    }
}
