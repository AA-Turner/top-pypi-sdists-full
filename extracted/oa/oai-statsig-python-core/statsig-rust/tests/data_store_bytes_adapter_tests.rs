mod utils;

pub mod data_store_bytes_adapter_tests {
    use crate::assert_eventually;
    use crate::utils::{
        helpers::load_contents,
        mock_data_store::MockDataStore,
        mock_scrapi::{Endpoint, EndpointStub, Method, MockScrapi, StubData},
    };
    use serde_json::json;
    use statsig_rust::{SpecAdapterConfig, SpecsAdapterType, SpecsSource, Statsig, StatsigOptions};
    use std::{
        collections::{HashMap, HashSet},
        io::Read,
        sync::Arc,
    };

    const EVAL_PROJ_PROTO_BYTES: &[u8] = include_bytes!("data/eval_proj_dcs.pb.br");
    const BG_SYNC_INTERVAL_MS: u32 = 20;

    #[tokio::test]
    async fn test_empty_data_store_initializes_from_http_then_caches_proto_and_json() {
        let data_store = Arc::new(MockDataStore::new_with_byte_cache(false));
        let (mock_scrapi, statsig) =
            setup_statsig_with_data_store_http("secret-ds-empty-http-fallback", data_store.clone())
                .await;

        stub_binary_dcs(&mock_scrapi, EVAL_PROJ_PROTO_BYTES, "statsig-br").await;

        let init_details = statsig.initialize_with_details().await.unwrap();
        assert!(init_details.init_success);
        assert_eq!(init_details.source, SpecsSource::Network);

        assert_eventually!(
            || data_store.stored_proto_bytes().as_deref() == Some(EVAL_PROJ_PROTO_BYTES)
        );

        let next_json = dcs_json_with_time_and_checksum(1_999_999_999_999, "json-after-proto");
        mock_scrapi.clear_requests();
        stub_dcs_with_json(&mock_scrapi, next_json.clone()).await;

        assert_eventually!(
            || mock_scrapi.times_called_for_endpoint(Endpoint::DownloadConfigSpecs) > 0
        );
        assert_eventually!(
            || data_store.stored_json_bytes().as_deref() == Some(next_json.as_bytes())
        );

        assert!(data_store.num_set_bytes_calls() >= 2);
        assert_eq!(data_store.num_set_calls(), 0);
    }

    #[tokio::test]
    async fn test_proto_data_store_initializes_then_network_json_replaces_cache() {
        let data_store = Arc::new(MockDataStore::with_proto_cache(EVAL_PROJ_PROTO_BYTES));
        let (mock_scrapi, statsig) =
            setup_statsig_with_data_store_http("secret-ds-proto-to-json", data_store.clone()).await;

        let next_json = dcs_json_with_time_and_checksum(1_999_999_999_999, "json-from-network");
        stub_dcs_with_json(&mock_scrapi, next_json.clone()).await;

        let init_details = statsig.initialize_with_details().await.unwrap();
        assert!(init_details.init_success);
        assert_eq!(
            init_details.source,
            SpecsSource::Adapter("DataStore".to_string())
        );
        assert_eq!(data_store.num_zstd_get_bytes_calls(), 0);
        assert_eq!(statsig.get_dynamic_config_list().len(), 9);

        assert_eventually!(
            || data_store.stored_json_bytes().as_deref() == Some(next_json.as_bytes())
        );
        assert_eventually!(|| statsig.get_dynamic_config_list().is_empty());
    }

    #[tokio::test]
    async fn test_json_data_store_initializes_then_network_proto_replaces_cache() {
        let cached_json = dcs_json_with_time_and_checksum(0, "cached-json");
        let data_store = Arc::new(MockDataStore::with_json_cache(&cached_json));
        let (mock_scrapi, statsig) =
            setup_statsig_with_data_store_http("secret-ds-json-to-proto", data_store.clone()).await;

        stub_binary_dcs(&mock_scrapi, EVAL_PROJ_PROTO_BYTES, "statsig-br").await;

        let init_details = statsig.initialize_with_details().await.unwrap();
        assert!(init_details.init_success);
        assert_eq!(
            init_details.source,
            SpecsSource::Adapter("DataStore".to_string())
        );
        assert!(statsig.get_dynamic_config_list().is_empty());

        assert_eventually!(
            || data_store.stored_proto_bytes().as_deref() == Some(EVAL_PROJ_PROTO_BYTES)
        );
        assert_eventually!(|| statsig.get_dynamic_config_list().len() == 9);
    }

