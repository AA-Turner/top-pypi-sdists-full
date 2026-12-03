use super::StatsigRuntime;
use std::future::{pending, ready};
use std::time::{Duration, Instant};
use tokio::sync::oneshot;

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
