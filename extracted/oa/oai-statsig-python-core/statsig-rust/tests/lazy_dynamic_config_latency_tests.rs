//! Opt-in, real-HTTP fixture measurements for a proposed 100 ms lazy DC budget.
//! Run the ignored benchmark in release mode; there are no timing assertions in CI.
//! The getter is allowed to finish so budget misses are not mistaken for success.
#![cfg(all(feature = "testing", not(feature = "custom_network_provider")))]

mod utils;

use serde::Serialize;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use statsig_rust::{DynamicConfigEvaluationOptions, Statsig, StatsigOptions, StatsigUser};
use std::{
    fmt::Write as _,
    sync::{
        Arc,
        atomic::{AtomicUsize, Ordering},
    },
    time::{Duration, Instant},
};
use tokio::{
    io::{AsyncReadExt, AsyncWriteExt},
    net::TcpListener,
};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs},
    mock_event_logging_adapter::MockEventLoggingAdapter,
    mock_specs_adapter::MockSpecsAdapter,
};

const BUDGET_MS: f64 = 100.0;
const MAX_BYTES: usize = 10 * 1024 * 1024;

#[derive(Clone, Copy, Debug, Serialize)]
struct Link {
    name: &'static str,
    response_delay_ms: u64,
    megabits_per_second: u64,
}

const LINKS: [Link; 3] = [
    Link {
        name: "loopback",
        response_delay_ms: 0,
        megabits_per_second: 0,
    },
    Link {
        name: "25ms_1gbps",
        response_delay_ms: 25,
        megabits_per_second: 1000,
    },
    Link {
        name: "25ms_100mbps",
        response_delay_ms: 25,
        megabits_per_second: 100,
    },
];

struct Fixture {
    blob: Blob,
    wire: Vec<u8>,
    expected: Value,
    decoded_bytes: usize,
    compression: &'static str,
}

fn text_bytes(length: usize, state: &mut u64) -> String {
    (0..length)
        .map(|_| {
            *state ^= *state << 13;
            *state ^= *state >> 7;
            *state ^= *state << 17;
            (b'a' + (*state % 26) as u8) as char
        })
        .collect()
}

