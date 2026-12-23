mod utils;
use std::sync::Arc;
use std::time::Duration;
use utils::{
    mock_scrapi::{Endpoint, EndpointStub, Method, MockScrapi, StubData},
    mock_specs_adapter::MockSpecsAdapter,
};

use statsig_rust::{
    Statsig, StatsigErr, StatsigOptions, StatsigUser,
    networking::{NetworkClient, RequestArgs},
};

const SDK_KEY: &str = "secret-key";

fn delayed_sdk(init_timeout_ms: Option<u64>) -> Statsig {
    Statsig::new(
        SDK_KEY,
        Some(Arc::new(StatsigOptions {
            specs_adapter: Some(Arc::new(MockSpecsAdapter::delayed(
                "tests/data/eval_proj_dcs.json",
                3_200,
            ))),
            init_timeout_ms,
            disable_all_logging: Some(true),
            disable_country_lookup: Some(true),
            ..StatsigOptions::new()
        })),
    )
}

#[tokio::test(start_paused = true)]
async fn test_initialize_without_timeout_can_exceed_three_seconds() {
    let statsig = delayed_sdk(None);
    let start = tokio::time::Instant::now();
    let details = statsig.initialize_with_details().await.unwrap();
    assert!(start.elapsed() > Duration::from_secs(3));
    assert!(details.init_success, "{details:?}");
    assert!(statsig.is_config_spec_ready());
    statsig.shutdown().await.unwrap();
}

#[tokio::test(start_paused = true)]
async fn test_initialize_timeout() {
    let statsig = delayed_sdk(Some(20));
    let start = tokio::time::Instant::now();
    let err = statsig.initialize().await.unwrap_err();
    assert!(matches!(err, StatsigErr::InitializationError(_)), "{err}");
    assert_eq!(start.elapsed(), Duration::from_millis(20));

    let user = StatsigUser::with_user_id("my_user".to_string());
    let result = statsig.get_feature_gate(&user, "public_dev_only");
    assert_eq!(result.details.reason, "Loading:Unrecognized");
    statsig.shutdown().await.unwrap();
}

#[tokio::test]
async fn test_timeout_logic() {
    let mock_scrapi = MockScrapi::new().await;
    let network_client = NetworkClient::new("secret_key", None, None);

    // Test for init request
    let init_request_args = RequestArgs {
        url: mock_scrapi.url_for_endpoint(Endpoint::DownloadConfigSpecs),
        timeout_ms: 20,
        ..RequestArgs::new()
    };

    mock_scrapi
        .stub(EndpointStub {
            delay_ms: 200, // 200 ms delay
            method: Method::POST,
            ..EndpointStub::with_endpoint(Endpoint::DownloadConfigSpecs)
        })
        .await;

    let response = network_client.post(init_request_args, None).await;
    // Assert that the request timed out
    assert!(response.is_err());
}

#[tokio::test]
async fn test_default_initial_http_request_can_exceed_three_seconds() {
    let mock_scrapi = MockScrapi::new().await;
    mock_scrapi
        .stub(EndpointStub {
            delay_ms: 3_200,
            response: StubData::String(
                std::fs::read_to_string("tests/data/eval_proj_dcs.json").unwrap(),
            ),
            ..EndpointStub::with_endpoint(Endpoint::DownloadConfigSpecs)
        })
        .await;
    mock_scrapi
        .stub(EndpointStub {
            method: Method::POST,
            response: StubData::String("{}".into()),
            ..EndpointStub::with_endpoint(Endpoint::GetIdLists)
        })
        .await;
    let statsig = Statsig::new(
        SDK_KEY,
        Some(Arc::new(StatsigOptions {
            id_lists_url: Some(mock_scrapi.url_for_endpoint(Endpoint::GetIdLists)),
            specs_url: Some(mock_scrapi.url_for_endpoint(Endpoint::DownloadConfigSpecs)),
            disable_all_logging: Some(true),
            disable_country_lookup: Some(true),
            ..StatsigOptions::new()
        })),
    );

    let details = tokio::time::timeout(
        std::time::Duration::from_secs(10),
        statsig.initialize_with_details(),
    )
    .await
    .expect("initial HTTP response must finish within its request budget")
    .unwrap();
    assert!(details.init_success, "{details:?}");
    assert!(statsig.is_config_spec_ready());
    assert_eq!(
        mock_scrapi
            .get_requests_for_endpoint(Endpoint::DownloadConfigSpecs)
            .len(),
        1
    );
    statsig.shutdown().await.unwrap();
}