    #[tokio::test]
    async fn test_data_store_bytes_failure_initializes_from_http_without_string_fallback() {
        let cached_json = dcs_json_with_time_and_checksum(0, "cached-json");
        let data_store = Arc::new(MockDataStore::with_json_cache(&cached_json));
        data_store.mock_get_bytes_error("get_bytes failed");
        let (mock_scrapi, statsig) =
            setup_statsig_with_data_store_http("secret-ds-bytes-failure", data_store.clone()).await;

        stub_binary_dcs(&mock_scrapi, EVAL_PROJ_PROTO_BYTES, "statsig-br").await;

        let init_details = statsig.initialize_with_details().await.unwrap();
        assert!(init_details.init_success);
        assert_eq!(init_details.source, SpecsSource::Network);
        assert_eq!(data_store.num_get_calls(), 0);

        assert_eventually!(
            || data_store.stored_proto_bytes().as_deref() == Some(EVAL_PROJ_PROTO_BYTES)
        );
    }

    #[tokio::test]
    async fn test_zstd_proto_data_store_initializes() {
        let zstd_bytes = zstd_fixture();
        let data_store = Arc::new(MockDataStore::with_zstd_proto_cache(&zstd_bytes));
        let (_mock_scrapi, statsig) =
            setup_statsig_with_data_store_http_and_zstd("secret-ds-zstd-proto", data_store.clone())
                .await;

        let init_details = statsig.initialize_with_details().await.unwrap();
        assert!(init_details.init_success);
        assert_eq!(
            init_details.source,
            SpecsSource::Adapter("DataStore".to_string())
        );
        assert!(data_store.num_zstd_get_bytes_calls() > 0);
        assert_eq!(statsig.get_dynamic_config_list().len(), 9);
    }

    #[tokio::test]
    async fn test_network_zstd_is_cached_under_zstd_key() {
        let zstd_bytes = zstd_fixture();
        let data_store = Arc::new(MockDataStore::new_with_byte_cache(false));
        let (mock_scrapi, statsig) = setup_statsig_with_data_store_http_and_zstd(
            "secret-ds-network-zstd",
            data_store.clone(),
        )
        .await;

        stub_binary_dcs(&mock_scrapi, &zstd_bytes, "statsig-zstd").await;

        let init_details = statsig.initialize_with_details().await.unwrap();
        assert!(init_details.init_success);
        assert_eq!(init_details.source, SpecsSource::Network);
        assert_eventually!(
            || data_store.stored_zstd_proto_bytes().as_deref() == Some(zstd_bytes.as_slice())
        );
        assert!(data_store.stored_proto_bytes().is_none());
    }

    #[tokio::test]
    async fn http_zstd_octet_stream_json_stays_json() {
        let json = dcs_json_with_time_and_checksum(1_999_999_999_999, "known-json");
        let wire = zstd::encode_all(json.as_bytes(), 1).unwrap();
        for flags in [None, Some(["enable_dcs_standard_zstd".into()].into())] {
            let store = Arc::new(MockDataStore::new_with_byte_cache(false));
            let (server, sdk) = setup_statsig_with_data_store_http_options(
                "secret-mislabeled-json",
                store.clone(),
                flags,
            )
            .await;
            stub_binary_dcs(&server, &wire, "zstd").await;
            assert_eq!(
                sdk.initialize_with_details().await.unwrap().source,
                SpecsSource::Network
            );
            assert_eventually!(|| store.stored_json_bytes().as_deref() == Some(json.as_bytes()));
            assert!(store.stored_proto_bytes().is_none());
            sdk.shutdown().await.unwrap();
        }
    }

