use super::*;
use crate::SpecStore;
use crate::id_lists_adapter::shared_id_list_format::{digest, hex};
use crate::networking::Response;
use crate::portable_id_list_ef::{MEDIA_TYPE, encode_prefix_v1};
use crate::sdk_event_emitter::SdkEventEmitter;
use mockito::{Matcher, Mock, Server};
use serde_json::json;
use std::io::Write;

const KEY: &str = "test-id-list-snapshot-key";
const GEN: &str = "g1";
const RAW: &str = "/v1/download_id_list_file/company%2Fusers";
const RECORD: &str = "+AAAAAAAA\n";

fn client(server: &Server) -> (StatsigHttpIdListsAdapter, Arc<SpecStore>) {
    configured_client(server, None, server.url())
}

fn configured_client(
    server: &Server,
    private_ef: Option<bool>,
    endpoint: String,
) -> (StatsigHttpIdListsAdapter, Arc<SpecStore>) {
    let options = StatsigOptions {
        id_lists_url: Some(format!("{}/manifest", server.url())),
        download_id_list_file_api: Some(endpoint),
        enable_id_list_elias_fano: private_ef,
        ..Default::default()
    };
    store_client(options)
}

fn store_client(options: StatsigOptions) -> (StatsigHttpIdListsAdapter, Arc<SpecStore>) {
    let store = Arc::new(SpecStore::new(
        KEY,
        "snapshot".into(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        Some(&options),
    ));
    let adapter = StatsigHttpIdListsAdapter::new_with_store(KEY, &options, Arc::clone(&store));
    (adapter, store)
}

fn manifest(server: &mut Server, generation: &str, size: usize) -> Mock {
    manifest_at(
        server,
        &format!("https://fixture{RAW}"),
        generation,
        1,
        size,
    )
}

fn manifest_at(
    server: &mut Server,
    url: &str,
    generation: &str,
    creation_time: i64,
    size: usize,
) -> Mock {
    let row = json!({
        "name": "users", "url": url, "fileID": generation, "creationTime": creation_time, "size": size
    });
    server
        .mock("POST", "/manifest")
        .with_body(json!({"users": row}).to_string())
        .create()
}

fn offer(server: &mut Server, path: &str) -> Mock {
    server
        .mock("GET", path)
        .match_header("statsig-api-key", KEY)
        .match_header("accept", MEDIA_TYPE)
        .match_header("range", "bytes=0-")
        .match_header("accept-encoding", "identity")
}

fn raw_request(server: &mut Server, path: &str, start: usize) -> Mock {
    server
        .mock("GET", path)
        .match_header("range", format!("bytes={start}-").as_str())
        .match_header(
            "accept",
            Matcher::AnyOf(vec![Matcher::Missing, Matcher::Exact("*/*".into())]),
        )
}

fn image_headers(request: Mock, bytes: &[u8], end: usize) -> Mock {
    request
        .with_header("content-type", MEDIA_TYPE)
        .with_header("x-statsig-id-list-file-id", GEN)
        .with_header("x-statsig-id-list-raw-end", end.to_string().as_str())
        .with_header("x-statsig-id-list-sha256", hex(&digest(bytes)).as_str())
}

async fn wait_for_tail(condition: impl Fn() -> bool) {
    tokio::time::timeout(Duration::from_secs(5), async {
        while !condition() {
            sleep(Duration::from_millis(5)).await;
        }
    })
    .await
    .expect("list did not catch up before the regular poll");
}

#[tokio::test]
async fn id_list_snapshot_publishes_prefix_then_polls_early_for_raw_tail() {
    for (lazy, gzipped, timings) in [
        (false, false, false),
        (false, false, true),
        (true, false, false),
        (true, false, true),
        (false, true, false),
        (false, true, true),
        (true, true, false),
        (true, true, true),
    ] {
        let mut server = Server::new_async().await;
        let observer = crate::__tests__::mock_observability_client::observer();
        let (mut adapter, store) = store_client(StatsigOptions {
            id_lists_url: Some(format!("{}/manifest", server.url())),
            download_id_list_file_api: Some(server.url()),
            lazy_load_id_lists: Some(lazy),
            id_list_init_build_concurrency: Some(2),
            experimental_flags: Some(["parallel_lazy_id_list_builds".into()].into()),
            observability_client: timings.then(|| Arc::downgrade(&observer)),
            ..Default::default()
        });
        adapter.ops_stats = Arc::new(OpsStatsForInstance::new());
        let mut events = adapter.ops_stats.subscribe_for_test();
        let adapter = Arc::new(adapter);
        // Frozen v1 image from 0.50.0-rc.7 for 79 AAAAAAAA additions and one CCCCCCCC.
        assert_eq!(MEDIA_TYPE, "application/vnd.statsig.id-list-ef;version=1");
        let end = 800;
        let bytes = vec![
            2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 65, 16, 4, 65, 16, 4, 0, 0, 0, 0,
            0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0, 0,
        ];
        let row = manifest(&mut server, GEN, 1000);
        let image = image_headers(offer(&mut server, RAW), &bytes, end);
        let image = with_list_body(image, bytes, gzipped).expect(1).create();
        let unexpected = raw_request(&mut server, RAW, 800).expect(0).create();
        adapter.sync_id_lists().await.unwrap();
        if lazy {
            assert!(store.load_data().id_lists.is_empty());
            adapter.process_id_list("users").await.unwrap();
        }
        let mut phases = HashMap::new();
        while let Ok(event) = events.try_recv() {
            for event in id_list_load_timing::metrics_for_test(event) {
                if matches!(
                    event.metric_name.as_str(),
                    "lazy_id_list_load.list_phase_ms" | "lazy_id_list_load.store_phase_ms"
                ) {
                    assert_eq!(
                        event.tags.as_ref().unwrap()["response_format"],
                        "prebuilt_ef"
                    );
                }
                if event.metric_name != "lazy_id_list_load.list_phase_ms" {
                    continue;
                }
                let tags = event.tags.unwrap();
                assert_eq!(tags["list_name"], "users");
                assert_eq!(tags["mode"], "lazy");
                assert_eq!(tags["outcome"], "success");
                assert!(phases.insert(tags["phase"].clone(), event.value).is_none());
            }
        }
        if lazy && timings {
            // Snapshot validation runs in a blocking worker before publication;
            // it must retain the load's context instead of disappearing into "other".
            for phase in [
                "http_body",
                "build_permit_wait",
                "build_worker_wait",
                "decode",
            ] {
                assert!(
                    phases.contains_key(phase),
                    "missing snapshot timing: {phase}"
                );
            }
            let measured: f64 = phases
                .iter()
                .filter(|(phase, _)| phase.as_str() != "total")
                .map(|(_, ms)| ms)
                .sum();
            assert!((measured - phases["total"]).abs() < 0.001);
        } else {
            assert!(phases.is_empty());
        }
        if lazy {
            adapter.process_id_list("users").await.unwrap();
        }
        let first = store.load_data();
        let list = &first.id_lists["users"];
        assert_eq!(list.metadata.size, 800);
        assert!(list.ids.has_compact_base());
        assert!(list.ids.contains("AAAAAAAA") && list.ids.contains("CCCCCCCC"));
        assert!(!list.ids.contains("BBBBBBBB"));
        unexpected.assert();
        unexpected.remove();
        let tail = raw_request(&mut server, RAW, 800)
            .with_status(206)
            .with_header("content-range", "bytes 800-999/1000");
        let records = "-AAAAAAAA\n".to_string() + &"+BBBBBBBB\n".repeat(19);
        let tail = with_list_body(tail, records.into_bytes(), gzipped)
            .expect(1)
            .create();
        let runtime = StatsigRuntime::get_runtime();
        adapter
            .clone()
            .schedule_background_sync(&runtime)
            .await
            .unwrap();
        wait_for_tail(|| store.load_data().id_lists["users"].metadata.size == 1000).await;
        tail.assert();
        image.assert();
        let final_data = store.load_data();
        let list = &final_data.id_lists["users"];
        assert_eq!(list.metadata.size, 1000);
        assert!(list.ids.contains("BBBBBBBB") && list.ids.contains("CCCCCCCC"));
        assert!(!list.ids.contains("AAAAAAAA"));
        assert!(first.id_lists["users"].ids.contains("AAAAAAAA"));
        row.remove();
        let replacement = "g2";
        let _row = manifest(&mut server, replacement, 1000);
        let new_file = offer(&mut server, RAW)
            .with_body("+DDDDDDDD\n".repeat(100))
            .create();
        adapter.sync_id_lists().await.unwrap();
        new_file.assert();
        let data = store.load_data();
        assert!(data.id_lists["users"].ids.contains("DDDDDDDD"));
        assert!(!data.id_lists["users"].ids.contains("CCCCCCCC"));
        assert_eq!(data.id_lists["users"].metadata.size, 1000);
        adapter.force_shutdown();
    }
}

#[tokio::test]
async fn id_list_snapshot_timings_distinguish_received_formats_and_fallbacks() {
    for (response_kind, expected_format) in [
        ("raw200", "raw"),
        ("raw206", "raw"),
        ("invalid_ef_then_raw", "mixed"),
        ("unauthorized", "unknown"),
    ] {
        let mut server = Server::new_async().await;
        let observer = crate::__tests__::mock_observability_client::observer();
        let (mut adapter, store) = store_client(StatsigOptions {
            id_lists_url: Some(format!("{}/manifest", server.url())),
            download_id_list_file_api: Some(server.url()),
            enable_id_list_elias_fano: Some(true),
            lazy_load_id_lists: Some(true),
            observability_client: Some(Arc::downgrade(&observer)),
            ..Default::default()
        });
        adapter.ops_stats = Arc::new(OpsStatsForInstance::new());
        let mut events = adapter.ops_stats.subscribe_for_test();
        let adapter = Arc::new(adapter);
        let _row = manifest(&mut server, GEN, RECORD.len());
        let response = match response_kind {
            "raw200" => offer(&mut server, RAW).with_body(RECORD),
            "raw206" => offer(&mut server, RAW)
                .with_status(206)
                .with_header("content-range", "bytes 0-9/10")
                .with_body(RECORD),
            "invalid_ef_then_raw" => offer(&mut server, RAW)
                .with_header("content-type", MEDIA_TYPE)
                .with_body("invalid snapshot"),
            _ => offer(&mut server, RAW).with_status(401),
        }
        .expect(1)
        .create();
        let retry = raw_request(&mut server, RAW, 0)
            .with_body(RECORD)
            .expect(usize::from(response_kind == "invalid_ef_then_raw"))
            .create();
        adapter.sync_id_lists().await.unwrap();
        let result = adapter.process_id_list("users").await;
        assert_eq!(result.is_err(), response_kind == "unauthorized");
        response.assert();
        retry.assert();
        if result.is_ok() {
            // Raw responses still build EF locally; that must not label them prebuilt EF.
            assert!(store.load_data().id_lists["users"].ids.has_compact_base());
        }
        let mut totals = 0;
        while let Ok(event) = events.try_recv() {
            for event in id_list_load_timing::metrics_for_test(event) {
                if !matches!(
                    event.metric_name.as_str(),
                    "lazy_id_list_load.list_phase_ms" | "lazy_id_list_load.store_phase_ms"
                ) {
                    continue;
                }
                let tags = event.tags.unwrap();
                assert_eq!(tags["response_format"], expected_format, "{response_kind}");
                if tags["phase"] == "total" {
                    totals += 1;
                }
            }
        }
        assert_eq!(totals, 1, "{response_kind}");
    }
}

#[tokio::test]
async fn id_list_snapshot_accepts_legacy_raw_200_and_206_on_the_first_request() {
    for status in [200, 206] {
        let mut server = Server::new_async().await;
        let (adapter, store) = client(&server);
        let _row = manifest(&mut server, GEN, 20);
        let first = offer(&mut server, RAW).with_status(status);
        let first = if status == 206 {
            first.with_header("content-range", "bytes 0-9/20")
        } else {
            first
        };
        let first = first.with_body(RECORD).expect(1).create();
        adapter.sync_id_lists().await.unwrap();
        assert_eq!(store.load_data().id_lists["users"].metadata.size, 10);
        let next = raw_request(&mut server, RAW, 10)
            .with_status(206)
            .with_header("content-range", "bytes 10-19/20")
            .with_body("+BBBBBBBB\n")
            .expect(1)
            .create();
        adapter.sync_id_lists().await.unwrap();
        first.assert();
        next.assert();
        assert_eq!(store.load_data().id_lists["users"].metadata.size, 20);
        assert!(store.load_data().id_lists["users"].ids.contains("BBBBBBBB"));
    }
}

fn gzip(bytes: &[u8]) -> Vec<u8> {
    let mut writer = flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::default());
    writer.write_all(bytes).unwrap();
    writer.finish().unwrap()
}

