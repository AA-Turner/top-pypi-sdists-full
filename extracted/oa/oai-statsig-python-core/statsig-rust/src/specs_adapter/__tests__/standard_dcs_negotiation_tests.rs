use super::*;
use wiremock::{
    Mock, MockServer, Request, ResponseTemplate,
    matchers::{header, method, query_param},
};

const PATH: &str = "/v2/download_config_specs";

async fn mock_cdn(attempts: i64) -> (MockServer, StatsigHttpSpecsAdapter, Arc<SpecStore>) {
    let origin = MockServer::start().await;
    let key = "secret-offer-test";
    let options = StatsigOptions {
        state_read_primary_attempts: Some(attempts),
        experimental_flags: Some(["enable_dcs_standard_zstd".into()].into()),
        ..Default::default()
    };
    let mut adapter = StatsigHttpSpecsAdapter::new(key, Some(&options), None);
    // Keep the default endpoint policy chosen by new(), but send the actual HTTP request to loopback.
    assert_eq!(adapter.specs_url, DEFAULT_CDN_SPECS_URL);
    adapter.specs_url = format!("{}{PATH}", origin.uri());
    let store = Arc::new(SpecStore::new(
        key,
        key.into(),
        StatsigRuntime::get_runtime(),
        Arc::default(),
        Some(&options),
    ));
    adapter.initialize_spec_store(store.clone());
    (origin, adapter, store)
}

fn assert_offer(req: &Request, expect_legacy: bool) {
    assert_eq!(req.url.path(), PATH);
    assert_eq!(req.headers["statsig-api-key"], "secret-offer-test");
    let accept = req.headers["accept"].to_str().unwrap();
    let encoding = req.headers["accept-encoding"].to_str().unwrap();
    assert!(accept.starts_with("application/x-protobuf"));
    assert!(encoding.starts_with("zstd,"));
    let expected = expect_legacy.then_some("true");
    assert_eq!(
        req.headers
            .get("statsig-supports-proto")
            .map(|h| h.to_str().unwrap()),
        expected
    );
    let hint = req
        .url
        .query_pairs()
        .find(|(k, _)| k == "supports_proto")
        .map(|(_, v)| v);
    assert_eq!(hint.as_deref(), expected);
}

#[tokio::test]
async fn auth_failure_does_not_retry_or_restore_hints() {
    let (server, adapter, _) = mock_cdn(2).await;
    Mock::given(method("GET"))
        .respond_with(ResponseTemplate::new(401))
        .mount(&server)
        .await;
    for _ in 0..2 {
        let error = adapter
            .fetch_specs_from_network(SpecsInfo::empty(), SpecsSyncTrigger::Manual)
            .await
            .err()
            .unwrap();
        assert_eq!(error.status_code(), Some(401));
    }
    let requests = server.received_requests().await.unwrap();
    assert_eq!(requests.len(), 2);
    for request in requests {
        assert_offer(&request, false);
    }
}

#[tokio::test]
async fn old_origin_can_supply_json_and_no_update_without_hints() {
    let (server, adapter, store) = mock_cdn(2).await;
    Mock::given(method("GET"))
        .respond_with(ResponseTemplate::new(200).set_body_raw(
            include_bytes!("../../../tests/data/demo_proj_dcs.json").as_slice(),
            "application/json",
        ))
        .up_to_n_times(1)
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .respond_with(
            ResponseTemplate::new(200).set_body_json(serde_json::json!({"has_updates":false})),
        )
        .mount(&server)
        .await;

    adapter
        .manually_sync_specs(SpecsInfo::empty(), SpecsSyncTrigger::Initial)
        .await
        .unwrap();
    let info = store.get_current_specs_info();
    let lcut = info.lcut.unwrap();
    assert!(lcut > 0);
    adapter
        .manually_sync_specs(info, SpecsSyncTrigger::Background)
        .await
        .unwrap();
    assert_eq!(store.get_current_specs_info().lcut, Some(lcut));
    let requests = server.received_requests().await.unwrap();
    assert_eq!(requests.len(), 2);
    for request in requests {
        assert_offer(&request, false);
    }
}

#[tokio::test]
async fn single_attempts_and_retries_keep_both_hints_but_only_406_restores_them_for_later_polls() {
    const PRIVATE_BROTLI: &[u8] = include_bytes!("../../../tests/data/demo_proj_dcs.pb.br");
    for (attempts, unhinted_status) in [(1, 406), (3, 406), (3, 503)] {
        let (server, adapter, store) = mock_cdn(attempts).await;
        Mock::given(method("GET"))
            .and(query_param("supports_proto", "true"))
            .and(header("statsig-supports-proto", "true"))
            .respond_with(
                ResponseTemplate::new(200)
                    .insert_header("content-encoding", "statsig-br")
                    .set_body_raw(PRIVATE_BROTLI, "application/octet-stream"),
            )
            .mount(&server)
            .await;
        Mock::given(method("GET"))
            .respond_with(ResponseTemplate::new(unhinted_status))
            .mount(&server)
            .await;

        adapter
            .manually_sync_specs(SpecsInfo::empty(), SpecsSyncTrigger::Initial)
            .await
            .unwrap();
        let info = store.get_current_specs_info();
        assert!(info.lcut.unwrap() > 0);
        let requests = server.received_requests().await.unwrap();
        assert_eq!(requests.len(), if attempts == 1 { 1 } else { 2 });
        if attempts > 1 {
            assert_offer(&requests[0], false);
        }
        assert_offer(requests.last().unwrap(), true);

        if attempts > 1 {
            adapter
                .manually_sync_specs(info, SpecsSyncTrigger::Background)
                .await
                .unwrap();
            let requests = server.received_requests().await.unwrap();
            let sticky = unhinted_status == 406;
            assert_eq!(requests.len(), if sticky { 3 } else { 4 });
            assert_offer(&requests[2], sticky);
            assert_offer(requests.last().unwrap(), true);
        }
    }
}
