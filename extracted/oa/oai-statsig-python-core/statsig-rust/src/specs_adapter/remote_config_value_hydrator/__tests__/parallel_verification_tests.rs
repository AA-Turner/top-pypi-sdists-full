use super::super::tests::{DeadlineProvider, valid_metadata};
use super::*;
use crate::networking::retry::INITIALIZATION_DEADLINE;
use futures::FutureExt;
use rusty_fork::rusty_fork_test;
use std::time::Duration;
use tokio::runtime::Builder;
use url::Url;

fn download(body: &[u8]) -> (Arc<DeadlineProvider>, RemoteValueReference) {
    let digest = lowercase_hex(&Sha256::digest(body));
    let url = format!("http://localhost/v1/dynamic_config_value/{digest}");
    let provider = DeadlineProvider::new(url.clone(), body);
    provider.healthy_ready.notify_one();
    let reference = RemoteValueReference {
        download_url: Url::parse(&url).unwrap(),
        metadata: valid_metadata(digest, body.len() as u64),
        occurrences: 1,
    };
    (provider, reference)
}

const FLAG: &str = "parallel_remote_value_verification";

fn options(flags: &[&str]) -> crate::StatsigOptions {
    crate::StatsigOptions {
        experimental_flags: Some(flags.iter().map(|name| (*name).to_owned()).collect()),
        ..Default::default()
    }
}

// Isolate the process-wide semaphores from other SDK tests.
rusty_fork_test! {
    #[test]
    fn only_opted_in_large_downloads_wait_for_verification_capacity() {
        let mut body = vec![b' '; PARALLEL_VERIFICATION_MIN_BYTES];
        body[0] = b'0';
        let (provider, reference) = download(&body);
        let (small, small_reference) = download(&body[..body.len() - 1]);

        let enabled = [
            provider.hydrator().with_options(&options(&[FLAG])),
            provider.hydrator().with_options(&options(&["remote_config_batch_sha256", FLAG])),
        ];
        let inline = [
            provider.hydrator(),
            provider.hydrator().with_options(&Default::default()),
            provider.hydrator().with_options(&options(&[])),
            provider.hydrator().with_options(&options(&["PARALLEL_REMOTE_VALUE_VERIFICATION"])),
        ];
        let small_hydrator = small.hydrator().with_options(&options(&[FLAG]));
        Builder::new_current_thread().enable_all().build().unwrap().block_on(async {
            let held = GLOBAL_VERIFICATION_SLOTS.try_acquire_many(2).unwrap();
            for hydrator in inline {
                provider.healthy_ready.notify_one();
                let result = hydrator.download_one(&reference, None).now_or_never().unwrap();
                assert_eq!(result.unwrap().bytes().as_slice(), body);
            }
            assert!(small_hydrator.download_one(&small_reference, None).now_or_never().unwrap().is_ok());
            tokio::time::pause();
            for hydrator in &enabled {
                provider.healthy_ready.notify_one();
                let deadline = tokio::time::Instant::now() + Duration::from_secs(1);
                let err = INITIALIZATION_DEADLINE
                    .scope(deadline, hydrator.download_one(&reference, None))
                    .await
                    .unwrap_err();
                assert_eq!(HydrationFailureReason::from_error(&err), Some(HydrationFailureReason::TotalTimeout));
                assert!(hydrator.in_flight_downloads().is_empty());
            }
            tokio::time::resume();
            drop(held);
            provider.healthy_ready.notify_one();
            assert_eq!(enabled[0].download_one(&reference, None).await.unwrap().bytes().as_slice(), body);

            let attempts = provider.starts.load(Ordering::Relaxed);
            let mut corrupt = reference;
            corrupt.metadata = valid_metadata("0".repeat(64), body.len() as u64);
            provider.healthy_ready.notify_one();
            let err = enabled[1].download_one(&corrupt, None).await.unwrap_err();
            assert_eq!(HydrationFailureReason::from_error(&err), Some(HydrationFailureReason::ChecksumMismatch));
            assert_eq!(provider.starts.load(Ordering::Relaxed), attempts + 1);
        });
    }

    #[test]
    fn cancelling_queued_checks_frees_capacity_for_another_runtime() {
        let busy = Builder::new_current_thread()
            .enable_all()
            .max_blocking_threads(1)
            .build()
            .unwrap();
        let (release, wait) = std::sync::mpsc::channel();
        let blocker = busy.spawn_blocking(move || wait.recv_timeout(Duration::from_secs(10)));
        let mut body = vec![b' '; PARALLEL_VERIFICATION_MIN_BYTES];
        body[0] = b'0';
        let (provider, reference) = download(&body);
        let hydrators = [(); 2].map(|_| provider.hydrator().with_options(&options(&[FLAG])));

        busy.block_on(async {
            let mut queued = hydrators
                .each_ref()
                .map(|hydrator| Box::pin(hydrator.download_one(&reference, None)));
            for download in &mut queued {
                provider.healthy_ready.notify_one();
                assert!(futures::poll!(download).is_pending());
            }
            assert_eq!(GLOBAL_VERIFICATION_SLOTS.available_permits(), 0);
            drop(queued);
            assert_eq!(GLOBAL_VERIFICATION_SLOTS.available_permits(), 2);
            assert_eq!(GLOBAL_DOWNLOAD_SLOTS.available_permits(), MAX_DOWNLOAD_CONCURRENCY);
            assert_eq!(GLOBAL_DOWNLOAD_BYTES.available_permits(), MAX_IN_FLIGHT_HYDRATION_BYTES);
        });

        Builder::new_current_thread().enable_all().build().unwrap().block_on(async {
            provider.healthy_ready.notify_one();
            let result = tokio::time::timeout(
                Duration::from_secs(5),
                hydrators[0].download_one(&reference, None),
            ).await.unwrap();
            assert_eq!(result.unwrap().bytes().as_slice(), body);
        });
        release.send(()).unwrap();
        busy.block_on(blocker).unwrap().unwrap();
    }

    #[test]
    fn cancelled_verification_keeps_admission_until_worker_exits() {
        Builder::new_current_thread().enable_all().build().unwrap().block_on(async {
            let (started, running) = tokio::sync::oneshot::channel();
            let (release, wait) = std::sync::mpsc::channel();
            let permits = Arc::new((
                GLOBAL_DOWNLOAD_SLOTS.try_acquire_many(2).unwrap(),
                GLOBAL_DOWNLOAD_BYTES.try_acquire_many(1024).unwrap(),
            ));
            let mut work = Box::pin(verify_in_worker(&permits, move || {
                started.send(()).unwrap();
                wait.recv_timeout(Duration::from_secs(5)).unwrap();
                let metadata = valid_metadata(lowercase_hex(&Sha256::digest(b"0")), 1);
                Ok(VerifiedBody::for_test(b"0", &metadata))
            }));
            assert!(futures::poll!(&mut work).is_pending());
            running.await.unwrap();
            drop(work);
            drop(permits);
            assert_eq!(GLOBAL_VERIFICATION_SLOTS.available_permits(), 1);
            assert_eq!(GLOBAL_DOWNLOAD_SLOTS.available_permits(), MAX_DOWNLOAD_CONCURRENCY - 2);
            assert_eq!(GLOBAL_DOWNLOAD_BYTES.available_permits(), MAX_IN_FLIGHT_HYDRATION_BYTES - 1024);
            release.send(()).unwrap();
            let _slots = GLOBAL_VERIFICATION_SLOTS.acquire_many(2).await.unwrap();
            assert_eq!(GLOBAL_DOWNLOAD_SLOTS.available_permits(), MAX_DOWNLOAD_CONCURRENCY);
            assert_eq!(GLOBAL_DOWNLOAD_BYTES.available_permits(), MAX_IN_FLIGHT_HYDRATION_BYTES);
        });
    }
}