fn gzip_in_two_members(bytes: &[u8]) -> Vec<u8> {
    let (first, second) = bytes.split_at(bytes.len() / 2);
    [gzip(first), gzip(second)].concat()
}

fn with_list_body(response: Mock, bytes: Vec<u8>, gzipped: bool) -> Mock {
    if gzipped {
        response
            .with_header("content-encoding", "gzip")
            .with_body(gzip_in_two_members(&bytes))
    } else {
        response.with_body(bytes)
    }
}

#[tokio::test]
async fn id_list_snapshot_cached_client_preserves_only_gzip_on_identity_ranges() {
    let mut server = Server::new_async().await;
    let (_, image) = encode_prefix_v1(RECORD.as_bytes(), 0).unwrap().unwrap();
    let gzipped = gzip(&image);
    let _gzip = server
        .mock("GET", "/gzip")
        .with_header("content-encoding", "gzip")
        .with_body(gzipped.clone())
        .create();
    let _zstd = server
        .mock("GET", "/zstd")
        .with_header("content-encoding", "zstd")
        .with_body(zstd::stream::encode_all(image.as_slice(), 1).unwrap())
        .create();
    let provider = crate::networking::providers::get_network_provider()
        .upgrade()
        .unwrap();
    for (encoding, ranged, expected_header) in [
        ("gzip", false, None),
        ("gzip", true, Some("gzip")),
        ("zstd", true, None),
        ("gzip", false, None),
    ] {
        let args = RequestArgs {
            url: format!("{}/{encoding}", server.url()),
            headers: ranged.then(|| {
                HashMap::from([
                    ("Accept-Encoding".into(), "identity".into()),
                    ("Range".into(), "bytes=0-".into()),
                ])
            }),
            ..RequestArgs::new()
        };
        let response = provider
            .send_without_redirects(&HttpMethod::GET, &args)
            .await;
        let mut body = response.data.unwrap();
        assert_eq!(
            body.header_values("content-encoding").next(),
            expected_header
        );
        let expected = if expected_header.is_some() {
            &gzipped
        } else {
            &image
        };
        assert_eq!(&body.read_to_bytes().unwrap(), expected);
    }
}

