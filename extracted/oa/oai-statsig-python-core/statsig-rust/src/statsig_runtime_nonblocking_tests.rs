use super::StatsigRuntime;
use rusty_fork::rusty_fork_test;
use std::future::{pending, ready};
use std::time::{Duration, Instant};
use tokio::sync::oneshot;

#[test]
fn bounded_cold_runtime_creation_preserves_options_and_shares_the_replacement() {
    use crate::statsig_global::StatsigGlobal;
    use std::sync::{Arc, Barrier, mpsc};

    let mut runtime = StatsigRuntime::get_runtime();
    let (started, starts) = mpsc::channel();
    let options = Arc::get_mut(&mut runtime).unwrap();
    options.sdk_runtime_thread_count = Some(2);
    options.runtime_thread_start_callback = Some(Arc::new(move || {
        started.send(()).unwrap();
    }));
    // Use an isolated empty slot rather than resetting other tests' runtimes.
    let global = Arc::new(StatsigGlobal {
        tokio_runtime: Default::default(),
        pid: std::process::id(),
    });
    let barrier = Arc::new(Barrier::new(8));
    let callers = (0..8)
        .map(|_| {
            let (runtime, global, barrier) = (
                Arc::clone(&runtime),
                Arc::clone(&global),
                Arc::clone(&barrier),
            );
            std::thread::spawn(move || {
                barrier.wait();
                runtime
                    .try_get_or_create_owned_runtime_handle_in(
                        global,
                        Instant::now() + Duration::from_secs(2),
                    )
                    .unwrap()
                    .id()
            })
        })
        .collect::<Vec<_>>();
    let ids = callers
        .into_iter()
        .map(|thread| thread.join().unwrap())
        .collect::<Vec<_>>();
    assert!(ids.iter().all(|id| *id == ids[0]));
    for _ in 0..2 {
        starts.recv_timeout(Duration::from_secs(2)).unwrap();
    }
    assert!(starts.try_recv().is_err());
    assert_eq!(
        global
            .tokio_runtime
            .lock()
            .as_ref()
            .unwrap()
            .metrics()
            .num_workers(),
        2
    );
    assert_eq!(
        runtime
            .try_get_or_create_owned_runtime_handle_in(Arc::clone(&global), Instant::now())
            .unwrap()
            .id(),
        ids[0],
    );
}

#[test]
fn cold_runtime_creation_respects_expired_and_contended_deadlines() {
    use crate::statsig_global::StatsigGlobal;
    use std::sync::Arc;

    let runtime = StatsigRuntime::get_runtime();
    let global = Arc::new(StatsigGlobal {
        tokio_runtime: Default::default(),
        pid: std::process::id(),
    });
    assert!(
        runtime
            .try_get_or_create_owned_runtime_handle_in(Arc::clone(&global), Instant::now())
            .is_none()
    );
    let slot = global.tokio_runtime.lock();
    assert!(slot.is_none());
    let began = Instant::now();
    assert!(
        runtime
            .try_get_or_create_owned_runtime_handle_in(
                Arc::clone(&global),
                began + Duration::from_millis(5)
            )
            .is_none()
    );
    assert!(began.elapsed() < Duration::from_millis(100));
    drop(slot);
    assert!(
        runtime
            .try_get_or_create_owned_runtime_handle_in(
                global,
                Instant::now() + Duration::from_secs(2)
            )
            .is_some()
    );
}

#[tokio::test]
async fn busy_task_registration_stops_at_the_callers_deadline() {
    let runtime = StatsigRuntime::get_runtime();
    let handle = tokio::runtime::Handle::current();
    let (sent, received) = oneshot::channel();
    {
        let _tasks = runtime.spawned_tasks.lock();
        let deadline = Instant::now() + Duration::from_millis(5);
        assert!(
            !runtime.try_spawn_on(&handle, deadline, "test", async move {
                sent.send(()).unwrap();
            })
        );
        assert!(Instant::now() >= deadline);
    }
    assert!(received.await.is_err());
    assert_eq!(runtime.get_num_active_tasks(), 0);
}

#[tokio::test]
async fn shutdown_cancels_nonblocking_work_and_rejects_new_tasks() {
    let runtime = StatsigRuntime::get_runtime();
    let handle = tokio::runtime::Handle::current();
    let (started, start) = oneshot::channel();
    let (cancelled, cancel) = oneshot::channel();
    assert!(
        runtime.try_spawn_on(&handle, Instant::now(), "test", async move {
            let _cancel = scopeguard::guard(cancelled, |signal| {
                let _ = signal.send(());
            });
            started.send(()).unwrap();
            pending::<()>().await;
        })
    );

    let timeout = Duration::from_secs(5);
    tokio::time::timeout(timeout, start).await.unwrap().unwrap();
    runtime.shutdown();
    tokio::time::timeout(timeout, cancel)
        .await
        .unwrap()
        .unwrap();

    assert!(!runtime.try_spawn_on(&handle, Instant::now(), "test", ready(())));
    assert_eq!(runtime.get_num_active_tasks(), 0);
}

rusty_fork_test! {
    #[test]
    fn unrelated_disabled_sdk_does_not_notify_inherited_runtime_listeners() {
        use super::{OWNED_RUNTIME_LISTENERS, OwnedRuntimeListener};
        use crate::{Statsig, StatsigOptions, statsig_global::StatsigGlobal};
        use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};

        // Isolate the global registry and runtime, then model the listener
        // snapshot inherited after fork using a different registration PID.
        let inherited_calls = Arc::new(AtomicUsize::new(0));
        let inherited = StatsigRuntime::get_runtime();
        inherited.on_owned_runtime_started({
            let calls = Arc::clone(&inherited_calls);
            move |_, _| { calls.fetch_add(1, Ordering::SeqCst); }
        });
        let registry = OWNED_RUNTIME_LISTENERS.get().unwrap();
        let inherited_pid = std::process::id().wrapping_add(1);
        registry.rcu(|previous| {
            previous.iter().map(|listener| OwnedRuntimeListener {
                pid: inherited_pid,
                callback: listener.callback.clone(),
            }).collect::<Vec<_>>()
        });
        StatsigGlobal::reset();
        let unrelated = Statsig::new("secret-disabled", Some(Arc::new(StatsigOptions {
            enable_lazy_load_dc_to_lazy_load: Some(false),
            disable_network: Some(true),
            disable_all_logging: Some(true),
            disable_disk_access: Some(true),
            ..Default::default()
        })));
        assert_eq!(inherited_calls.load(Ordering::SeqCst), 0);

        // New registrations discard inherited callbacks. Same-process runtime
        // resets still notify live registrations, preserving parent recovery.
        let current_calls = Arc::new(AtomicUsize::new(0));
        let current = StatsigRuntime::get_runtime();
        current.on_owned_runtime_started({
            let calls = Arc::clone(&current_calls);
            move |_, _| { calls.fetch_add(1, Ordering::SeqCst); }
        });
        assert!(registry.load().iter().all(|listener| listener.pid == std::process::id()));
        StatsigGlobal::reset();
        current.get_handle().unwrap();
        assert_eq!(current_calls.load(Ordering::SeqCst), 1);
        assert_eq!(inherited_calls.load(Ordering::SeqCst), 0);
        drop(unrelated);
    }
}
