//! Opt-in process-memory benchmarks of SDK publication and replay with synthetic IDs.

use super::{IdListMetadata, IdListUpdate, IdListsUpdateListener};
use crate::StatsigOptions;
use crate::sdk_event_emitter::SdkEventEmitter;
use crate::spec_store::{SpecStore, SpecStoreData};
use crate::statsig_runtime::StatsigRuntime;
use serde_json::json;
use std::collections::HashMap;
use std::hint::black_box;
use std::io::{self, Write};
use std::sync::Arc;
use std::time::Instant;

fn key(mut value: usize) -> String {
    const ALPHABET: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut bytes = [b'A'; 8];
    for byte in &mut bytes {
        *byte = ALPHABET[value & 63];
        value >>= 6;
    }
    String::from_utf8(bytes.to_vec()).unwrap()
}

fn metadata(index: usize) -> IdListMetadata {
    IdListMetadata {
        name: format!("synthetic-{index}"),
        url: format!("https://unused.invalid/synthetic-{index}"),
        file_id: Some("synthetic-generation-1".into()),
        size: 0,
        creation_time: 1,
    }
}

fn emit_checkpoint(phase: &str, elapsed_ms: f64, counts: &[usize], requested_format: &str) {
    println!(
        "ID_LIST_BENCH {}",
        json!({
            "phase": phase,
            "requested_format": requested_format,
            "elapsed_ms": elapsed_ms,
            "pid": std::process::id(),
            "lists": counts.len(),
            "memberships": counts.iter().sum::<usize>(),
        })
    );
    io::stdout().flush().unwrap();
    let mut input = String::new();
    assert!(io::stdin().read_line(&mut input).unwrap() > 0);
}

fn check_snapshot(data: &SpecStoreData, counts: &[usize], generation: usize, sparse: usize) {
    assert_eq!(data.id_lists.len(), counts.len());
    for (index, count) in counts.iter().copied().enumerate() {
        let list = &data.id_lists[&metadata(index).name];
        assert_eq!(list.ids.len(), count);
        let changed = usize::from(generation > 0) + usize::from(generation > 1 && index == sparse);
        assert_eq!(list.ids.contains(&key(0)), changed == 0);
        assert_eq!(list.ids.contains(&key(count)), changed > 0);
        assert_eq!(list.ids.contains(&key(count + 1)), changed > 1);
        if count > 1 {
            assert_eq!(list.ids.contains(&key(1)), changed < 2);
        }
        assert!(!list.ids.contains(&key(count + 2)));
    }
}

fn updates(
    counts: &[usize],
    initial: bool,
    sparse: Option<usize>,
) -> HashMap<String, IdListUpdate> {
    counts
        .iter()
        .copied()
        .enumerate()
        .map(|(index, count)| {
            let metadata = metadata(index);
            let raw_changeset = if initial {
                let mut body = String::with_capacity(count * 10);
                for id in 0..count {
                    body.push('+');
                    body.push_str(&key(id));
                    body.push('\n');
                }
                Some(body)
            } else if sparse.is_none() || sparse == Some(index) {
                let offset = usize::from(sparse.is_some());
                Some(format!("+{}\n-{}\n", key(count + offset), key(offset)))
            } else {
                // The real listener takes a complete manifest. Unchanged lists
                // must stay present with no changeset or they would be removed.
                None
            };
            (
                metadata.name.clone(),
                IdListUpdate {
                    new_metadata: metadata,
                    raw_changeset,
                },
            )
        })
        .collect()
}

#[test]
#[ignore = "large opt-in memory benchmark; requires external checkpoint driver"]
fn id_list_memory_benchmark() {
    run_benchmark(false);
}

#[test]
#[ignore = "large opt-in memory benchmark; requires external checkpoint driver"]
fn id_list_elias_fano_memory_benchmark() {
    run_benchmark(true);
}