#[tokio::test]
async fn id_list_snapshot_validates_the_same_image_when_provider_leaves_encoding_intact() {
    let (adapter, _store) = store_client(StatsigOptions::default());
    let job = IdListDownloadJob {
        name: "users".into(),
        primary_url: RAW.into(),
        metadata: IdListMetadata {
            name: "users".into(),
            url: RAW.into(),
            file_id: Some(GEN.into()),
            size: 20,
            creation_time: 1,
        },
        range_start: 0,
        can_download_snapshots: true,
    };
    let (end, image) = encode_prefix_v1(RECORD.as_bytes(), 0).unwrap().unwrap();
    let mut br = Vec::new();
    brotli::CompressorWriter::new(&mut br, 4096, 3, 22)
        .write_all(&image)
        .unwrap();
    let mut deflate = flate2::write::ZlibEncoder::new(Vec::new(), flate2::Compression::default());
    deflate.write_all(&image).unwrap();
    for (encoding, payload) in [
        (None, image.clone()),
        (Some("identity"), image.clone()),
        (Some("GZip"), gzip_in_two_members(&image)),
        (
            Some("zstd"),
            zstd::stream::encode_all(image.as_slice(), 1).unwrap(),
        ),
        (Some("br"), br),
        (Some("deflate"), deflate.finish().unwrap()),
    ] {
        for valid_digest in [true, false] {
            let mut body = ResponseData::from_bytes(payload.clone());
            body.append_header("content-type".into(), MEDIA_TYPE.into());
            body.append_header("x-statsig-id-list-file-id".into(), GEN.into());
            body.append_header("x-statsig-id-list-raw-end".into(), end.to_string());
            body.append_header(
                "x-statsig-id-list-sha256".into(),
                if valid_digest {
                    hex(&digest(&image))
                } else {
                    "0".repeat(64)
                },
            );
            if let Some(encoding) = encoding {
                body.append_header("content-encoding".into(), encoding.into());
            }
            let response = Response {
                status_code: Some(200),
                error: None,
                data: Some(body),
            };
            let permit = adapter
                .transport
                .download_permits
                .clone()
                .acquire_owned()
                .await
                .unwrap();
            let result = adapter
                .transport
                .validate_snapshot(&job, response, permit, None)
                .await;
            if valid_digest {
                let list = result.unwrap();
                assert_eq!(list.metadata.size, 10, "{encoding:?}");
                assert!(list.ids.contains("AAAAAAAA"), "{encoding:?}");
            } else {
                assert!(
                    result
                        .err()
                        .unwrap()
                        .to_string()
                        .contains("snapshot digest mismatch"),
                    "{encoding:?}"
                );
            }
        }
    }
}

#[test]
fn content_type_alone_identifies_an_unsupported_snapshot_version() {
    let mut body = ResponseData::from_bytes(Vec::new());
    body.append_header(
        "content-type".into(),
        "Application/Vnd.Statsig.Id-List-Ef;version=2".into(),
    );
    assert!(snapshot_http::is_snapshot_response(&body));
}

#[tokio::test]
async fn id_list_snapshot_invalid_representation_retries_only_authorized_raw() {
    let (_, valid) = encode_prefix_v1(RECORD.as_bytes(), 0).unwrap().unwrap();
    for defect in [
        "generation",
        "zero",
        "unaligned",
        "overshoot",
        "signed",
        "digest",
        "uppercase",
        "codec",
        "range",
        "unknown-encoding",
        "stacked-encodings",
        "duplicate-encoding",
        "invalid-gzip",
        "partial",
        "missing",
        "duplicate-digest",
        "duplicate-content-type",
        "version",
    ] {
        let mut server = Server::new_async().await;
        let (adapter, store) = client(&server);
        let _row = manifest(&mut server, GEN, 20);
        let bytes = if defect == "codec" {
            vec![0; valid.len()]
        } else {
            valid.clone()
        };
        let hash = hex(&digest(&bytes));
        let response = offer(&mut server, RAW)
            .with_status(if defect == "partial" { 206 } else { 200 })
            .with_header(
                "content-type",
                if defect == "version" {
                    "application/vnd.statsig.id-list-ef;version=2"
                } else {
                    MEDIA_TYPE
                },
            )
            .with_header(
                "x-statsig-id-list-file-id",
                if defect == "generation" { "g2" } else { GEN },
            )
            .with_header(
                "x-statsig-id-list-raw-end",
                match defect {
                    "zero" => "0",
                    "unaligned" => "11",
                    "overshoot" => "30",
                    "signed" => "+10",
                    _ => "10",
                },
            );
        let response = match defect {
            "missing" => response,
            "digest" => response.with_header("x-statsig-id-list-sha256", &"0".repeat(64)),
            "uppercase" => response.with_header("x-statsig-id-list-sha256", &hash.to_uppercase()),
            _ => response.with_header("x-statsig-id-list-sha256", &hash),
        };
        let response = response.with_body(bytes);
        let response = match defect {
            "range" => response.with_header("content-range", "bytes 0-9/20"),
            "duplicate-digest" => response.with_header("x-statsig-id-list-sha256", &hash),
            "duplicate-content-type" => response.with_header("content-type", MEDIA_TYPE),
            "unknown-encoding" => response.with_header("content-encoding", "unknown"),
            "stacked-encodings" => response.with_header("content-encoding", "gzip, br"),
            "duplicate-encoding" => response
                .with_header("content-encoding", "gzip")
                .with_header("content-encoding", "unsupported")
                .with_body(gzip(&valid)),
            "invalid-gzip" => response.with_header("content-encoding", "gzip"),
            _ => response,
        }
        .expect(1)
        .create();
        let retry = raw_request(&mut server, RAW, 0)
            .with_body("+BBBBBBBB\n".repeat(2))
            .expect(1)
            .create();
        adapter.sync_id_lists().await.unwrap();
        response.assert();
        retry.assert();
        let data = store.load_data();
        assert!(data.id_lists["users"].ids.contains("BBBBBBBB"), "{defect}");
        assert!(!data.id_lists["users"].ids.contains("AAAAAAAA"));
    }
}

