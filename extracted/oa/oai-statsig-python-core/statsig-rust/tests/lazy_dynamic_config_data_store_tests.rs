mod utils;

use serde_json::json;
use statsig_rust::{SpecAdapterConfig, SpecsAdapterType, Statsig, StatsigUser};
use std::{collections::HashSet, sync::Arc, time::Duration};
use utils::{
    lazy_dynamic_configs::{
        Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for, protobuf_response,
    },
    mock_data_store::MockDataStore,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

fn adapter(adapter_type: SpecsAdapterType, specs_url: Option<String>) -> SpecAdapterConfig {
    SpecAdapterConfig {
        adapter_type,
        specs_url,
        init_timeout_ms: 3000,
        authentication_mode: None,
        ca_cert_path: None,
        client_cert_path: None,
        client_key_path: None,
        domain_name: None,
    }
}

#[tokio::test]
async fn deferred_values_roundtrip_through_data_store_for_eager_rollback() {
    for protobuf in [None, Some(false), Some(true)] {
        let server = MockServer::start().await;
        let blob = Blob::new(json!({"answer": "hydrated"}));
        blob.mount(&server, Duration::ZERO).await;
        if let Some(zstd) = protobuf {
            let mut response = protobuf_response(&blob, Some("lazy"), 1, false, zstd);
            Mock::given(method("GET"))
                .and(path("/v2/download_config_specs"))
                .respond_with(
                    ResponseTemplate::new(200)
                        .insert_header("content-type", "application/octet-stream")
                        .insert_header(
                            "content-encoding",
                            if zstd { "statsig-zstd" } else { "statsig-br" },
                        )
                        .set_body_bytes(response.read_to_bytes().unwrap()),
                )
                .mount(&server)
                .await;
        } else {
            mount_dcs(
                &server,
                dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
            )
            .await;
        }
        let data_store = Arc::new(MockDataStore::new_with_byte_cache(false));
        let mut options = options_for(&server);
        let mutable = Arc::make_mut(&mut options);
        mutable.data_store = Some(data_store.clone());
        mutable.experimental_flags = Some(HashSet::from(["enable_dcs_zstd_datastore".into()]));
        mutable.spec_adapters_config = Some(vec![
            adapter(SpecsAdapterType::DataStore, None),
            adapter(SpecsAdapterType::NetworkHttp, mutable.specs_url.clone()),
        ]);
        let leader = Statsig::new(SDK_KEY, Some(options.clone()));
        leader.initialize().await.unwrap();
        assert!(
            leader
                .get_context()
                .spec_store
                .get_current_values()
                .is_none()
        );
        assert_eq!(blob.requests(&server).await, 0);
        tokio::time::timeout(Duration::from_secs(2), async {
            loop {
                let stored = match protobuf {
                    None => data_store.stored_json_bytes(),
                    Some(false) => data_store.stored_proto_bytes(),
                    Some(true) => data_store.stored_zstd_proto_bytes(),
                };
                if stored.is_some() {
                    break;
                }
                tokio::time::sleep(Duration::from_millis(5)).await;
            }
        })
        .await
        .unwrap();
        leader.shutdown().await.unwrap();

        let mutable = Arc::make_mut(&mut options);
        mutable.enable_lazy_load_dc_to_lazy_load = Some(false);
        mutable.spec_adapters_config = Some(vec![adapter(SpecsAdapterType::DataStore, None)]);
        let follower = Statsig::new(SDK_KEY, Some(options));
        follower.initialize().await.unwrap();
        assert_eq!(
            follower
                .get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME)
                .value
                .get("answer"),
            Some(&json!("hydrated"))
        );
        assert_eq!(blob.requests(&server).await, 1);
        follower.shutdown().await.unwrap();
    }
}
