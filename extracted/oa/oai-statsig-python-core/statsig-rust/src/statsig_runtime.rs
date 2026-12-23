use crate::StatsigErr;
use crate::statsig_global::StatsigGlobal;
use crate::statsig_options::{
    DEFAULT_SDK_RUNTIME_THREAD_COUNT, RuntimeThreadStartCallback, SDK_RUNTIME_THREAD_COUNT_ENV_VAR,
};
use crate::{log_d, log_e};
use arc_swap::ArcSwap;
use futures::future::join_all;
use parking_lot::Mutex;
use std::collections::HashMap;
use std::future::Future;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, OnceLock, Weak};
use std::time::{Duration, Instant};
use tokio::runtime::{Builder, Handle, Runtime};
use tokio::sync::Notify;
use tokio::task::{AbortHandle, JoinHandle};

const TAG: &str = stringify!(StatsigRuntime);

type OwnedRuntimeStarted = dyn Fn(&Handle, Instant) + Send + Sync;
// Snapshot updates avoid inheriting a locked listener registry across fork.
static OWNED_RUNTIME_LISTENERS: OnceLock<ArcSwap<Vec<OwnedRuntimeListener>>> = OnceLock::new();

#[derive(Clone)]
struct OwnedRuntimeListener {
    pid: u32,
    callback: Weak<OwnedRuntimeStarted>,
}