#[tokio::test]
async fn id_list_snapshot_without_a_file_id_retries_raw() {
    let mut server = Server::new_async().await;
    let (adapter, store) = client(&server);
    let _row = server.mock("POST", "/manifest").with_body(json!({
        "users": {"name":"users", "url":format!("https://fixture{RAW}"), "size":10, "creationTime":1}
    }).to_string()).create();
    let (_, bytes) = encode_prefix_v1(RECORD.as_bytes(), 0).unwrap().unwrap();
    let image = offer(&mut server, RAW)
        .with_header("content-type", MEDIA_TYPE)
        .with_header("x-statsig-id-list-raw-end", "10")
        .with_header("x-statsig-id-list-sha256", &hex(&digest(&bytes)))
        .with_body(bytes)
        .expect(1)
        .create();
    let raw = raw_request(&mut server, RAW, 0)
        .with_body("+BBBBBBBB\n")
        .expect(1)
        .create();
    adapter.sync_id_lists().await.unwrap();
    image.assert();
    raw.assert();
    let data = store.load_data();
    assert!(data.id_lists["users"].ids.contains("BBBBBBBB"));
    assert!(!data.id_lists["users"].ids.contains("AAAAAAAA"));
}

#[tokio::test]
async fn id_list_snapshot_cdn_fallback_uses_raw_after_primary_exhaustion() {
    let mut proxy = Server::new_async().await;
    let mut cdn = Server::new_async().await;
    let (adapter, store) = store_client(StatsigOptions {
        id_lists_url: Some(format!("{}/manifest", proxy.url())),
        download_id_list_file_api: Some(proxy.url()),
        enable_id_list_elias_fano: Some(true),
        fallback_to_statsig_api: Some(true),
        state_read_primary_attempts: Some(1),
        ..Default::default()
    });
    let (adapter, _provider) = super::tests::with_local_cdn(adapter, &cdn);
    let path = "/v1/download_id_list_file/company%2Fg1.regional.east?private=true";
    let _row = manifest_at(
        &mut proxy,
        &format!("https://statsigcdn.openai.com{path}"),
        "g1.regional.east",
        1,
        10,
    );
    let primary = offer(&mut proxy, path).with_status(503).expect(1).create();
    let fallback = raw_request(&mut cdn, path, 0)
        .with_body(RECORD)
        .expect(1)
        .create();
    adapter.sync_id_lists().await.unwrap();
    primary.assert();
    fallback.assert();
    assert!(store.load_data().id_lists["users"].ids.contains("AAAAAAAA"));
}

#[tokio::test]
async fn id_list_snapshot_denials_and_redirects_do_not_forward_credentials() {
    for status in [401, 403, 307] {
        let mut server = Server::new_async().await;
        let mut foreign = Server::new_async().await;
        let (adapter, store) = client(&server);
        let _row = manifest(&mut server, GEN, 10);
        let leak = foreign.mock("GET", "/private").expect(0).create();
        let location = format!("{}/private", foreign.url());
        let denied = offer(&mut server, RAW)
            .with_status(status)
            .with_header("location", &location)
            .expect(1)
            .create();
        let raw = raw_request(&mut server, RAW, 0)
            .with_status(status)
            .with_header("location", &location)
            .expect(usize::from(status == 307))
            .create();
        assert!(adapter.sync_id_lists().await.is_err());
        denied.assert();
        raw.assert();
        leak.assert();
        assert!(store.load_data().id_lists.is_empty());
    }
}

#[tokio::test]
async fn id_list_raw_responses_build_the_selected_local_format() {
    for (option, compact) in [(None, true), (Some(false), false)] {
        let mut server = Server::new_async().await;
        let (adapter, store) = configured_client(&server, option, server.url());
        let _row = manifest(&mut server, GEN, 10);
        let request = if compact {
            offer(&mut server, RAW)
        } else {
            raw_request(&mut server, RAW, 0)
        };
        let raw = request.with_body(RECORD).expect(1).create();
        adapter.sync_id_lists().await.unwrap();
        raw.assert();
        let data = store.load_data();
        let ids = &data.id_lists["users"].ids;
        assert!(ids.contains("AAAAAAAA"));
        ids.assert_private_format(compact);
    }
}

#[test]
fn id_list_snapshot_defaults_on_for_compatible_file_endpoints() {
    for (ef, endpoint, enabled) in [
        (None, Some("https://files.test"), true),
        (Some(false), Some("https://files.test"), false),
        (None, None, false),
        (None, Some(""), false),
        (None, Some("relative/path"), false),
        (None, Some("ftp://files.test"), false),
        (None, Some("https://user@files.test"), false),
        (None, Some("https://files.test?key=other"), false),
        (None, Some("https://files.test#fragment"), false),
        (Some(true), Some("https://files.test/sfp"), true),
    ] {
        let options = StatsigOptions {
            enable_id_list_elias_fano: ef,
            download_id_list_file_api: endpoint.map(str::to_owned),
            ..Default::default()
        };
        assert_eq!(
            StatsigHttpIdListsAdapter::new(KEY, &options)
                .transport
                .snapshot_enabled,
            enabled
        );
    }
}