    #[tokio::test]
    async fn http_zstd_full_restarts_from_default_datastore_without_network() {
        let sdk_key = "secret-standard-http-zstd-cache";
        let wire = zstd_fixture();
        let store = Arc::new(MockDataStore::new_with_byte_cache(false));
        let (server, writer) = setup_statsig_with_data_store_http_options(
            sdk_key,
            store.clone(),
            Some(["enable_dcs_standard_zstd".into()].into()),
        )
        .await;
        stub_binary_dcs(&server, &wire, "zstd").await;

        // The same SDK key does not share the writer's opt-in.
        for flags in [
            None,
            Some(HashSet::new()),
            Some(["ENABLE_DCS_STANDARD_ZSTD".into()].into()),
        ] {
            let empty = Arc::new(MockDataStore::new_with_byte_cache(false));
            let (server, sdk) =
                setup_statsig_with_data_store_http_options(sdk_key, empty.clone(), flags.clone())
                    .await;
            stub_binary_dcs(&server, &wire, "zstd").await;
            assert_eq!(
                sdk.initialize_with_details().await.unwrap().source,
                SpecsSource::NoValues,
                "flags={flags:?}"
            );
            assert_eq!(empty.num_set_bytes_calls(), 0);
            sdk.shutdown().await.unwrap();
        }

        assert_offline_restart(sdk_key, store, writer).await;
    }

    #[tokio::test]
    async fn negotiated_private_zstd_full_restarts_from_default_datastore_without_network() {
        let sdk_key = "secret-private-http-zstd-cache";
        let store = Arc::new(MockDataStore::new_with_byte_cache(false));
        let (server, writer) = setup_statsig_with_data_store_http_options(
            sdk_key,
            store.clone(),
            Some(["enable_dcs_standard_zstd".into()].into()),
        )
        .await;
        stub_binary_dcs(&server, &zstd_fixture(), "statsig-zstd").await;
        assert_offline_restart(sdk_key, store, writer).await;
    }

    async fn assert_offline_restart(sdk_key: &str, store: Arc<MockDataStore>, writer: Statsig) {
        let init = writer.initialize_with_details().await.unwrap();
        assert_eq!(init.source, SpecsSource::Network);
        let configs = writer.get_dynamic_config_list();
        assert_eq!(configs.len(), 9);

        assert_eventually!(|| store.stored_proto_bytes().is_some());
        writer.shutdown().await.unwrap();
        assert!(store.stored_json_bytes().is_none());
        assert!(store.stored_zstd_proto_bytes().is_none());
        let cached = store.stored_proto_bytes().unwrap();
        assert_eq!(decode_brotli(&cached), decode_brotli(EVAL_PROJ_PROTO_BYTES));

        // New SDK, no DCS stub and no opt-ins. Only the bytes just written
        // to the default datastore key can initialize it.
        let (_offline, reader) = setup_statsig_with_data_store_http(sdk_key, store).await;
        let restart = reader.initialize_with_details().await.unwrap();
        assert_eq!(restart.source, SpecsSource::Adapter("DataStore".into()));
        assert_eq!(reader.get_dynamic_config_list().len(), configs.len());
        reader.shutdown().await.unwrap();
    }

    async fn setup_statsig_with_data_store_http(
        sdk_key: &str,
        data_store: Arc<MockDataStore>,
    ) -> (MockScrapi, Statsig) {
        setup_statsig_with_data_store_http_options(sdk_key, data_store, None).await
    }

    async fn setup_statsig_with_data_store_http_and_zstd(
        sdk_key: &str,
        data_store: Arc<MockDataStore>,
    ) -> (MockScrapi, Statsig) {
        setup_statsig_with_data_store_http_options(
            sdk_key,
            data_store,
            Some(HashSet::from(["enable_dcs_zstd_datastore".to_string()])),
        )
        .await
    }