#[cfg(feature = "remote_config_batch_sha256")]
rusty_fork_test! {
    #[test]
    fn batching_completes_before_waiting_for_a_worker() {
        let body = Arc::new(vec![b'0'; PARALLEL_VERIFICATION_MIN_BYTES]);
        let (provider, reference) = download(&body);
        let hydrator = provider.hydrator().with_options(&options(&[FLAG, "remote_config_batch_sha256"]));
        let batch = hydrator.hash_batch.as_ref().unwrap();

        Builder::new_current_thread().enable_all().build().unwrap().block_on(async {
            let held = GLOBAL_VERIFICATION_SLOTS.try_acquire_many(2).unwrap();
            // The eighth input completes a batch on both four- and eight-wide backends.
            let mut peers = Box::pin(futures::future::join_all((0..7).map(|_| batch.try_batch(&body))));
            assert!(futures::poll!(&mut peers).is_pending());
            let mut download = Box::pin(hydrator.download_one(&reference, None));
            assert!(futures::poll!(&mut download).is_pending());
            let expected = Some(body_sha256(&body));
            assert_eq!(peers.await, vec![expected; 7]);

            // A valid batch digest must not bypass the worker's JSON check.
            drop(held);
            let error = download.await.unwrap_err();
            assert_eq!(HydrationFailureReason::from_error(&error), Some(HydrationFailureReason::InvalidJson));
        });
    }
}