#[tokio::test]
async fn id_list_snapshot_mixed_batch_rejects_concurrent_raw_cursors_and_catalog_changes() {
    // "other" needs a raw append. "retired" will be removed by this manifest.
    fn update(name: &str, size: u64, raw: Option<&str>) -> IdListUpdate {
        IdListUpdate {
            new_metadata: IdListMetadata {
                name: name.into(),
                url: format!("https://fixture/{name}"),
                file_id: Some(name.into()),
                size,
                creation_time: 1,
            },
            raw_changeset: raw.map(str::to_owned),
        }
    }
    for race in [
        "append",
        "remove",
        "add",
        "failed download",
        "partial refresh",
    ] {
        let partial = race == "partial refresh";
        let download_failed = partial || race == "failed download";
        let mut server = Server::new_async().await;
        let (mut adapter, store) = client(&server);
        adapter.partial_refresh = partial;
        store.did_receive_id_list_updates(HashMap::from([
            ("other".into(), update("other", 10, Some(RECORD))),
            ("retired".into(), update("retired", 10, Some(RECORD))),
        ]));
        let (_, bytes) = encode_prefix_v1(RECORD.repeat(1000).as_bytes(), 0)
            .unwrap()
            .unwrap();
        let _row = server.mock("POST", "/manifest").with_body(json!({
            "users": {"name":"users","url":format!("https://fixture{RAW}"),"fileID":GEN,
                      "size":10000,"creationTime":1},
            "other": {"name":"other","url":"https://fixture/other","fileID":"other","size":20,"creationTime":1}
        }).to_string()).create();
        let concurrent = Arc::clone(&store);
        let image = image_headers(offer(&mut server, RAW), &bytes, 10000)
            .with_body_from_request(move |_| {
                let mut rows = HashMap::from([
                    ("other".into(), update("other", 10, None)),
                    ("retired".into(), update("retired", 10, None)),
                ]);
                match race {
                    "append" => {
                        rows.insert("other".into(), update("other", 20, Some("+BBBBBBBB\n")));
                    }
                    "remove" => {
                        rows.remove("retired");
                    }
                    "add" => {
                        rows.insert("new".into(), update("new", 10, Some(RECORD)));
                    }
                    _ => return bytes.clone(),
                }
                concurrent.did_receive_id_list_updates(rows);
                bytes.clone()
            })
            .create();
        let raw = server
            .mock("GET", "/other")
            .match_header("range", "bytes=10-")
            .with_status(if download_failed { 403 } else { 206 })
            .with_header("content-range", "bytes 10-19/20")
            .with_body("+CCCCCCCC\n")
            .create();
        let err = adapter.sync_id_lists().await.unwrap_err();
        if !download_failed {
            assert!(err.to_string().contains("cursor changed"), "{race}: {err}");
        }
        image.assert();
        raw.assert();
        let published = store.load_data();
        assert_eq!(published.id_lists.contains_key("users"), partial, "{race}");
        if partial {
            let users = &published.id_lists["users"];
            assert_eq!(users.metadata.size, 10000);
            assert!(users.ids.contains("AAAAAAAA"));
        }
        assert_eq!(
            published.id_lists.contains_key("retired"),
            !partial && race != "remove"
        );
        assert_eq!(published.id_lists.contains_key("new"), race == "add");
        let other = &published.id_lists["other"];
        assert_eq!(other.metadata.size, if race == "append" { 20 } else { 10 });
        assert_eq!(other.ids.contains("BBBBBBBB"), race == "append");
        assert!(!other.ids.contains("CCCCCCCC"));
    }
}

#[tokio::test]
async fn id_list_snapshot_raw_only_append_after_adoption_rejects_a_changed_cursor() {
    let mut server = Server::new_async().await;
    let (adapter, store) = client(&server);
    let (_, bytes) = encode_prefix_v1(RECORD.repeat(1000).as_bytes(), 0)
        .unwrap()
        .unwrap();
    let row = manifest(&mut server, GEN, 10000);
    let image = image_headers(offer(&mut server, RAW), &bytes, 10000)
        .with_body(bytes)
        .expect(1)
        .create();
    adapter.sync_id_lists().await.unwrap();
    row.remove();
    let _next = manifest(&mut server, GEN, 10010);
    let other = Arc::clone(&store);
    let raw = server
        .mock("GET", RAW)
        .match_header("range", "bytes=10000-")
        .with_status(206)
        .with_header("content-range", "bytes 10000-10009/10010")
        .with_body_from_request(move |_| {
            let mut metadata = other
                .get_current_id_list_metadata()
                .remove("users")
                .unwrap();
            metadata.size = 10010;
            other.did_receive_id_list_updates(HashMap::from([(
                "users".into(),
                IdListUpdate {
                    new_metadata: metadata,
                    raw_changeset: Some("+BBBBBBBB\n".into()),
                },
            )]));
            b"+CCCCCCCC\n".to_vec()
        })
        .create();
    assert!(
        adapter
            .sync_id_lists()
            .await
            .unwrap_err()
            .to_string()
            .contains("cursor changed")
    );
    image.assert();
    raw.assert();
    let data = store.load_data();
    assert_eq!(data.id_lists["users"].metadata.size, 10010);
    assert!(data.id_lists["users"].ids.contains("BBBBBBBB"));
    assert!(!data.id_lists["users"].ids.contains("CCCCCCCC"));
}

fn raw_update(name: &str, member: &str) -> IdListUpdate {
    let raw = format!("+{member}\n");
    IdListUpdate {
        new_metadata: IdListMetadata {
            name: name.into(),
            creation_time: 1,
            size: raw.len() as u64,
            file_id: Some(GEN.into()),
            url: format!("https://fixture{RAW}"),
        },
        raw_changeset: Some(raw),
    }
}

#[tokio::test]
async fn id_list_snapshot_empty_and_removal_only_replacements_check_concurrent_catalog() {
    for initially_empty in [true, false] {
        let server = Server::new_async().await;
        let (adapter, store) = client(&server);
        if !initially_empty {
            store.did_receive_id_list_updates(HashMap::from([(
                "retired".into(),
                raw_update("retired", "AAAAAAAA"),
            )]));
        }
        let staged = adapter
            .fetch_id_list_updates(
                adapter.base_sources(&adapter.current_listener().unwrap()),
                FetchReason::Refresh(RefreshTrigger::Initialize),
                &store.get_current_id_list_metadata(),
                HashMap::new(),
                &mut 0,
            )
            .await
            .unwrap();
        store.did_receive_partial_id_list_updates_with_propagation(
            HashMap::from([("winner".into(), raw_update("winner", "BBBBBBBB"))]),
            HashMap::new(),
        );
        assert!(
            adapter
                .publish_id_list_updates(
                    HttpIdListsListener::Store(store.clone()),
                    staged,
                    None,
                    None,
                    None
                )
                .await
                .unwrap_err()
                .to_string()
                .contains("cursor changed")
        );
        let catalog = &store.load_data().id_lists;
        assert!(catalog["winner"].ids.contains("BBBBBBBB"));
        assert_eq!(catalog.contains_key("retired"), !initially_empty);
    }
}