    async fn setup_statsig_with_data_store_http_options(
        sdk_key: &str,
        data_store: Arc<MockDataStore>,
        experimental_flags: Option<HashSet<String>>,
    ) -> (MockScrapi, Statsig) {
        std::env::set_var("STATSIG_RUNNING_TESTS", "true");

        let mock_scrapi = MockScrapi::new().await;
        stub_log_event(&mock_scrapi).await;

        let options = StatsigOptions {
            data_store: Some(data_store),
            specs_sync_interval_ms: Some(BG_SYNC_INTERVAL_MS),
            spec_adapters_config: Some(vec![
                SpecAdapterConfig {
                    adapter_type: SpecsAdapterType::DataStore,
                    init_timeout_ms: 3000,
                    specs_url: None,
                    authentication_mode: None,
                    ca_cert_path: None,
                    client_cert_path: None,
                    client_key_path: None,
                    domain_name: None,
                },
                SpecAdapterConfig {
                    adapter_type: SpecsAdapterType::NetworkHttp,
                    init_timeout_ms: 3000,
                    specs_url: Some(mock_scrapi.url_for_endpoint(Endpoint::DownloadConfigSpecs)),
                    authentication_mode: None,
                    ca_cert_path: None,
                    client_cert_path: None,
                    client_key_path: None,
                    domain_name: None,
                },
            ]),
            log_event_url: Some(mock_scrapi.url_for_endpoint(Endpoint::LogEvent)),
            experimental_flags,
            ..StatsigOptions::new()
        };

        let statsig = Statsig::new(sdk_key, Some(Arc::new(options)));

        (mock_scrapi, statsig)
    }

    async fn stub_dcs_with_json(mock_scrapi: &MockScrapi, data: String) {
        mock_scrapi.clear_stubs().await;
        stub_log_event(mock_scrapi).await;

        mock_scrapi
            .stub(EndpointStub {
                method: Method::GET,
                response: StubData::String(data),
                res_headers: Some(HashMap::from([(
                    "Content-Type".to_string(),
                    "application/json".to_string(),
                )])),
                ..EndpointStub::with_endpoint(Endpoint::DownloadConfigSpecs)
            })
            .await;
    }

    async fn stub_binary_dcs(mock_scrapi: &MockScrapi, data: &[u8], coding: &str) {
        mock_scrapi.clear_stubs().await;
        stub_log_event(mock_scrapi).await;

        mock_scrapi
            .stub(EndpointStub {
                method: Method::GET,
                response: StubData::Bytes(data.to_vec()),
                res_headers: Some(HashMap::from([
                    (
                        "Content-Type".to_string(),
                        "application/octet-stream".to_string(),
                    ),
                    ("Content-Encoding".to_string(), coding.to_string()),
                ])),
                ..EndpointStub::with_endpoint(Endpoint::DownloadConfigSpecs)
            })
            .await;
    }

    async fn stub_log_event(mock_scrapi: &MockScrapi) {
        mock_scrapi
            .stub(EndpointStub {
                method: Method::POST,
                response: StubData::String("{\"success\": true}".to_string()),
                ..EndpointStub::with_endpoint(Endpoint::LogEvent)
            })
            .await;
    }

    fn dcs_json_with_time_and_checksum(time: i64, checksum: &str) -> String {
        let mut dcs: HashMap<String, serde_json::Value> =
            serde_json::from_str(&load_contents("eval_proj_dcs.json")).unwrap();
        dcs.insert("time".to_string(), json!(time));
        dcs.insert("checksum".to_string(), json!(checksum));
        dcs.insert("dynamic_configs".to_string(), json!({}));
        serde_json::to_string(&dcs).unwrap()
    }

    fn zstd_fixture() -> Vec<u8> {
        zstd::encode_all(decode_brotli(EVAL_PROJ_PROTO_BYTES).as_slice(), 3).unwrap()
    }

    fn decode_brotli(brotli_bytes: &[u8]) -> Vec<u8> {
        let mut decoded = Vec::new();
        brotli::Decompressor::new(brotli_bytes, 4096)
            .read_to_end(&mut decoded)
            .unwrap();
        decoded
    }
}
