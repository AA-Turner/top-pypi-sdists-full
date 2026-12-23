use super::LazyConfigResolver;
use crate::{Statsig, StatsigOptions, statsig_global::StatsigGlobal};
use rusty_fork::rusty_fork_test;
use std::sync::{Arc, Barrier};

fn start_concurrently(resolver: &Arc<LazyConfigResolver>) -> (tokio::runtime::Id, tokio::task::Id) {
    let barrier = Arc::new(Barrier::new(8));
    let threads = (0..8)
        .map(|_| {
            let resolver = Arc::clone(resolver);
            let barrier = Arc::clone(&barrier);
            std::thread::spawn(move || {
                barrier.wait();
                resolver.refreshes.start(&resolver);
                let worker = resolver.refreshes.worker.lock();
                let worker = worker.as_ref().unwrap();
                assert!(!worker.task.is_finished());
                (worker.runtime_id, worker.task.id())
            })
        })
        .collect::<Vec<_>>();
    let workers = threads
        .into_iter()
        .map(|thread| thread.join().unwrap())
        .collect::<Vec<_>>();
    assert!(
        workers.iter().all(|worker| *worker == workers[0]),
        "duplicate refresh workers"
    );
    workers[0]
}

rusty_fork_test! {
    #[test]
    fn refresh_worker_restarts_once_per_runtime_and_stays_stopped_after_shutdown() {
        let sdk = Statsig::new("secret-refresh-worker", Some(Arc::new(StatsigOptions {
            enable_lazy_load_dc_to_lazy_load: Some(true),
            sdk_runtime_thread_count: Some(1),
            disable_all_logging: Some(true),
            disable_disk_access: Some(true),
            ..Default::default()
        })));
        let store = sdk.get_context().spec_store;
        let resolver = store.lazy_config_resolver.as_ref().unwrap();
        let first = start_concurrently(resolver);
        StatsigGlobal::reset();
        assert!(resolver.refreshes.worker.lock().as_ref().unwrap().task.is_finished());
        let second = start_concurrently(resolver);
        assert_ne!(first.0, second.0);
        assert_ne!(first.1, second.1);
        assert_eq!(start_concurrently(resolver), second);

        resolver.shutdown();
        StatsigGlobal::reset();
        resolver.refreshes.start(resolver);
        assert!(resolver.refreshes.worker.lock().as_ref().unwrap().task.is_finished());
        assert!(StatsigGlobal::get().tokio_runtime.lock().is_none(), "shutdown recreated an executor");
    }
}