#[tokio::test]
async fn id_list_snapshot_rejected_lazy_refresh_preserves_manifest_for_next_cold_load() {
    let mut server = Server::new_async().await;
    let (mut adapter, store) = client(&server);
    adapter.lazy_id_lists = Some(LazyIdLists {
        load_on_init: Default::default(),
        manifest: Default::default(),
        build_permits: None,
        before_build: None,
    });
    let adapter = Arc::new(adapter);
    let rows = |size, cold_path| {
        json!({
        "users":{"name":"users","url":format!("https://fixture{RAW}"),"fileID":GEN,"size":size,"creationTime":1},
        "cold":{"name":"cold","url":format!("https://fixture/{cold_path}"),"fileID":cold_path,"size":10,"creationTime":1},
    }).to_string()
    };
    let before = server
        .mock("POST", "/manifest")
        .with_body(rows(10, "old"))
        .create();
    adapter.sync_id_lists().await.unwrap();
    let _initial = server
        .mock("GET", RAW)
        .match_header("range", "bytes=0-")
        .with_body("+AAAAAAAA\n")
        .create();
    adapter.process_id_list("users").await.unwrap();
    before.remove();
    let _after = server
        .mock("POST", "/manifest")
        .with_body(rows(20, "rejected"))
        .create();
    let other = store.clone();
    let _append = server
        .mock("GET", RAW)
        .match_header("range", "bytes=10-")
        .with_status(206)
        .with_header("content-range", "bytes 10-19/20")
        .with_body_from_request(move |_| {
            other.did_receive_partial_id_list_updates_with_propagation(
                HashMap::from([("winner".into(), raw_update("winner", "BBBBBBBB"))]),
                HashMap::new(),
            );
            b"+CCCCCCCC\n".to_vec()
        })
        .create();
    assert!(
        adapter
            .sync_id_lists()
            .await
            .unwrap_err()
            .to_string()
            .contains("cursor changed")
    );
    let old = server.mock("GET", "/old").with_body("+DDDDDDDD\n").create();
    let rejected = server.mock("GET", "/rejected").expect(0).create();
    adapter.process_id_list("cold").await.unwrap();
    old.assert();
    rejected.assert();
    let data = store.load_data();
    assert!(data.id_lists["cold"].ids.contains("DDDDDDDD"));
    assert!(data.id_lists["winner"].ids.contains("BBBBBBBB"));
    assert_eq!(data.id_lists["users"].metadata.size, 10);
    assert!(!data.id_lists["users"].ids.contains("CCCCCCCC"));
}

#[tokio::test]
async fn id_list_snapshot_gateway_allows_legacy_encoded_percent_and_rejects_encoded_traversal() {
    let mut server = Server::new_async().await;
    let (adapter, store) =
        configured_client(&server, Some(false), format!("{}/gateway", server.url()));
    let _row = server.mock("POST","/manifest").with_body(json!({"users":{"name":"users","url":"https://fixture/discount%25","fileID":"discount%","size":10,"creationTime":1}}).to_string()).create();
    let raw = server
        .mock("GET", "/gateway/discount%25")
        .with_body("+AAAAAAAA\n")
        .create();
    adapter.sync_id_lists().await.unwrap();
    raw.assert();
    assert!(store.load_data().id_lists["users"].ids.contains("AAAAAAAA"));
    for path in ["/x%2f..%2fv1", "/x%252f%252e%252e%252fv1"] {
        assert!(
            adapter
                .transport
                .get_override_id_list_download_url(path)
                .is_err()
        );
    }
}

#[tokio::test]
async fn id_list_snapshot_url_change_uses_the_normal_file_generation() {
    let mut server = Server::new_async().await;
    let (adapter, store) = client(&server);
    let first = manifest(&mut server, GEN, 10);
    let (_, image) = encode_prefix_v1(RECORD.as_bytes(), 0).unwrap().unwrap();
    let initial = image_headers(offer(&mut server, RAW), &image, 10)
        .with_body(image)
        .create();
    adapter.sync_id_lists().await.unwrap();
    initial.assert();
    first.remove();

    let path = "/renewed?version=2";
    let url = format!("https://fixture{path}");
    let renewed = manifest_at(&mut server, &url, GEN, 1, 20);
    let append = raw_request(&mut server, path, 10)
        .with_status(206)
        .with_header("content-range", "bytes 10-19/20")
        .with_body("+BBBBBBBB\n")
        .expect(1)
        .create();
    adapter.sync_id_lists().await.unwrap();
    append.assert();
    {
        let data = store.load_data();
        let list = &data.id_lists["users"];
        assert_eq!(list.metadata.size, 20);
        assert_eq!(list.metadata.creation_time, 1);
        assert!(list.ids.contains("AAAAAAAA") && list.ids.contains("BBBBBBBB"));
    }
    renewed.remove();

    let _replacement = manifest_at(&mut server, &url, GEN, 2, 20);
    let replay = offer(&mut server, path)
        .with_body("+CCCCCCCC\n".repeat(2))
        .expect(1)
        .create();
    adapter.sync_id_lists().await.unwrap();
    replay.assert();
    let data = store.load_data();
    let list = &data.id_lists["users"];
    assert_eq!(list.metadata.size, 20);
    assert_eq!(list.metadata.creation_time, 2);
    assert!(list.ids.contains("CCCCCCCC"));
    assert!(!list.ids.contains("AAAAAAAA") && !list.ids.contains("BBBBBBBB"));
}

struct FixedLimitProvider(
    crate::networking::providers::net_provider_reqwest::NetworkProviderReqwest,
);

#[async_trait]
impl crate::networking::NetworkProvider for FixedLimitProvider {
    async fn send(&self, method: &HttpMethod, args: &RequestArgs) -> Response {
        self.0.send(method, args).await
    }
    async fn send_with_response_limit(
        &self,
        method: &HttpMethod,
        args: &RequestArgs,
        limit: u64,
    ) -> crate::networking::ResponseLimitOutcome {
        self.0.send_with_response_limit(method, args, limit).await
    }
}

#[tokio::test]
async fn id_list_snapshot_decoder_limits_only_the_encoded_response() {
    use crate::networking::NetworkProvider;
    use crate::portable_id_list_ef::MAX_IMAGE_BYTES;

    let records = MAX_IMAGE_BYTES / RECORD.len() + 1;
    let size = records * RECORD.len();
    for fixed_limit_only in [false, true] {
        let mut server = Server::new_async().await;
        let (mut adapter, store) = store_client(StatsigOptions {
            id_lists_url: Some(format!("{}/manifest", server.url())),
            download_id_list_file_api: Some(server.url()),
            enable_id_list_elias_fano: Some(true),
            state_read_primary_attempts: Some(1),
            ..Default::default()
        });
        let _row = manifest(&mut server, GEN, size);
        let provider: Arc<dyn NetworkProvider> = Arc::new(FixedLimitProvider(Default::default()));
        let raw = if fixed_limit_only {
            adapter.set_network_provider_for_test(Arc::downgrade(&provider));
            raw_request(&mut server, RAW, 0)
        } else {
            let encoded = image_headers(offer(&mut server, RAW), b"", size)
                .with_body(vec![0; MAX_IMAGE_BYTES + 1])
                .expect(1)
                .create();
            let error = adapter.sync_id_lists().await.unwrap_err();
            assert!(
                error
                    .to_string()
                    .contains("snapshot exceeds maximum image size"),
                "{error}"
            );
            assert!(store.load_data().id_lists.is_empty());
            encoded.assert();
            encoded.remove();
            offer(&mut server, RAW)
        };
        let raw = raw.with_body(RECORD.repeat(records)).expect(1).create();
        adapter.sync_id_lists().await.unwrap();
        raw.assert();
        let data = store.load_data();
        assert_eq!(data.id_lists["users"].metadata.size, size as u64);
        assert!(data.id_lists["users"].ids.contains("AAAAAAAA"));
    }
}