fn fixture(bytes: usize, shape: &str, compression: &'static str) -> Fixture {
    assert!((1024..=MAX_BYTES).contains(&bytes));
    let mut state = 0x9e3779b97f4a7c15_u64 ^ bytes as u64;
    let mut body = match shape {
        "string" => r#"{"answer":42,"payload":""#.to_owned(),
        "records" => {
            let mut body = r#"{"answer":42,"entries":["#.to_owned();
            for id in 0_usize.. {
                let row = format!(
                    r#"{{"id":{id},"enabled":{},"weight":{},"label":"{}"}}"#,
                    id.is_multiple_of(2),
                    id % 100,
                    text_bytes(48, &mut state)
                );
                // Reserve the comma and closing array/padding field before adding a row.
                if body.len() + usize::from(id > 0) + row.len() + r#"],"padding":""#.len() + 2
                    > bytes
                {
                    break;
                }
                if id > 0 {
                    body.push(',');
                }
                body.push_str(&row);
            }
            body.push_str(r#"],"padding":""#);
            body
        }
        _ => panic!("unknown fixture shape"),
    };
    body.push_str(&text_bytes(bytes - body.len() - 2, &mut state));
    body.push_str("\"}");
    assert_eq!(body.len(), bytes);
    let expected = serde_json::from_str(&body).unwrap();
    let body = body.into_bytes();
    let wire = match compression {
        "none" => body.clone(),
        "zstd" => zstd::stream::encode_all(body.as_slice(), 3).unwrap(),
        _ => panic!("unknown fixture compression"),
    };
    let mut sha = String::with_capacity(64);
    for byte in Sha256::digest(&body) {
        write!(sha, "{byte:02x}").unwrap();
    }
    Fixture {
        blob: Blob {
            path: format!("/v1/dynamic_config_value/{sha}"),
            sha,
            body,
        },
        wire,
        expected,
        decoded_bytes: bytes,
        compression,
    }
}

struct FixtureServer {
    origin: String,
    requests: Arc<AtomicUsize>,
    task: tokio::task::JoinHandle<()>,
}

impl Drop for FixtureServer {
    fn drop(&mut self) {
        self.task.abort();
    }
}

impl FixtureServer {
    async fn start(fixture: &Fixture, link: Link) -> Self {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let origin = format!("http://{}", listener.local_addr().unwrap());
        let body = fixture.wire.clone();
        let encoding_header = if fixture.compression == "zstd" {
            "Content-Encoding: zstd\r\n"
        } else {
            ""
        };
        let request_prefix = format!("GET {} ", fixture.blob.path);
        let mut config = fixture.blob.config(Some("lazy"), 1);
        config["remoteConfigMetadata"]["compression"] = json!(fixture.compression);
        let specs = dcs([(CONFIG_NAME, config)], 1).to_string();
        let requests = Arc::new(AtomicUsize::new(0));
        let count = Arc::clone(&requests);
        let task = tokio::spawn(async move {
            loop {
                let (mut stream, _) = listener.accept().await.unwrap();
                stream.set_nodelay(true).unwrap();
                let mut request = Vec::new();
                let mut buffer = [0; 4096];
                while !request.windows(4).any(|bytes| bytes == b"\r\n\r\n") {
                    let read = stream.read(&mut buffer).await.unwrap();
                    assert!(read > 0 && request.len() < 16 * 1024);
                    request.extend_from_slice(&buffer[..read]);
                }
                if !request.starts_with(request_prefix.as_bytes()) {
                    // Binding benchmarks initialize through this local DCS endpoint.
                    // Control requests and event flushing stay outside getter timing.
                    let headers_end =
                        request.windows(4).position(|b| b == b"\r\n\r\n").unwrap() + 4;
                    let headers = String::from_utf8_lossy(&request[..headers_end]);
                    let content_length = headers
                        .lines()
                        .find_map(|line| {
                            let (name, value) = line.split_once(':')?;
                            name.eq_ignore_ascii_case("content-length")
                                .then(|| value.trim().parse::<usize>().unwrap())
                        })
                        .unwrap_or(0);
                    let response = if headers.starts_with("GET /v2/download_config_specs") {
                        specs.clone()
                    } else if headers.starts_with("GET /__requests ") {
                        count.load(Ordering::SeqCst).to_string()
                    } else if headers.starts_with("POST /v1/get_id_lists ") {
                        "{}".to_owned()
                    } else if headers.starts_with("POST /v1/log_event") {
                        r#"{"success":true}"#.to_owned()
                    } else {
                        panic!(
                            "unexpected fixture request: {}",
                            headers.lines().next().unwrap()
                        );
                    };
                    while request.len() < headers_end + content_length {
                        let read = stream.read(&mut buffer).await.unwrap();
                        assert!(read > 0);
                        request.extend_from_slice(&buffer[..read]);
                    }
                    let header = format!(
                        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                        response.len()
                    );
                    stream.write_all(header.as_bytes()).await.unwrap();
                    stream.write_all(response.as_bytes()).await.unwrap();
                    stream.shutdown().await.unwrap();
                    continue;
                }
                count.fetch_add(1, Ordering::SeqCst);
                if link.response_delay_ms > 0 {
                    tokio::time::sleep(Duration::from_millis(link.response_delay_ms)).await;
                }
                let header = format!(
                    "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n{encoding_header}Content-Length: {}\r\nConnection: close\r\n\r\n",
                    body.len()
                );
                stream.write_all(header.as_bytes()).await.unwrap();
                let started = tokio::time::Instant::now();
                let mut sent = 0;
                for chunk in body.chunks(16 * 1024) {
                    sent += chunk.len();
                    if link.megabits_per_second > 0 {
                        // Absolute deadlines avoid accumulating one timer tick per chunk.
                        // The last byte cannot arrive before the configured transfer time.
                        let seconds =
                            sent as f64 * 8.0 / (link.megabits_per_second as f64 * 1_000_000.0);
                        tokio::time::sleep_until(started + Duration::from_secs_f64(seconds)).await;
                    }
                    stream.write_all(chunk).await.unwrap();
                }
                stream.shutdown().await.unwrap();
            }
        });
        Self {
            origin,
            requests,
            task,
        }
    }
}

#[derive(Serialize)]
struct Sample {
    cold_ms: f64,
    warm_ms: Option<f64>,
    valid: bool,
    failure: Option<String>,
    blob_requests: usize,
}

async fn sample(fixture: &Fixture, server: &FixtureServer) -> Sample {
    let mut config = fixture.blob.config(Some("lazy"), 1);
    config["remoteConfigMetadata"]["compression"] = json!(fixture.compression);
    let specs = dcs([(CONFIG_NAME, config)], 1);
    let sdk = Statsig::new(
        SDK_KEY,
        Some(Arc::new(StatsigOptions {
            specs_adapter: Some(Arc::new(MockSpecsAdapter::with_json_data(
                specs.to_string(),
            ))),
            remote_config_value_source_url: Some(server.origin.clone()),
            enable_lazy_load_dc_to_lazy_load: Some(true),
            event_logging_adapter: Some(Arc::new(
                MockEventLoggingAdapter::new_with_background_flush(false),
            )),
            disable_all_logging: Some(true),
            disable_remote_telemetry: Some(true),
            disable_country_lookup: Some(true),
            disable_disk_access: Some(true),
            prefer_http2: Some(false),
            ..Default::default()
        })),
    );
    let before = server.requests.load(Ordering::SeqCst);
    sdk.initialize().await.unwrap();
    assert!(
        sdk.get_context()
            .spec_store
            .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
    );
    assert_eq!(
        server.requests.load(Ordering::SeqCst),
        before,
        "initialization fetched a lazy blob"
    );
    let user = StatsigUser::with_user_id("latency-fixture");
    let options = DynamicConfigEvaluationOptions {
        disable_exposure_logging: true,
    };
    // Include the public Rust getter's conversion to its returned JSON value.
    // Fixture generation, initialization, validation, and teardown are outside timing.
    let started = Instant::now();
    let result = tokio::time::timeout(
        Duration::from_secs(30),
        sdk.get_dynamic_config_with_options_async(&user, CONFIG_NAME, options),
    )
    .await;
    let cold_ms = started.elapsed().as_secs_f64() * 1000.0;
    let (valid, failure, warm_ms) = match result {
        Ok(result) => {
            let expected = fixture.expected.as_object().unwrap();
            let valid = !result.details.is_blob_unavailable()
                && result.value.len() == expected.len()
                && expected
                    .iter()
                    .all(|(key, value)| result.value.get(key) == Some(value));
            let failure = if valid {
                None
            } else {
                let resolution = sdk
                    .get_context()
                    .spec_store
                    .resolve_dynamic_config_for_testing(CONFIG_NAME)
                    .await;
                Some(format!(
                    "{}; resolver: {resolution:?}",
                    result.details.reason
                ))
            };
            let warm_ms = if valid {
                let warm_started = Instant::now();
                let warm = sdk
                    .get_dynamic_config_with_options_async(
                        &user,
                        CONFIG_NAME,
                        DynamicConfigEvaluationOptions {
                            disable_exposure_logging: true,
                        },
                    )
                    .await;
                let elapsed = warm_started.elapsed().as_secs_f64() * 1000.0;
                assert_eq!(warm.value, result.value);
                Some(elapsed)
            } else {
                None
            };
            (valid, failure, warm_ms)
        }
        Err(_) => (false, Some("30s benchmark watchdog".into()), None),
    };
    let blob_requests = server.requests.load(Ordering::SeqCst) - before;
    sdk.shutdown().await.unwrap();
    Sample {
        cold_ms,
        warm_ms,
        valid,
        failure,
        blob_requests,
    }
}

fn distribution(mut values: Vec<f64>) -> Value {
    values.sort_by(f64::total_cmp);
    if values.is_empty() {
        return Value::Null;
    }
    let percentile = |percent: usize| values[(values.len() * percent).div_ceil(100) - 1];
    json!({"p50": percentile(50), "p95": percentile(95), "max": values.last().unwrap()})
}

fn benchmark_sizes() -> Vec<usize> {
    std::env::var("LAZY_DC_LATENCY_SIZES_KIB")
        .unwrap_or_else(|_| "4,64,256,1024,4096,10240".into())
        .split(',')
        .map(|s| s.trim().parse::<usize>().unwrap() * 1024)
        .collect()
}

/// Run as a separate process so Python's GIL and Node's event loop cannot delay
/// their own fixture server. Reuses the exact payload generator and body pacing
/// from the Rust benchmark; the manifest is published only once all ports are ready.
#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
#[ignore = "manual fixture server for the Python/Node latency runners"]
#[allow(clippy::assertions_on_constants)]
async fn serve_lazy_dynamic_config_latency_fixtures_for_bindings() {
    assert!(!cfg!(debug_assertions), "fixture server requires --release");
    let directory = std::path::PathBuf::from(
        std::env::var("LAZY_DC_BINDING_FIXTURES_DIR").expect("set LAZY_DC_BINDING_FIXTURES_DIR"),
    );
    std::fs::create_dir_all(&directory).unwrap();
    let directory = directory.canonicalize().unwrap();
    assert!(
        !directory.join("manifest.json").exists(),
        "use a fresh directory"
    );
    assert!(!directory.join("stop").exists(), "use a fresh directory");
    let mut servers = Vec::new();
    let mut rows = Vec::new();
    for bytes in benchmark_sizes() {
        for shape in ["string", "records"] {
            for compression in ["none", "zstd"] {
                let fixture = fixture(bytes, shape, compression);
                let expected = directory.join(format!("{bytes}-{shape}.json"));
                if compression == "none" {
                    std::fs::write(&expected, &fixture.blob.body).unwrap();
                }
                for link in LINKS {
                    let server = FixtureServer::start(&fixture, link).await;
                    rows.push(json!({
                        "shape": shape, "compression": compression,
                        "decoded_bytes": bytes, "wire_bytes": fixture.wire.len(),
                        "sha256": fixture.blob.sha, "expected_json": expected,
                        "link": link, "origin": server.origin,
                    }));
                    servers.push(server);
                }
            }
        }
    }
    let manifest = json!({"schema_version": 1, "budget_ms": BUDGET_MS, "rows": rows});
    std::fs::write(
        directory.join("manifest.tmp"),
        serde_json::to_vec_pretty(&manifest).unwrap(),
    )
    .unwrap();
    std::fs::rename(
        directory.join("manifest.tmp"),
        directory.join("manifest.json"),
    )
    .unwrap();
    println!("Binding fixtures ready: {}", directory.display());
    tokio::time::timeout(Duration::from_secs(3600), async {
        while !directory.join("stop").exists() {
            tokio::time::sleep(Duration::from_millis(100)).await;
        }
    })
    .await
    .expect("fixture server exceeded its one-hour watchdog");
    drop(servers);
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn latency_fixtures_round_trip_and_warm_reads_skip_downloads() {
    for shape in ["string", "records"] {
        for compression in ["none", "zstd"] {
            let fixture = fixture(16 * 1024, shape, compression);
            assert_eq!(fixture.decoded_bytes, 16 * 1024);
            let server = FixtureServer::start(&fixture, LINKS[0]).await;
            let result = sample(&fixture, &server).await;
            assert!(
                result.valid,
                "{shape}/{compression} fixture failed: {:?}",
                result.failure
            );
            assert_eq!(
                result.blob_requests, 1,
                "cold and warm reads must share one fetched blob"
            );
        }
    }
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
#[ignore = "manual size/latency benchmark; run with --release --ignored --nocapture"]
// Keep debug builds compilable, but reject timing runs without optimization.
#[allow(clippy::assertions_on_constants)]
async fn benchmark_lazy_dynamic_config_latency_by_size() {
    assert!(
        !cfg!(debug_assertions),
        "latency measurements require --release"
    );
    let iterations =
        std::env::var("LAZY_DC_LATENCY_ITERATIONS").map_or(20, |s| s.parse::<usize>().unwrap());
    assert!(iterations > 0);
    let sizes = benchmark_sizes();
    let mut rows = Vec::new();
    for bytes in sizes {
        for shape in ["string", "records"] {
            for compression in ["none", "zstd"] {
                let fixture = fixture(bytes, shape, compression);
                for link in LINKS {
                    let server = FixtureServer::start(&fixture, link).await;
                    // Warm process-level code/allocator/runtime state; every sample still
                    // creates a new SDK with empty resolver state and private HTTP pools.
                    let warmup = sample(&fixture, &server).await;
                    assert!(warmup.valid, "warmup failed: {:?}", warmup.failure);
                    let mut samples = Vec::new();
                    for _ in 0..iterations {
                        samples.push(sample(&fixture, &server).await);
                    }
                    let valid = samples.iter().filter(|s| s.valid).count();
                    let within = samples
                        .iter()
                        .filter(|s| s.valid && s.cold_ms <= BUDGET_MS)
                        .count();
                    let row = json!({
                        "shape": shape, "compression": compression,
                        "decoded_bytes": fixture.decoded_bytes, "wire_bytes": fixture.wire.len(),
                        "link": link, "iterations": iterations,
                        "valid_results": valid, "valid_within_100ms": within,
                        "within_budget_percent": within as f64 * 100.0 / iterations as f64,
                        "cold_ms": distribution(samples.iter().filter(|s| s.valid).map(|s| s.cold_ms).collect()),
                        "warm_ms": distribution(samples.iter().filter_map(|s| s.warm_ms).collect()),
                        "samples": samples,
                    });
                    println!("LAZY_DC_LATENCY_RESULT={row}");
                    rows.push(row);
                }
            }
        }
    }
    let report = json!({
        "schema_version": 1, "budget_ms": BUDGET_MS, "release": !cfg!(debug_assertions),
        "description": "Public Rust async getter; process warm, per-instance config and HTTP caches cold. HTTP/1 loopback with optional server delay and paced body. No TLS, DNS, packet loss, retries, concurrency/admission pressure, or Python/Node conversion. No production getter deadline is changed; classify measured valid completions against 100ms.",
        "rows": rows,
    });
    if let Ok(path) = std::env::var("LAZY_DC_LATENCY_OUTPUT") {
        std::fs::write(path, serde_json::to_vec_pretty(&report).unwrap()).unwrap();
    }
    assert!(
        report["rows"]
            .as_array()
            .unwrap()
            .iter()
            .all(|row| row["valid_results"] == row["iterations"]
                && row["samples"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .all(|s| s["blob_requests"] == 1)),
        "all fixture values must round-trip with exactly one blob request per cold/warm pair"
    );
}