fn run_benchmark(enable_id_list_elias_fano: bool) {
    let path = std::env::var("STATSIG_ID_LIST_BENCH_COUNTS").expect("counts file required");
    let counts: Vec<usize> = std::fs::read_to_string(path)
        .unwrap()
        .split_whitespace()
        .map(|item| item.parse().unwrap())
        .collect();
    assert!(!counts.is_empty() && counts.iter().all(|count| *count >= 2));
    let sparse = counts
        .iter()
        .enumerate()
        .max_by_key(|(_, count)| *count)
        .unwrap()
        .0;
    let store = SpecStore::new(
        "synthetic-memory-benchmark",
        "synthetic-memory-benchmark".into(),
        StatsigRuntime::get_runtime_with_thread_count(Some(1)),
        Arc::new(SdkEventEmitter::default()),
        Some(&StatsigOptions {
            enable_id_list_elias_fano: Some(enable_id_list_elias_fano),
            ..Default::default()
        }),
    );
    let requested_format = if enable_id_list_elias_fano {
        "private_elias_fano"
    } else {
        "private_hash"
    };
    let checkpoint =
        |phase, elapsed_ms| emit_checkpoint(phase, elapsed_ms, &counts, requested_format);
    checkpoint("empty", 0.0);

    let started = Instant::now();
    store.did_receive_id_list_updates(updates(&counts, true, None));
    let build_ms = started.elapsed().as_secs_f64() * 1000.0;
    check_snapshot(&store.load_data(), &counts, 0, sparse);
    checkpoint("steady", build_ms);

    let initial = store.load_data();
    let started = Instant::now();
    store.did_receive_id_list_updates(updates(&counts, false, None));
    let update_ms = started.elapsed().as_secs_f64() * 1000.0;
    check_snapshot(&initial, &counts, 0, sparse);
    check_snapshot(&store.load_data(), &counts, 1, sparse);
    checkpoint("all_updated_old_pinned", update_ms);
    drop(initial);
    checkpoint("all_updated_released", 0.0);

    let before_sparse = store.load_data();
    let started = Instant::now();
    store.did_receive_id_list_updates(updates(&counts, false, Some(sparse)));
    let sparse_ms = started.elapsed().as_secs_f64() * 1000.0;
    check_snapshot(&before_sparse, &counts, 1, sparse);
    check_snapshot(&store.load_data(), &counts, 2, sparse);
    checkpoint("sparse_updated_old_pinned", sparse_ms);
    drop(before_sparse);
    checkpoint("sparse_updated_released", 0.0);

    // Precompute keys so the measured lookup loop measures membership checks,
    // not identifier formatting. Every list gets both a hit and a miss.
    let queries: Vec<_> = counts
        .iter()
        .map(|count| (key(*count), key(*count + 2)))
        .collect();
    let repeats = std::env::var("STATSIG_ID_LIST_BENCH_LOOKUPS")
        .map_or(10_000, |value| value.parse::<usize>().unwrap());
    let data = store.load_data();
    let lists: Vec<_> = (0..counts.len())
        .map(|i| &data.id_lists[&metadata(i).name])
        .collect();
    let started = Instant::now();
    let mut hits = 0;
    for _ in 0..repeats {
        for (list, (present, absent)) in lists.iter().zip(&queries) {
            hits += usize::from(black_box(list.ids.contains(black_box(present))));
            hits += usize::from(black_box(list.ids.contains(black_box(absent))));
        }
    }
    assert_eq!(hits, repeats * lists.len());
    let lookup_ms = started.elapsed().as_secs_f64() * 1000.0;
    checkpoint("lookup", lookup_ms);

    // Spread probes over the actual tables instead of revisiting one hot bucket.
    // Key preparation is outside the timer and after the steady memory phases.
    drop(queries);
    let distributed: Vec<Vec<(String, String)>> = counts
        .iter()
        .map(|count| {
            (0..512)
                .map(|index| {
                    let present = if *count > 2 {
                        2 + (index * 104_729) % (count - 2)
                    } else {
                        *count
                    };
                    (key(present), key(count + 2 + index))
                })
                .collect()
        })
        .collect();
    let distributed_repeats = (repeats / 512).max(1);
    let started = Instant::now();
    let mut hits = 0;
    for _ in 0..distributed_repeats {
        for (list, queries) in lists.iter().zip(&distributed) {
            for (present, absent) in queries {
                hits += usize::from(black_box(list.ids.contains(black_box(present))));
                hits += usize::from(black_box(list.ids.contains(black_box(absent))));
            }
        }
    }
    assert_eq!(hits, distributed_repeats * lists.len() * 512);
    let lookup_ms = started.elapsed().as_secs_f64() * 1000.0;
    checkpoint("lookup_distributed", lookup_ms);
    black_box(data);
}