#[tokio::test]
async fn id_list_snapshot_stripped_headers_never_publish_binary_as_raw() {
    let (_, single) = encode_prefix_v1(RECORD.as_bytes(), 0).unwrap().unwrap();
    assert_eq!(single.len(), 35);
    assert!(std::str::from_utf8(&single).is_ok());
    let ten_records = (0..10)
        .map(|i| format!("+AAAAAAA{i}\n"))
        .collect::<String>();
    let (_, ten) = encode_prefix_v1(ten_records.as_bytes(), 0)
        .unwrap()
        .unwrap();
    assert_eq!(ten[0], b'\n'); // A split inside the count can look like a complete raw line.
    for (image, split, raw_retry) in [
        (&single, None, true),
        (&single, None, false),
        (&single, Some(16), true),
        (&single, Some(1), true),
        (&ten, Some(1), true),
    ] {
        let total = image.len();
        let mut server = Server::new_async().await;
        let (adapter, store) = client(&server);
        let _row = manifest(&mut server, GEN, RECORD.len());
        let mut first =
            offer(&mut server, RAW).with_header("content-type", "application/octet-stream");
        let mut suffix = None;
        if let Some(split) = split {
            first = first
                .with_status(206)
                .with_header("content-range", &format!("bytes 0-{}/{total}", split - 1))
                .with_body(&image[..split]);
            suffix = Some(
                raw_request(&mut server, RAW, split)
                    .with_status(206)
                    .with_header("content-type", "application/octet-stream")
                    .with_header(
                        "content-range",
                        &format!("bytes {split}-{}/{total}", total - 1),
                    )
                    .with_body(&image[split..])
                    .expect(usize::from(split < 8))
                    .create(),
            );
        } else {
            first = first.with_body(image);
        }
        let first = first.expect(1).create();
        let retry = raw_request(&mut server, RAW, 0)
            .match_header("statsig-api-key", KEY)
            .with_header("content-type", "application/octet-stream")
            .with_body(if raw_retry { RECORD.as_bytes() } else { image })
            .expect(1)
            .create();
        let result = adapter.sync_id_lists().await;
        let data = store.load_data();
        if raw_retry {
            result.unwrap();
            assert_eq!(
                data.id_lists["users"].metadata.size,
                RECORD.len() as u64,
                "split {split:?}"
            );
            assert!(data.id_lists["users"].ids.contains("AAAAAAAA"));
        } else {
            assert!(result.is_err());
            assert!(data.id_lists.is_empty());
        }
        first.assert();
        retry.assert();
        if let Some(suffix) = suffix {
            suffix.assert();
        }
    }
}

#[tokio::test]
async fn id_list_snapshot_accepts_short_raw_lines_on_a_partial_response() {
    let mut server = Server::new_async().await;
    let (adapter, store) = client(&server);
    let _row = manifest(&mut server, GEN, 3);
    let first = offer(&mut server, RAW)
        .with_status(206)
        .with_header("content-range", "bytes 0-2/35")
        .with_body("+a\n")
        .expect(1)
        .create();
    adapter.sync_id_lists().await.unwrap();
    first.assert();
    let data = store.load_data();
    assert_eq!(data.id_lists["users"].metadata.size, 3);
    assert!(data.id_lists["users"].ids.contains("a"));
}

#[tokio::test]
async fn id_list_snapshot_stale_source_switch_skips_downloads() {
    let mut server = Server::new_async().await;
    let (adapter, store) = client(&server);
    let first = manifest(&mut server, GEN, 10);
    let initial = offer(&mut server, RAW).with_body(RECORD).expect(1).create();
    adapter.sync_id_lists().await.unwrap();
    first.remove();
    let installed = store.load_data().id_lists["users"].metadata.clone();
    let path = RAW.replace("company", "another");
    let stale = IdListMetadata {
        url: format!("https://fixture{path}"),
        creation_time: installed.creation_time - 1,
        ..installed.clone()
    };
    let _next = server
        .mock("POST", "/manifest")
        .with_body(json!({"users": stale}).to_string())
        .create();
    let skipped = server
        .mock("GET", path.as_str())
        .with_body("+BBBBBBBB\n")
        .expect(0)
        .create();
    for _ in 0..2 {
        adapter.sync_id_lists().await.unwrap();
        let data = store.load_data();
        let list = &data.id_lists["users"];
        assert_eq!(list.metadata.url, installed.url);
        assert_eq!(list.metadata.creation_time, installed.creation_time);
        assert!(list.ids.contains("AAAAAAAA"));
        assert!(!list.ids.contains("BBBBBBBB"));
    }
    initial.assert();
    skipped.assert();
    assert!(adapter.lazy_list_ready(
        adapter.base_sources(&adapter.current_listener().unwrap()),
        Some(&installed),
        &stale
    ));
}

#[tokio::test]
async fn id_list_snapshot_query_gateway_preserves_raw_routing() {
    let mut server = Server::new_async().await;
    let (adapter, store) =
        configured_client(&server, None, format!("{}/download?path=", server.url()));
    let _row = server.mock("POST", "/manifest").with_body(json!({"users":{
        "name":"users", "url":"https://origin/tenant/list", "fileID":"list", "size":10, "creationTime":1
    }}).to_string()).create();
    let raw = raw_request(&mut server, "/download?path=/tenant/list", 0)
        .with_body(RECORD)
        .expect(1)
        .create();
    adapter.sync_id_lists().await.unwrap();
    raw.assert();
    assert!(store.load_data().id_lists["users"].ids.contains("AAAAAAAA"));
}

