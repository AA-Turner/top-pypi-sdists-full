use statsig_rust::{Statsig, StatsigOptions, StatsigUser};
use std::sync::Arc;
use wiremock::MockServer;

#[tokio::test]
async fn test_disable_network() {
    let server = MockServer::start().await;
    let options = StatsigOptions {
        specs_url: Some(format!("{}/v2/download_config_specs", server.uri())),
        id_lists_url: Some(format!("{}/v1/get_id_lists", server.uri())),
        log_event_url: Some(format!("{}/v1/log_event", server.uri())),
        enable_id_lists: Some(true),
        disable_network: Some(true),
        ..StatsigOptions::default()
    };
    let statsig = Statsig::new("secret-key", Some(Arc::new(options)));
    statsig.initialize().await.unwrap();
    statsig.log_event(
        &StatsigUser::with_user_id("test_user"),
        "test_event",
        None,
        None,
    );
    statsig.shutdown().await.unwrap();
    assert_eq!(server.received_requests().await.unwrap().len(), 0);
}
