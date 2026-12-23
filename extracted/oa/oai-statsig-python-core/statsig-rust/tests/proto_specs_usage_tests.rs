mod utils;
use serde_json::json;
use statsig_rust::{
    SpecsSource, SpecsUpdate, Statsig, StatsigOptions, StatsigUser, networking::ResponseData,
    output_logger,
};
use std::{collections::HashMap, sync::Arc};
use utils::mock_scrapi::{Endpoint, EndpointStub, Method, MockScrapi, StubData};

use crate::utils::{
    helpers::load_contents, mock_data_store::MockDataStore, mock_log_provider::MockLogProvider,
};

const KNOWN_CHECKSUM: &str = "8506699639233708000" /* eval_proj_dcs.json['checksum'] */;
const EVAL_PROJ_GATE_COUNT: usize = 69 /* eval_proj_dcs.json['feature_gates'].filter(g => g.entity === feature_gate).length */;
const EVAL_PROJ_DC_COUNT: usize = 9 /* eval_proj_dcs.json['dynamic_configs'].filter(dc => dc.entity === dynamic_config).length */;
const DEMO_PROJ_GATE_COUNT: usize = 7 /* demo_proj_dcs.json['feature_gates'].filter(g => g.entity === feature_gate).length */;

const EVAL_PROJ_PROTO_BYTES: &[u8] = include_bytes!("../tests/data/eval_proj_dcs.pb.br");
const DEMO_PROJ_PROTO_BYTES: &[u8] = include_bytes!("../tests/data/demo_proj_dcs.pb.br");
// Minimized from the live DCS payload for test_exp_5050_targeting/test_experiment_group,
// then regenerated through the protobuf writer so it carries the fixed condition enum.
const EXPERIMENT_GROUP_PROTO_BYTES: &[u8] =
    include_bytes!("../tests/data/experiment_group_condition.pb.br");

const INSTANT_SYNC_INTERVAL_MS: u32 = 1;
const DELAYED_SYNC_INTERVAL_MS: u32 = 100;

macro_rules! assert_gate_count {
    ($statsig:ident, $count:expr) => {
        assert_eq!($statsig.get_feature_gate_list().len(), $count);
    };
}

macro_rules! assert_dynamic_config_count {
    ($statsig:ident, $count:expr) => {
        assert_eq!($statsig.get_dynamic_config_list().len(), $count);
    };
}

#[tokio::test]
async fn test_proto_specs_initialize() {
    let (_, statsig) = setup("secret-proto-specs-usage-init", None).await;

    statsig.initialize().await.unwrap();

    let user = StatsigUser::with_user_id("a_user");
    let gate = statsig.check_gate(&user, "test_public");
    assert!(gate);
}

#[tokio::test]
async fn test_proto_specs_evaluate_experiment_group_condition_for_control_user() {
    let (mock_scrapi, statsig) = setup("secret-proto-experiment-group", None).await;
    restub_dcs_with_proto(&mock_scrapi, EXPERIMENT_GROUP_PROTO_BYTES).await;

    statsig.initialize().await.unwrap();

    let user = (0..100)
        .map(|index| StatsigUser::with_user_id(format!("experiment-group-user-{index}")))
        .find(|user| {
            statsig
                .get_experiment(user, "test_exp_5050_targeting")
                .group_name
                .as_deref()
                == Some("Control")
        })
        .expect("fixture should assign at least one test user to Control");

    let experiment = statsig.get_experiment(&user, "test_exp_5050_targeting");
    assert_eq!(experiment.group_name.as_deref(), Some("Control"));
    assert!(statsig.check_gate(&user, "test_experiment_group"));
}

