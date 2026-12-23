use super::*;
use futures::{StreamExt, future::join_all, poll, stream};
use sha2::{Digest, Sha256};

fn buffers(width: usize) -> Vec<Arc<Vec<u8>>> {
    // Distinct messages, full-block counts and padding lengths, out of size order.
    [321, 120, 0, 191, 247, 128, 1, 64][..width]
        .iter()
        .enumerate()
        .map(|(i, n)| Arc::new(vec![i as u8; MIN_BYTES + n]))
        .collect()
}

#[test]
fn batching_requires_an_exact_flag_on_each_instance() {
    let adapter = |flags| {
        let options = crate::StatsigOptions {
            experimental_flags: flags,
            ..Default::default()
        };
        crate::StatsigHttpSpecsAdapter::new("hydration", Some(&options), None)
    };
    let enabled = adapter(Some(
        ["other".into(), "remote_config_batch_sha256".into()].into(),
    ));
    for flags in [
        None,
        Some(Default::default()),
        Some(["other".into()].into()),
        Some(["REMOTE_CONFIG_BATCH_SHA256".into()].into()),
        Some(["remote_config_batch_sha256=1".into()].into()),
    ] {
        let disabled = adapter(flags);
        assert!(disabled.remote_config_value_hydrator().hash_batch.is_none());
        assert!(enabled.remote_config_value_hydrator().hash_batch.is_some());
    }
}

#[cfg(target_arch = "x86_64")]
#[test]
fn sha_ni_matches_individual_hashes_across_block_and_padding_boundaries() {
    let Some(cpu) = sha_ni::ShaNi::detect() else {
        return;
    };
    let data: Vec<_> = (0..MAX_BYTES + 4).map(|i| (i ^ (i >> 8)) as u8).collect();
    for lengths in [
        [0, 1, 55, 56],
        [63, 64, 65, 128],
        [64; 4],
        [
            MIN_BYTES + 55,
            MIN_BYTES + 120,
            MIN_BYTES + 191,
            MIN_BYTES + 256,
        ],
        [MAX_BYTES, MAX_BYTES - 1, MAX_BYTES - 8, MAX_BYTES - 9],
    ] {
        let inputs = std::array::from_fn(|i| &data[i..i + lengths[i]]);
        assert_eq!(
            cpu.hash(inputs),
            inputs.map(|input| <[u8; 32]>::from(Sha256::digest(input)))
        );
    }
}

#[tokio::test]
async fn ready_bodies_get_their_own_digest() {
    check_batch(Backend::Tape, TAPE_WIDTH).await;
    #[cfg(target_arch = "x86_64")]
    if sha_ni::ShaNi::detect().is_some() {
        // Exercise actual dispatch. The eight-body backend cannot fill here.
        check_batch(Backend::detect(), 4).await;
    }
}

async fn check_batch(backend: Backend, width: usize) {
    let batch = HashBatch {
        backend,
        waiting: Mutex::default(),
    };
    let mut bodies = buffers(width);
    // The downloader polls a bounded FuturesUnordered, not a task per body.
    let results = stream::iter(&bodies)
        .map(|body| {
            let batch = &batch;
            async move { (body, batch.try_batch(body).await) }
        })
        .buffer_unordered(width)
        .collect::<Vec<_>>()
        .await;
    assert_eq!(results.len(), width);
    for (body, digest) in results {
        assert_eq!(digest, Some(Sha256::digest(body.as_slice()).into()));
    }
    assert!(batch.waiting.lock().is_empty());

    bodies[0] = Arc::new(vec![0; MAX_BYTES]);
    let results = join_all(bodies.iter().map(|b| batch.try_batch(b))).await;
    assert_eq!(results, vec![None; width]);
    assert!(batch.waiting.lock().is_empty());
}

#[tokio::test]
async fn unmatched_bodies_yield_once_and_ineligible_bodies_never_wait() {
    let batch = HashBatch::new();
    let single = Arc::new(vec![42; MIN_BYTES]);
    let mut digest = Box::pin(batch.try_batch(&single));
    assert!(poll!(&mut digest).is_pending());
    assert_eq!(poll!(&mut digest), std::task::Poll::Ready(None));
    for size in [MIN_BYTES - 1, MAX_BYTES + 1] {
        let body = Arc::new(vec![42; size]);
        assert_eq!(
            poll!(Box::pin(batch.try_batch(&body))),
            std::task::Poll::Ready(None)
        );
    }
    assert!(batch.waiting.lock().is_empty());
}

#[tokio::test]
async fn cancellation_releases_the_waiting_body() {
    let batch = HashBatch::new();
    let body = Arc::new(vec![0; MIN_BYTES]);
    let mut pending = Box::pin(batch.try_batch(&body));
    assert!(poll!(&mut pending).is_pending());
    assert_eq!(batch.waiting.lock().len(), 1);
    drop(pending);
    assert!(batch.waiting.lock().is_empty());
    assert_eq!(Arc::strong_count(&body), 1);
}