/// Replay four million exact-ID additions, followed by a configurable number of removals.
/// Override size and width with STATSIG_ID_LIST_BENCH_ADDS and STATSIG_ID_LIST_BENCH_KEY_BYTES.
/// Run each case in a fresh process so a previous list cannot inflate peak RSS.
///
/// ```sh
/// for deletes in 0 1 1000000; do
///     STATSIG_ID_LIST_BENCH_DELETES=$deletes cargo test --release --lib \
///         -p oai-statsig-rust --features testing cold_file_replay -- --ignored --nocapture
/// done
/// ```
#[cfg(any(target_os = "linux", target_os = "macos"))]
#[test]
#[ignore = "measures process peak RSS for one large cold replay"]
fn cold_file_replay() {
    use super::{IdList, IdListEncoding, IdListIds};
    use crate::hashing::IdListFingerprintWidth as Width;
    use base64::{Engine, prelude::BASE64_STANDARD_NO_PAD};
    use sha2::{Digest, Sha256};

    fn peak_rss_bytes() -> u64 {
        let mut usage = std::mem::MaybeUninit::<libc::rusage>::uninit();
        // SAFETY: getrusage initializes the supplied struct on success.
        let peak = unsafe {
            assert_eq!(libc::getrusage(libc::RUSAGE_SELF, usage.as_mut_ptr()), 0);
            usage.assume_init().ru_maxrss as u64
        };
        peak * if cfg!(target_os = "linux") { 1024 } else { 1 }
    }

    let setting = |name, default| {
        std::env::var(format!("STATSIG_ID_LIST_BENCH_{name}"))
            .map_or(default, |s| s.parse::<usize>().expect(name))
    };
    let adds = setting("ADDS", 4_000_000);
    let deletes = setting("DELETES", 1);
    assert!(adds > 0 && deletes <= adds);
    let key_bytes = setting("KEY_BYTES", 18);
    let width = Width::ALL
        .iter()
        .copied()
        .find(|width| width.bytes() == key_bytes)
        .expect("STATSIG_ID_LIST_BENCH_KEY_BYTES must be 6, 8, 16, or 18");

    let append_key = |out: &mut String, ordinal: usize| {
        // Permute the first eight alphanumeric characters so input order is
        // unrelated to bucket order, even for an exact-ID file.
        let mut id = *b"user-01234567abcdefghijklmnop";
        const ALPHABET: &[u8; 62] =
            b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
        let mut n = ordinal as u128 * 6_364_136_223_846_793_005;
        for byte in id[5..13].iter_mut().rev() {
            *byte = ALPHABET[(n % 62) as usize];
            n /= 62;
        }
        match width {
            Width::Bits48 => out.push_str(std::str::from_utf8(&id[5..13]).unwrap()),
            Width::Bits144 => out.push_str(std::str::from_utf8(&id[5..]).unwrap()),
            Width::Bits64 | Width::Bits128 => {
                BASE64_STANDARD_NO_PAD.encode_string(&Sha256::digest(id)[..key_bytes], out)
            }
        }
    };
    let record_bytes = (8 * key_bytes).div_ceil(6) + 2;
    let mut file = String::with_capacity((adds + deletes) * record_bytes);
    for (op, count) in [('+', adds), ('-', deletes)] {
        for i in 0..count {
            file.push(op);
            append_key(&mut file, i);
            file.push('\n');
        }
    }
    let file_bytes = file.len();
    let mut list = IdList {
        metadata: metadata(0),
        ids: Arc::new(IdListIds::with_key_width(width)),
    };
    let update = IdListUpdate {
        new_metadata: metadata(0),
        raw_changeset: Some(file),
    };

    let buffered_peak = peak_rss_bytes();
    let started = Instant::now();
    list.apply_update_with_encoding(IdListEncoding::EliasFano, update);
    let replay_ms = started.elapsed().as_secs_f64() * 1000.0;
    let replay_peak = peak_rss_bytes();

    assert_eq!(list.ids.len(), adds - deletes);
    if width != Width::Bits48 && adds > deletes {
        list.ids.assert_packed_width(Some(width));
    }
    for i in [0, deletes.saturating_sub(1), deletes, adds - 1, adds] {
        let mut probe = String::new();
        append_key(&mut probe, i);
        assert_eq!(list.ids.contains(&probe), (deletes..adds).contains(&i));
    }
    println!(
        "ID_LIST_BENCH {}",
        json!({
            "adds": adds, "deletes": deletes, "key_bytes": key_bytes, "file_bytes": file_bytes,
            "replay_ms": replay_ms, "peak_rss_with_file_buffered_bytes": buffered_peak,
            "peak_rss_through_replay_bytes": replay_peak,
        })
    );
}