#[tokio::test]
async fn test_proto_specs_request_accept_encoding_header() {
    let (server, sdk) = setup("secret-legacy-negotiation", None).await;
    assert!(sdk.initialize_with_details().await.unwrap().init_success);
    assert_offer(
        &server,
        "*/*",
        "statsig-zstd, statsig-br, gzip, deflate, br",
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn standard_negotiation_offers_both_zstd_names_and_accepts_private_codecs() {
    let zstd = zstd::stream::encode_all(brotli::Decompressor::new(EVAL_PROJ_PROTO_BYTES, 4096), 3)
        .unwrap();
    let with_store = StatsigOptions {
        data_store: Some(Arc::new(MockDataStore::new_with_byte_cache(false))),
        ..Default::default()
    };
    for (options, encoding, bytes) in [
        (
            StatsigOptions::default(),
            "statsig-br",
            EVAL_PROJ_PROTO_BYTES,
        ),
        (with_store, "statsig-zstd", zstd.as_slice()),
    ] {
        let options = StatsigOptions {
            experimental_flags: Some(["enable_dcs_standard_zstd".into()].into()),
            ..options
        };
        let (server, sdk) = setup(&format!("secret-negotiated-{encoding}"), Some(options)).await;
        restub_compressed_proto(
            &server,
            bytes,
            "Application/X-Protobuf; version=1",
            encoding,
        )
        .await;
        assert_eq!(
            sdk.initialize_with_details().await.unwrap().source,
            SpecsSource::Network
        );
        assert_offer(
            &server,
            "application/x-protobuf, application/octet-stream;q=0.9, application/json;q=0.8",
            "zstd, statsig-zstd, statsig-br, gzip, deflate, br",
        );
        assert_gate_count!(sdk, EVAL_PROJ_GATE_COUNT);
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn standard_negotiation_leaves_json_only_requests_unchanged() {
    let options = StatsigOptions {
        experimental_flags: Some(["enable_dcs_standard_zstd".into()].into()),
        ..Default::default()
    };
    assert_eq!(
        json_only_encoding(None).await,
        json_only_encoding(Some(&options)).await
    );
}

async fn json_only_encoding(options: Option<&StatsigOptions>) -> wiremock::http::HeaderValue {
    use statsig_rust::{SpecsInfo, SpecsSyncTrigger, StatsigHttpSpecsAdapter};

    let server = MockScrapi::new().await;
    restub_dcs_with_json(&server, load_contents("eval_proj_dcs.json")).await;
    let adapter = StatsigHttpSpecsAdapter::new(
        "secret-json-only",
        options,
        Some(server.url_for_endpoint(Endpoint::DownloadConfigSpecs)),
    );
    adapter
        .fetch_hydrated_specs_from_network(SpecsInfo::empty(), SpecsSyncTrigger::Initial)
        .await
        .unwrap();
    adapter.force_shutdown();

    let requests = server.get_requests_for_endpoint(Endpoint::DownloadConfigSpecs);
    let request = requests.first().unwrap();
    assert!(
        !request
            .url
            .query_pairs()
            .any(|(k, _)| k == "supports_proto")
    );
    assert!(!request.headers.contains_key("statsig-supports-proto"));
    assert_eq!(request.headers["accept"], "*/*");
    request.headers["accept-encoding"].clone()
}

fn assert_offer(server: &MockScrapi, accept: &str, encoding: &str) {
    let requests = server.get_requests_for_endpoint(Endpoint::DownloadConfigSpecs);
    let request = requests.first().expect("expected a config specs request");
    assert!(
        request
            .url
            .query_pairs()
            .any(|(k, v)| k == "supports_proto" && v == "true")
    );
    assert_eq!(request.headers["statsig-supports-proto"], "true");

    assert_eq!(request.headers["accept"], accept);
    assert_eq!(request.headers["accept-encoding"], encoding);
}

#[tokio::test]
async fn test_proto_specs_syncing() {
    std::env::set_var("STATSIG_RUNNING_TESTS", "true");

    let options = make_statsig_opts(INSTANT_SYNC_INTERVAL_MS);
    let (mock_scrapi, statsig) = setup("secret-proto-specs-usage-syncing", Some(options)).await;

    statsig.initialize().await.unwrap();

    assert_eventually!(|| mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 4);

    let user = StatsigUser::with_user_id("a_user");
    let gate = statsig.check_gate(&user, "test_public");
    assert!(gate);
}

#[tokio::test]
async fn test_proto_specs_syncing_corrupt_response() {
    std::env::set_var("STATSIG_RUNNING_TESTS", "true");

    let options = make_statsig_opts(INSTANT_SYNC_INTERVAL_MS);
    let (mock_scrapi, statsig) = setup("secret-proto-specs-usage-corrupt", Some(options)).await;

    statsig.initialize().await.unwrap();
    assert_eventually!(|| mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 2);

    let eval_proj_byte_len = EVAL_PROJ_PROTO_BYTES.len();
    let sub_slice = &EVAL_PROJ_PROTO_BYTES[..eval_proj_byte_len - 100];
    restub_dcs_with_proto(&mock_scrapi, sub_slice).await;

    assert_eventually!(|| mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 2);

    let user = StatsigUser::with_user_id("a_user");
    let gate = statsig.check_gate(&user, "test_public");
    assert!(gate);
}

#[tokio::test]
async fn test_response_swapping() {
    std::env::set_var("STATSIG_RUNNING_TESTS", "true");

    let options = make_statsig_opts(INSTANT_SYNC_INTERVAL_MS);
    let (mock_scrapi, statsig) = setup("secret-proto-specs-usage-swap", Some(options)).await;

    statsig.initialize().await.unwrap();

    reset_and_get_checksum(&statsig);

    mock_scrapi.clear_requests();

    assert_eventually!(|| mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 4);

    let checksum = reset_and_get_checksum(&statsig);

    // current should have been overwritten with the correct value at this point
    assert_eq!(checksum, KNOWN_CHECKSUM);
}

#[tokio::test]
async fn test_proto_then_json() {
    std::env::set_var("STATSIG_RUNNING_TESTS", "true");

    let options = make_statsig_opts(DELAYED_SYNC_INTERVAL_MS);
    let (mock_scrapi, statsig) = setup("secret-proto-then-json", Some(options)).await;

    statsig.initialize().await.unwrap();

    assert_gate_count!(statsig, EVAL_PROJ_GATE_COUNT);
    assert_dynamic_config_count!(statsig, EVAL_PROJ_DC_COUNT);

    let empty_dcs = load_dcs_json_with_time(1999999999999);
    restub_dcs_with_json(&mock_scrapi, empty_dcs).await;

    assert_eventually!(|| mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 4);
    assert_gate_count!(statsig, EVAL_PROJ_GATE_COUNT);
    assert_dynamic_config_count!(statsig, 0);
}

#[tokio::test]
async fn test_json_then_proto() {
    std::env::set_var("STATSIG_RUNNING_TESTS", "true");

    let options = make_statsig_opts(INSTANT_SYNC_INTERVAL_MS);

    let (mock_scrapi, statsig) = setup("secret-json-then-proto", Some(options)).await;

    restub_dcs_with_json(&mock_scrapi, load_dcs_json_with_time(0_i64)).await;

    statsig.initialize().await.unwrap();

    assert_gate_count!(statsig, EVAL_PROJ_GATE_COUNT);

    restub_dcs_with_proto(&mock_scrapi, DEMO_PROJ_PROTO_BYTES).await;

    assert_eventually!(|| mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 1);

    assert_gate_count!(statsig, DEMO_PROJ_GATE_COUNT);

    restub_dcs_with_proto(&mock_scrapi, EVAL_PROJ_PROTO_BYTES).await;

    assert_eventually!(|| mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 1);

    assert_gate_count!(statsig, EVAL_PROJ_GATE_COUNT);
}

#[tokio::test]
async fn test_proto_with_data_store() {
    std::env::set_var("STATSIG_RUNNING_TESTS", "true");

    let log_provider = Arc::new(MockLogProvider::new());
    let data_store = Arc::new(MockDataStore::new(true));

    let options = StatsigOptions {
        data_store: Some(data_store.clone()),
        specs_sync_interval_ms: Some(INSTANT_SYNC_INTERVAL_MS),
        fallback_to_statsig_api: Some(true),
        output_log_level: Some(output_logger::LogLevel::Debug),
        output_logger_provider: Some(log_provider.clone()),
        ..Default::default()
    };
    let (_mock_scrapi, statsig) =
        setup("secret-proto-then-json-with-data-store", Some(options)).await;

    statsig.initialize().await.unwrap();

    assert_eventually!(|| data_store.num_get_calls() > 3);
    assert!(data_store.num_set_calls() == 0);

    let error_logs = log_provider.get_error_logs();
    assert!(error_logs.is_empty());
}

async fn setup(key: &str, options_override: Option<StatsigOptions>) -> (MockScrapi, Statsig) {
    let mock_scrapi = MockScrapi::new().await;

    restub_dcs_with_proto(&mock_scrapi, EVAL_PROJ_PROTO_BYTES).await;

    mock_scrapi
        .stub(EndpointStub {
            method: Method::POST,
            response: StubData::String("{\"success\": true}".to_string()),
            ..EndpointStub::with_endpoint(Endpoint::LogEvent)
        })
        .await;

    let statsig = Statsig::new(
        key,
        Some(Arc::new(StatsigOptions {
            specs_url: Some(mock_scrapi.url_for_endpoint(Endpoint::DownloadConfigSpecs)),
            log_event_url: Some(mock_scrapi.url_for_endpoint(Endpoint::LogEvent)),
            ..options_override.unwrap_or_default()
        })),
    );

    (mock_scrapi, statsig)
}

fn make_statsig_opts(sync_interval_ms: u32) -> StatsigOptions {
    StatsigOptions {
        specs_sync_interval_ms: Some(sync_interval_ms),
        output_log_level: Some(output_logger::LogLevel::Debug),
        ..StatsigOptions::new()
    }
}

async fn restub_dcs_with_json(mock_scrapi: &MockScrapi, data: String) {
    mock_scrapi.reset_all().await;

    mock_scrapi
        .stub(EndpointStub {
            method: Method::GET,
            response: StubData::String(data),
            ..EndpointStub::with_endpoint(Endpoint::DownloadConfigSpecs)
        })
        .await;
}

async fn restub_dcs_with_proto(mock_scrapi: &MockScrapi, data: &[u8]) {
    restub_compressed_proto(mock_scrapi, data, "application/octet-stream", "statsig-br").await;
}

async fn restub_compressed_proto(
    mock_scrapi: &MockScrapi,
    data: &[u8],
    mime: &str,
    encoding: &str,
) {
    mock_scrapi.reset_all().await;
    mock_scrapi
        .stub(EndpointStub {
            method: Method::GET,
            response: StubData::Bytes(data.to_vec()),
            res_headers: Some(HashMap::from([
                ("Content-Type".to_string(), mime.to_string()),
                ("Content-Encoding".to_string(), encoding.to_string()),
            ])),
            ..EndpointStub::with_endpoint(Endpoint::DownloadConfigSpecs)
        })
        .await;
}

fn load_dcs_json_with_time(time: i64) -> String {
    let mut empty_dcs: HashMap<String, serde_json::Value> =
        serde_json::from_str(&load_contents("eval_proj_dcs.json")).unwrap();
    empty_dcs.insert("time".to_string(), json!(time));
    empty_dcs.insert("checksum".to_string(), json!("test-checksum"));
    empty_dcs.insert("dynamic_configs".to_string(), json!({}));
    serde_json::to_string(&empty_dcs).unwrap()
}

fn reset_and_get_checksum(statsig: &Statsig) -> String {
    let ctx = statsig.get_context();
    let mut curr_values = ctx.spec_store.get_current_values().unwrap_or_default();
    let curr_checksum = curr_values.checksum.clone().unwrap_or_default();

    curr_values.checksum = Some("__test_curr_values".to_string());
    ctx.spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&curr_values).unwrap()),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: None,
            has_updates: None,
        })
        .unwrap();

    curr_checksum
}