fn notify_owned_runtime_started(global: &Arc<StatsigGlobal>, runtime: &Handle, deadline: Instant) {
    if !Arc::ptr_eq(global, &StatsigGlobal::get()) {
        return;
    }
    let Some(listeners) = OWNED_RUNTIME_LISTENERS.get() else {
        return;
    };
    // The runtime lock is released before restarting work. A snapshot holds only
    // weak callbacks; one SDK cannot retain another SDK or its refresh state.
    // A child inherits this snapshot after fork, but must never restart work
    // registered by a parent SDK, even when an unrelated SDK creates its runtime.
    let callbacks = listeners.load_full();
    for callback in callbacks
        .iter()
        .filter(|listener| listener.pid == global.pid)
        .filter_map(|listener| listener.callback.upgrade())
    {
        callback(runtime, deadline);
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
struct TaskId {
    tag: String,
    tokio_id: tokio::task::Id,
}

pub struct StatsigRuntime {
    output_policy: crate::output_policy::OutputPolicy,
    spawned_tasks: Arc<Mutex<HashMap<TaskId, JoinHandle<()>>>>,
    shutdown_notify: Arc<Notify>,
    is_shutdown: AtomicBool,
    sdk_runtime_thread_count: Option<usize>,
    runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,
    prefer_owned_runtime: bool,
    external_runtime: OnceLock<Handle>,
    owned_runtime_started: OnceLock<Arc<OwnedRuntimeStarted>>,
}

impl StatsigRuntime {
    #[must_use]
    pub fn get_runtime() -> Arc<StatsigRuntime> {
        Self::get_runtime_with_thread_count(None)
    }

    #[must_use]
    pub fn get_runtime_with_thread_count(
        sdk_runtime_thread_count: Option<usize>,
    ) -> Arc<StatsigRuntime> {
        Self::get_runtime_with_options(sdk_runtime_thread_count, None)
    }

    #[must_use]
    pub fn get_runtime_with_options(
        sdk_runtime_thread_count: Option<usize>,
        runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,
    ) -> Arc<StatsigRuntime> {
        Self::get_runtime_with_options_and_owned_preference(
            sdk_runtime_thread_count,
            runtime_thread_start_callback,
            false,
        )
    }

    #[must_use]
    pub(crate) fn get_runtime_with_options_and_owned_preference(
        sdk_runtime_thread_count: Option<usize>,
        runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,
        force_owned_runtime: bool,
    ) -> Arc<StatsigRuntime> {
        create_runtime_if_required(
            sdk_runtime_thread_count,
            runtime_thread_start_callback.clone(),
            force_owned_runtime,
        );

        // Tokio only exposes worker-start hooks on Runtime::Builder. A caller's current runtime
        // cannot be retrofitted, so configuring the callback necessarily opts into the shared
        // Statsig-owned runtime.
        let prefer_owned_runtime = force_owned_runtime
            || sdk_runtime_thread_count.is_some()
            || runtime_thread_start_callback.is_some();

        Arc::new(StatsigRuntime {
            output_policy: crate::output_policy::OutputPolicy::current(),
            spawned_tasks: Arc::new(Mutex::new(HashMap::new())),
            shutdown_notify: Arc::new(Notify::new()),
            is_shutdown: AtomicBool::new(false),
            sdk_runtime_thread_count,
            runtime_thread_start_callback,
            prefer_owned_runtime,
            external_runtime: OnceLock::new(),
            owned_runtime_started: OnceLock::new(),
        })
    }

    pub(crate) fn on_owned_runtime_started(
        &self,
        callback: impl Fn(&Handle, Instant) + Send + Sync + 'static,
    ) {
        let output_policy = self.output_policy;
        let callback: Arc<OwnedRuntimeStarted> = Arc::new(move |runtime, deadline| {
            let _scope = output_policy.enter();
            callback(runtime, deadline);
        });
        if self
            .owned_runtime_started
            .set(Arc::clone(&callback))
            .is_ok()
        {
            let pid = StatsigGlobal::get().pid;
            OWNED_RUNTIME_LISTENERS
                .get_or_init(|| ArcSwap::from_pointee(Vec::new()))
                .rcu(|previous| {
                    let mut listeners = previous
                        .iter()
                        .filter(|listener| {
                            listener.pid == pid && listener.callback.strong_count() != 0
                        })
                        .cloned()
                        .collect::<Vec<_>>();
                    listeners.push(OwnedRuntimeListener {
                        pid,
                        callback: Arc::downgrade(&callback),
                    });
                    listeners
                });
        }
    }

    pub(crate) fn bind_external_runtime(&self, handle: Handle) {
        if !self.prefer_owned_runtime {
            let _ = self.external_runtime.set(handle);
        }
    }

    fn external_or_current_handle(&self) -> Option<Handle> {
        self.external_runtime.get().cloned().or_else(|| {
            if self.prefer_owned_runtime {
                return None;
            }
            Handle::try_current().ok()
        })
    }

    pub fn get_handle(&self) -> Result<Handle, StatsigErr> {
        if let Some(handle) = self.external_or_current_handle() {
            return Ok(handle);
        }

        let global = StatsigGlobal::get();
        let mut rt = global
            .tokio_runtime
            .try_lock_for(Duration::from_secs(5))
            .ok_or_else(|| StatsigErr::LockFailure("Failed to lock tokio runtime".to_string()))?;
        let created = rt.is_none();
        let handle = self
            .get_or_create_owned_handle(&mut rt)
            .expect("Failed to create a tokio Runtime");
        drop(rt);
        if created {
            notify_owned_runtime_started(&global, &handle, Instant::now() + Duration::from_secs(5));
        }
        Ok(handle)
    }

    fn get_or_create_owned_handle(
        &self,
        slot: &mut Option<Arc<Runtime>>,
    ) -> std::io::Result<Handle> {
        let rt = match slot {
            Some(rt) => rt,
            None => slot.insert(Arc::new(try_create_new_runtime_with_options(
                self.sdk_runtime_thread_count,
                self.runtime_thread_start_callback.clone(),
            )?)),
        };
        Ok(rt.handle().clone())
    }

    pub(crate) async fn try_prepare_owned_runtime(
        self: Arc<Self>,
        budget: Duration,
    ) -> Option<tokio::runtime::Id> {
        let global = StatsigGlobal::get();
        if let Some(rt) = global.tokio_runtime.try_lock()?.as_ref() {
            return Some(rt.handle().id());
        }
        // Only cold startup needs a temporary thread. The caller's blocking pool
        // may be saturated, and Local refresh must continue if setup fails.
        let deadline = Instant::now() + budget;
        let (ready, result) = tokio::sync::oneshot::channel();
        std::thread::Builder::new()
            .spawn(move || {
                let mut slot = global.tokio_runtime.try_lock()?;
                if ready.is_closed() || Instant::now() >= deadline {
                    return None;
                }
                let created = slot.is_none();
                let handle = self.get_or_create_owned_handle(&mut slot).ok()?;
                drop(slot);
                if created {
                    notify_owned_runtime_started(&global, &handle, deadline);
                }
                ready.send(handle.id()).ok()
            })
            .ok()?;
        tokio::time::timeout_at(deadline.into(), result)
            .await
            .ok()?
            .ok()
    }

    pub(crate) fn try_get_owned_runtime_handle(deadline: Instant) -> Option<Handle> {
        let global = StatsigGlobal::get();
        let runtime = global.tokio_runtime.try_lock_until(deadline)?;
        runtime.as_ref().map(|runtime| runtime.handle().clone())
    }

    pub(crate) fn try_get_or_create_owned_runtime_handle(
        self: &Arc<Self>,
        deadline: Instant,
    ) -> Option<Handle> {
        self.try_get_or_create_owned_runtime_handle_in(StatsigGlobal::get(), deadline)
    }

    fn try_get_or_create_owned_runtime_handle_in(
        self: &Arc<Self>,
        global: Arc<StatsigGlobal>,
        deadline: Instant,
    ) -> Option<Handle> {
        let slot = global.tokio_runtime.try_lock_until(deadline)?;
        if let Some(runtime) = slot.as_ref() {
            return Some(runtime.handle().clone());
        }
        drop(slot);
        if Instant::now() >= deadline || self.is_shutdown.load(Ordering::Acquire) {
            return None;
        }

        // Python's pre-fork hook clears the owned runtime in the parent too.
        // Recreate it off the caller thread: construction may outlast the sync
        // budget, but receiving the handle shares the original admission deadline.
        let runtime = Arc::clone(self);
        let output_policy = crate::output_policy::OutputPolicy::current();
        let (ready, result) = std::sync::mpsc::sync_channel(1);
        std::thread::Builder::new()
            .name("statsig-runtime-start".into())
            .spawn(move || {
                let _scope = output_policy.enter();
                let mut slot = global.tokio_runtime.try_lock_until(deadline)?;
                if Instant::now() >= deadline || runtime.is_shutdown.load(Ordering::Acquire) {
                    return None;
                }
                // Concurrent callers may already have installed a replacement.
                // Preserve the SDK's worker count and thread-start callback.
                let created = slot.is_none();
                let handle = runtime.get_or_create_owned_handle(&mut slot).ok()?;
                drop(slot);
                if created {
                    notify_owned_runtime_started(&global, &handle, deadline);
                }
                ready.send(handle).ok()
            })
            .ok()?;
        result
            .recv_timeout(deadline.saturating_duration_since(Instant::now()))
            .ok()
    }

    /// Charge shutdown registration to the same deadline as the lookup.
    pub(crate) fn try_spawn_on<F>(
        &self,
        runtime: &Handle,
        deadline: Instant,
        tag: &'static str,
        task: F,
    ) -> bool
    where
        F: Future<Output = ()> + Send + 'static,
    {
        self.try_spawn_on_with_abort_handle(runtime, deadline, tag, move |_| task)
            .is_some()
    }

    pub(crate) fn try_spawn_on_with_abort_handle<F, Fut>(
        &self,
        runtime: &Handle,
        deadline: Instant,
        tag: &'static str,
        task: F,
    ) -> Option<AbortHandle>
    where
        F: FnOnce(Arc<Notify>) -> Fut + Send + 'static,
        Fut: Future<Output = ()> + Send + 'static,
    {
        let mut tasks = self.spawned_tasks.try_lock_until(deadline)?;
        if self.is_shutdown.load(Ordering::Acquire) {
            return None;
        }

        let output_policy = crate::output_policy::OutputPolicy::current();
        let spawned_tasks = self.spawned_tasks.clone();
        let shutdown = Arc::clone(&self.shutdown_notify);
        // Hold the registry until insertion so immediate completion cannot leave a stale handle.
        let handle = runtime.spawn(output_policy.scope(async move {
            let task_id = tokio::task::id();
            let _remove = scopeguard::guard((), move |()| {
                remove_join_handle_with_id(spawned_tasks, tag.to_owned(), &task_id);
            });
            task(shutdown).await;
        }));
        let abort_handle = handle.abort_handle();
        tasks.insert(
            TaskId {
                tag: tag.to_owned(),
                tokio_id: handle.id(),
            },
            handle,
        );
        Some(abort_handle)
    }

    #[cfg(all(test, not(feature = "custom_network_provider")))]
    pub(crate) fn with_task_registry_locked_for_testing<T>(&self, run: impl FnOnce() -> T) -> T {
        let _guard = self.spawned_tasks.lock();
        run()
    }

    pub fn get_num_active_tasks(&self) -> usize {
        match self.spawned_tasks.try_lock_for(Duration::from_secs(5)) {
            Some(lock) => lock.len(),
            None => {
                log_e!(TAG, "Failed to lock spawned tasks for get_num_active_tasks");
                0
            }
        }
    }

    pub fn shutdown(&self) {
        let _output_scope = self.output_policy.enter();
        self.is_shutdown.store(true, Ordering::Release);
        self.shutdown_notify.notify_waiters();

        match self.spawned_tasks.try_lock_for(Duration::from_secs(5)) {
            Some(mut lock) => {
                for (_, task) in lock.drain() {
                    task.abort();
                }
            }
            None => {
                log_e!(TAG, "Failed to lock spawned tasks for shutdown");
            }
        }
    }

    pub fn spawn<F, Fut>(&self, tag: &str, task: F) -> Result<tokio::task::Id, StatsigErr>
    where
        F: FnOnce(Arc<Notify>) -> Fut + Send + 'static,
        Fut: Future<Output = ()> + Send + 'static,
    {
        let tag_string = tag.to_string();
        let shutdown_notify = self.shutdown_notify.clone();
        let spawned_tasks = self.spawned_tasks.clone();
        // Capture the scheduling client's policy before crossing the task boundary. The
        // wrapper also scopes cancellation cleanup; a shared instance ID cannot supply it.
        let output_policy = crate::output_policy::OutputPolicy::current();

        log_d!(TAG, "Spawning task {}", tag);

        let handle = self.get_handle()?.spawn(output_policy.scope(async move {
            let task_id = tokio::task::id();
            log_d!(TAG, "Executing task {}.{}", tag_string, task_id);
            task(shutdown_notify).await;
            remove_join_handle_with_id(spawned_tasks, tag_string, &task_id);
        }));

        Ok(self.insert_join_handle(tag, handle))
    }

    pub async fn await_tasks_with_tag(&self, tag: &str) {
        let mut handles = Vec::new();

        match self.spawned_tasks.try_lock_for(Duration::from_secs(5)) {
            Some(mut lock) => {
                let keys: Vec<TaskId> = lock.keys().cloned().collect();
                for key in &keys {
                    if key.tag == tag {
                        let removed = if let Some(handle) = lock.remove(key) {
                            handle
                        } else {
                            log_e!(TAG, "No running task found for tag {}", tag);
                            continue;
                        };

                        handles.push(removed);
                    }
                }
            }
            None => {
                log_e!(TAG, "Failed to lock spawned tasks for await_tasks_with_tag");
                return;
            }
        };

        join_all(handles).await;
    }

    pub async fn await_join_handle(
        &self,
        tag: &str,
        handle_id: &tokio::task::Id,
    ) -> Result<(), StatsigErr> {
        let task_id = TaskId {
            tag: tag.to_string(),
            tokio_id: *handle_id,
        };

        let handle = match self.spawned_tasks.try_lock_for(Duration::from_secs(5)) {
            Some(mut lock) => match lock.remove(&task_id) {
                Some(handle) => handle,
                None => {
                    return Err(StatsigErr::ThreadFailure(
                        "No running task found".to_string(),
                    ));
                }
            },
            None => {
                log_e!(TAG, "Failed to lock spawned tasks for await_join_handle");
                return Err(StatsigErr::ThreadFailure(
                    "Failed to lock spawned tasks".to_string(),
                ));
            }
        };

        handle
            .await
            .map_err(|e| StatsigErr::ThreadFailure(e.to_string()))?;

        Ok(())
    }

    pub fn get_running_task_ids(&self) -> Vec<(String, String)> {
        let tasks = match self.spawned_tasks.try_lock_for(Duration::from_secs(5)) {
            Some(lock) => lock,
            None => {
                log_e!(TAG, "Failed to lock spawned tasks for get_running_task_ids");
                return Vec::new();
            }
        };

        tasks
            .keys()
            .map(|key| (key.tag.clone(), key.tokio_id.to_string()))
            .collect()
    }

    fn insert_join_handle(&self, tag: &str, handle: JoinHandle<()>) -> tokio::task::Id {
        let handle_id = handle.id();
        let task_id = TaskId {
            tag: tag.to_string(),
            tokio_id: handle_id,
        };

        match self.spawned_tasks.try_lock_for(Duration::from_secs(5)) {
            Some(mut lock) => {
                lock.insert(task_id, handle);
            }
            None => {
                log_e!(TAG, "Failed to lock spawned tasks for insert_join_handle");
            }
        }

        handle_id
    }
}

pub fn create_new_runtime() -> Runtime {
    create_new_runtime_with_thread_count(None)
}

pub fn create_new_runtime_with_thread_count(sdk_runtime_thread_count: Option<usize>) -> Runtime {
    create_new_runtime_with_options(sdk_runtime_thread_count, None)
}

fn create_new_runtime_with_options(
    sdk_runtime_thread_count: Option<usize>,
    runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,
) -> Runtime {
    try_create_new_runtime_with_options(sdk_runtime_thread_count, runtime_thread_start_callback)
        .expect("Failed to create a tokio Runtime")
}

fn try_create_new_runtime_with_options(
    sdk_runtime_thread_count: Option<usize>,
    runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,
) -> std::io::Result<Runtime> {
    let worker_threads = get_runtime_thread_count(sdk_runtime_thread_count);

    #[cfg(not(target_family = "wasm"))]
    {
        let mut builder = Builder::new_multi_thread();
        builder
            .worker_threads(worker_threads)
            .thread_name("statsig")
            .enable_all();
        if let Some(callback) = runtime_thread_start_callback {
            builder.on_thread_start(move || callback());
        }
        builder.build()
    }

    #[cfg(target_family = "wasm")]
    return Builder::new_current_thread()
        .thread_name("statsig")
        .enable_all()
        .build();
}

fn get_runtime_thread_count(sdk_runtime_thread_count: Option<usize>) -> usize {
    match sdk_runtime_thread_count {
        Some(count) if count > 0 => count,
        _ => std::env::var(SDK_RUNTIME_THREAD_COUNT_ENV_VAR)
            .ok()
            .and_then(|value| value.parse::<usize>().ok())
            .filter(|count| *count > 0)
            .unwrap_or(DEFAULT_SDK_RUNTIME_THREAD_COUNT),
    }
}

fn remove_join_handle_with_id(
    spawned_tasks: Arc<Mutex<HashMap<TaskId, JoinHandle<()>>>>,
    tag: String,
    handle_id: &tokio::task::Id,
) {
    let task_id = TaskId {
        tag,
        tokio_id: *handle_id,
    };

    match spawned_tasks.try_lock_for(Duration::from_secs(5)) {
        Some(mut lock) => {
            lock.remove(&task_id);
        }
        None => {
            log_e!(
                TAG,
                "Failed to lock spawned tasks for remove_join_handle_with_id"
            );
        }
    }
}

fn create_runtime_if_required(
    sdk_runtime_thread_count: Option<usize>,
    runtime_thread_start_callback: Option<RuntimeThreadStartCallback>,
    force_owned_runtime: bool,
) {
    if !force_owned_runtime
        && sdk_runtime_thread_count.is_none()
        && runtime_thread_start_callback.is_none()
        && Handle::try_current().is_ok()
    {
        log_d!(TAG, "External tokio runtime found");
        return;
    }

    let global = StatsigGlobal::get();
    let mut lock = global
        .tokio_runtime
        .try_lock_for(Duration::from_secs(5))
        .expect("Failed to lock owned tokio runtime");

    match lock.as_ref() {
        Some(_) => {
            log_d!(TAG, "Existing StatsigGlobal tokio runtime found");
        }
        None => {
            log_d!(TAG, "Creating new tokio runtime for StatsigGlobal");
            let rt = Arc::new(create_new_runtime_with_options(
                sdk_runtime_thread_count,
                runtime_thread_start_callback,
            ));
            let handle = rt.handle().clone();
            lock.replace(rt);
            drop(lock);
            notify_owned_runtime_started(&global, &handle, Instant::now() + Duration::from_secs(5));
        }
    };
}

impl Drop for StatsigRuntime {
    fn drop(&mut self) {
        self.shutdown();

        // let opt_inner = match self.inner_runtime.lock() {
        //     Ok(mut inner_runtime) => inner_runtime.take(),
        //     Err(e) => {
        //         log_e!(TAG, "Failed to lock inner runtime {}", e);
        //         None
        //     }
        // };

        // let inner = match opt_inner {
        //     Some(inner) => inner,
        //     None => {
        //         log_d!(TAG, "Runtime owned by tokio");
        //         return;
        //     }
        // };

        // if Arc::strong_count(&inner) > 1 {
        //     // Another instance is still using the Runtime, so we can't drop it
        //     return;
        // }

        // if tokio::runtime::Handle::try_current().is_err() {
        //     println!("Not inside the Tokio runtime. Will automatically drop(inner).");
        //     // Not inside the Tokio runtime. Will automatically drop(inner).
        //     return;
        // }

        // log_w!(TAG, "Attempt to shutdown runtime from inside runtime");
        // std::thread::spawn(move || {
        //     println!("Dropping inner runtime from outside the Tokio runtime");
        //     // We should not drop from inside the runtime, but in the odd case we do,
        //     // moving inner to a new thread will prevent a panic
        //     drop(inner);
        // });
    }
}

#[cfg(test)]
#[path = "statsig_runtime_nonblocking_tests.rs"]
mod nonblocking_tests;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[cfg(not(target_family = "wasm"))]
    fn creates_runtime_with_configured_worker_count() {
        let runtime = create_new_runtime_with_thread_count(Some(2));

        assert_eq!(runtime.metrics().num_workers(), 2);
    }

    #[test]
    #[cfg(not(target_family = "wasm"))]
    fn calls_thread_start_callback_for_each_worker() {
        use std::sync::mpsc;

        let (sender, receiver) = mpsc::channel();
        let callback = Arc::new(move || {
            sender
                .send(std::thread::current().name().map(str::to_owned))
                .expect("thread start callback receiver should still exist");
        });

        let runtime = create_new_runtime_with_options(Some(2), Some(callback));
        let thread_names = (0..2)
            .map(|_| {
                receiver
                    .recv_timeout(Duration::from_secs(5))
                    .expect("thread start callback should run for every worker")
            })
            .collect::<Vec<_>>();

        assert_eq!(thread_names, vec![Some("statsig".to_string()); 2]);
        drop(runtime);
    }

    #[test]
    #[cfg(not(target_family = "wasm"))]
    fn externally_bound_runtime_preserves_explicit_owned_runtime_preference() {
        let external = create_new_runtime_with_thread_count(Some(1));
        let owned = StatsigRuntime::get_runtime_with_thread_count(Some(1));

        owned.bind_external_runtime(external.handle().clone());

        assert!(
            owned.external_runtime.get().is_none(),
            "an explicitly configured SDK runtime must not be replaced by a scoped host runtime"
        );
    }
}