/// Worker for benchmarking/eager_id_list_init.py. The controller owns the HTTP
/// fixture so its response bodies and request counters are outside worker RSS.
#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
#[ignore = "requires the loopback fixture and a fresh worker process"]
async fn eager_id_list_init_benchmark() {
    use crate::{Statsig, StatsigBootstrapSpecsAdapter};

    let specs = json!({
        "time": 1, "has_updates": true, "feature_gates": {}, "dynamic_configs": {},
        "layer_configs": {}, "condition_map": {}, "experiment_to_layer": {},
        "response_format": "dcs-v2"
    });
    let compact = std::env::var("BENCH_ENCODING").unwrap() == "ef";
    let options = StatsigOptions {
        enable_id_list_elias_fano: Some(compact),
        id_lists_url: Some(std::env::var("BENCH_MANIFEST_URL").unwrap()),
        id_list_init_build_concurrency: std::env::var("BENCH_BUILD_LIMIT")
            .ok()
            .map(|s| s.parse().unwrap()),
        specs_adapter: Some(Arc::new(StatsigBootstrapSpecsAdapter::new(
            specs.to_string(),
        ))),
        disable_country_lookup: Some(true),
        disable_all_logging: Some(true),
        use_third_party_ua_parser: Some(false),
        ..StatsigOptions::default()
    };
    let sdk = Statsig::new("secret-local-benchmark", Some(Arc::new(options)));
    let start = Instant::now();
    let details = sdk.initialize_with_details().await.unwrap();
    let elapsed_ms = start.elapsed().as_secs_f64() * 1_000.0;
    assert!(
        details.init_success && details.is_id_list_ready == Some(true),
        "{details:?}"
    );

    let lists = sdk.get_context().spec_store.load_data();
    let expected: Vec<(usize, String, String)> =
        serde_json::from_str(&std::env::var("BENCH_EXPECTED").unwrap()).unwrap();
    assert_eq!(lists.id_lists.len(), expected.len());
    for (index, (count, first, last)) in expected.iter().enumerate() {
        let list = &lists.id_lists[&format!("list-{index}")];
        assert_eq!(list.metadata.size, (count * 10) as u64);
        assert_eq!(list.metadata.file_id.as_deref(), Some("initial"));
        assert_eq!(list.ids.has_compact_base(), compact, "list-{index}");
        assert_eq!(list.ids.len(), *count);
        assert!(list.ids.contains(first) && list.ids.contains(last));
        assert!(!list.ids.contains("missing!"));
    }
    println!("EAGER_INIT_MS={elapsed_ms:.3}");
    sdk.shutdown().await.unwrap();
}