#[tokio::test]
async fn initial_base_skips_body_on_late_start_and_resumes_at_covered_end() {
    for (ef, packed) in [(false, false), (true, false), (true, true)] {
        for lazy in [false, true] {
            let root = tempfile::tempdir().unwrap();
            let mut server = Server::new_async().await;
            let url = server.url();
            let options = StatsigOptions {
                id_lists_url: Some(format!("{url}/manifest")),
                download_id_list_file_api: (packed || !ef).then_some(url.clone()),
                enable_id_list_elias_fano: if ef { None } else { Some(false) },
                shared_id_lists_dir: Some(root.path().display().to_string()),
                lazy_load_id_lists: Some(lazy),
                ..Default::default()
            };
            let client = || {
                let (adapter, store) = store_client(options.clone());
                (Arc::new(adapter), store)
            };
            let prefix = "+AAAAAAAA\n+CCCCCCCC\n";
            let _row = manifest_at(&mut server, &format!("{url}{RAW}"), GEN, 1, 40);
            let first = if packed {
                let (end, bytes) = encode_prefix_v1(prefix.as_bytes(), 0).unwrap().unwrap();
                image_headers(offer(&mut server, RAW), &bytes, end).with_body(bytes)
            } else {
                raw_request(&mut server, RAW, 0).with_body(prefix)
            }
            .expect(1)
            .create();
            let (release, held) = std::sync::mpsc::channel();
            let held = Mutex::new(held);
            let tail = raw_request(&mut server, RAW, 20)
                .with_status(206)
                .with_header("content-range", "bytes 20-39/40")
                .with_chunked_body(move |writer| {
                    held.lock().recv_timeout(Duration::from_secs(10)).unwrap();
                    writer.write_all(b"-AAAAAAAA\n+BBBBBBBB\n")
                })
                .expect(1)
                .create();
            let (early, shared) = client();
            let (late, worker) = client();
            let runtime = StatsigRuntime::get_runtime();
            late.clone()
                .schedule_background_sync(&runtime)
                .await
                .unwrap();
            for (adapter, store) in [(&early, &shared), (&late, &worker)] {
                adapter.sync_id_lists().await.unwrap();
                if lazy {
                    assert!(store.load_data().id_lists.is_empty());
                    adapter.process_id_list("users").await.unwrap();
                    adapter.process_id_list("users").await.unwrap();
                }
            }
            wait_for_tail(|| tail.matched()).await;
            for store in [&shared, &worker] {
                let current = store.load_data();
                let list = &current.id_lists["users"];
                assert_eq!(list.metadata.size, 20);
                assert!(list.ids.is_mapped());
                assert!(list.ids.contains("AAAAAAAA"));
            }
            first.assert();
            release.send(()).unwrap();
            wait_for_tail(|| worker.load_data().id_lists["users"].metadata.size == 40).await;
            late.force_shutdown();
            tail.assert();
            let early = shared.load_data();
            let late = worker.load_data();
            let list = &late.id_lists["users"];
            assert_eq!(list.metadata.size, 40);
            assert_eq!(
                list.ids.base_digest(),
                early.id_lists["users"].ids.base_digest()
            );
            assert!(!list.ids.contains("AAAAAAAA"));
            assert!(list.ids.contains("BBBBBBBB"));
            assert!(early.id_lists["users"].ids.contains("AAAAAAAA"));
        }
    }
}

#[tokio::test]
async fn initial_base_adopts_prefix_published_during_download_and_polls_from_its_end() {
    let body = "+AAAAAAAA\n+CCCCCCCC\n-AAAAAAAA\n+BBBBBBBB\n";
    // The other worker publishes 20 bytes while this worker downloads 10 or 40.
    for downloaded in [10, 40] {
        let root = tempfile::tempdir().unwrap();
        let mut server = Server::new_async().await;
        let options = StatsigOptions {
            id_lists_url: Some(format!("{}/manifest", server.url())),
            download_id_list_file_api: Some(server.url()),
            enable_id_list_elias_fano: Some(true),
            shared_id_lists_dir: Some(root.path().display().to_string()),
            ..Default::default()
        };
        let (adapter, store) = store_client(options);
        let cache = adapter.initial_base_cache.clone().unwrap();
        let _row = manifest(&mut server, GEN, body.len());
        let (end, image) = encode_prefix_v1(&body.as_bytes()[..downloaded], 0)
            .unwrap()
            .unwrap();
        let snapshot = image_headers(offer(&mut server, RAW), &image, end)
            .with_body_from_request(move |_| {
                let metadata = IdListMetadata {
                    name: "users".into(),
                    file_id: Some(GEN.into()),
                    creation_time: 1,
                    size: 20,
                    url: RAW.into(),
                };
                let raw = DownloadedIdList::Raw {
                    changeset: body[..20].into(),
                    range: 0..20,
                };
                raw.prepare(metadata).offer(&cache, 20);
                image.clone()
            })
            .create();
        let tail = raw_request(&mut server, RAW, 20)
            .with_status(206)
            .with_header("content-range", "bytes 20-39/40")
            .with_body(&body[20..])
            .create();
        adapter.sync_id_lists().await.unwrap();
        snapshot.assert();
        let initial = &store.load_data().id_lists["users"];
        assert_eq!(initial.metadata.size, 20);
        assert!(initial.ids.is_mapped());
        assert!(initial.ids.contains("AAAAAAAA"));
        assert!(initial.ids.contains("CCCCCCCC"));
        assert!(!initial.ids.contains("BBBBBBBB"));

        adapter.sync_id_lists().await.unwrap();
        tail.assert();
        let updated = &store.load_data().id_lists["users"];
        assert_eq!(updated.metadata.size, 40);
        assert!(updated.ids.is_mapped());
        assert!(!updated.ids.contains("AAAAAAAA"));
        assert!(updated.ids.contains("BBBBBBBB"));
    }
}

#[test]
fn initial_base_keeps_unverified_raw_responses_private() {
    let root = tempfile::tempdir().unwrap();
    let options = StatsigOptions {
        enable_id_list_elias_fano: Some(true),
        shared_id_lists_dir: Some(root.path().display().to_string()),
        ..Default::default()
    };
    let cache = SharedInitialBaseCache::from_options(
        KEY,
        &options,
        &Arc::new(OpsStatsForInstance::disabled()),
    )
    .unwrap();
    let metadata = IdListMetadata {
        name: "users".into(),
        file_id: Some(GEN.into()),
        creation_time: 1,
        size: 10,
        url: RAW.into(),
    };
    for body in ["+AAAAAAAA", "invalid\n", "+ \n", "+AAAAAAAA\n+B\n"] {
        let raw = DownloadedIdList::Raw {
            changeset: body.to_owned(),
            range: 0..body.len() as u64,
        };
        assert!(matches!(
            raw.prepare(metadata.clone())
                .offer(&cache, metadata.size)
                .update,
            PreparedIdListUpdate::Raw(_)
        ));
    }
    assert!(std::fs::read_dir(root.path()).unwrap().next().is_none());
}
