use super::*;
use crate::StatsigOptions;
use crate::networking::HttpMethod;
use std::sync::Arc;

#[test]
fn retry_after_accepts_dates_and_precise_delays() {
    let now = SystemTime::UNIX_EPOCH;
    for (standard, precise, expected_ms) in [
        (Some("2"), Some("1375"), Some(1375)),
        (Some("3"), Some("1375"), Some(3000)),
        (Some("1"), Some("2300"), Some(2300)),
        (Some("0"), Some("0"), Some(0)),
        (
            Some("Thu, 01 Jan 1970 00:00:02 GMT"),
            Some("1375"),
            Some(2000),
        ),
        (None, Some("012"), Some(12)),
        (Some(" +10 "), Some("-1"), None),
        (Some("18446744073709551616"), Some("500"), Some(500)),
        (Some("bogus"), None, None),
    ] {
        assert_eq!(
            retry_after_delay(standard, precise, now),
            expected_ms.map(Duration::from_millis)
        );
    }
}

#[test]
fn a_shorter_hint_cannot_advance_pending_requests() {
    let cooldowns = ReadCooldowns::default();
    let key = (ReadKind::Specs, origin("http://upstream").unwrap());
    assert!(cooldowns.record(key.clone(), 0, Duration::MAX));
    let until = cooldowns.until(&key).unwrap();
    assert!(until > Instant::now() + Duration::from_secs(3600));
    assert!(cooldowns.record(key.clone(), 1, Duration::ZERO));
    assert_eq!(cooldowns.until(&key), Some(until));
}

fn client() -> NetworkClient {
    let options = StatsigOptions {
        experimental_flags: Some(["state_read_429_retry".into()].into()),
        ..Default::default()
    };
    NetworkClient::new("secret-test", None, Some(&options))
}

async fn read(client: &NetworkClient, kind: ReadKind, url: String) -> Result<(), NetworkError> {
    let request = RequestArgs {
        url,
        ..RequestArgs::new()
    };
    client
        .request_once(HttpMethod::GET, request, None, false, kind, 0)
        .await
        .map(|_| ())
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test]
async fn value_cooldown_defers_other_values_while_specs_proceed() {
    use wiremock::{Mock, MockServer, ResponseTemplate, matchers::path};

    let server = MockServer::start().await;
    let first = "/v1/dynamic_config_value/a";
    let second = "/v1/dynamic_config_value/b";
    let specs = "/v2/download_config_specs";
    Mock::given(path(first))
        .respond_with(ResponseTemplate::new(429).insert_header("Retry-After", "60"))
        .mount(&server)
        .await;
    Mock::given(path(specs))
        .respond_with(ResponseTemplate::new(200))
        .mount(&server)
        .await;

    let client = client();
    let url = |path: &str| format!("{}{path}", server.uri());
    let error = read(&client, ReadKind::Value, url(first))
        .await
        .unwrap_err();
    assert_eq!(error.status_code(), Some(429));
    // The cooldown exceeds the request timeout, so the second value is deferred locally.
    let error = read(&client, ReadKind::Value, url(second))
        .await
        .unwrap_err();
    assert_eq!(error.status_code(), Some(429));
    read(&client, ReadKind::Specs, url(specs)).await.unwrap();
    assert_eq!(server.received_requests().await.unwrap().len(), 2);
}

#[tokio::test]
async fn opaque_custom_provider_does_not_establish_429_provenance() {
    use crate::networking::NetworkProvider;

    struct Opaque;
    #[async_trait::async_trait]
    impl NetworkProvider for Opaque {
        async fn send(&self, _: &HttpMethod, _: &RequestArgs) -> Response {
            Response {
                status_code: Some(429),
                data: None,
                error: None,
            }
        }
    }
    let provider: Arc<dyn NetworkProvider> = Arc::new(Opaque);
    let mut client = client();
    client.set_network_provider_for_test(Arc::downgrade(&provider));
    let error = read(&client, ReadKind::Specs, "http://sfp/list".into())
        .await
        .unwrap_err();
    assert!(matches!(
        error,
        NetworkError::RequestNotRetryable(_, Some(429), _)
    ));
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test]
async fn only_same_origin_redirects_can_throttle_the_requested_origin() {
    use wiremock::{Mock, MockServer, ResponseTemplate, matchers::path};

    use crate::networking::retry::RetryDecision::{RetryAfterCooldown, Stop};

    let primary = MockServer::start().await;
    let other = MockServer::start().await;
    for server in [&primary, &other] {
        Mock::given(path("/limited"))
            .respond_with(ResponseTemplate::new(429).insert_header("Retry-After", "60"))
            .mount(server)
            .await;
    }
    let client = client();
    for (route, destination, expected) in [
        ("/offsite", format!("{}/limited", other.uri()), Stop),
        (
            "/signed",
            "/limited?signature=opaque".into(),
            RetryAfterCooldown,
        ),
    ] {
        Mock::given(path(route))
            .respond_with(ResponseTemplate::new(302).insert_header("Location", destination))
            .mount(&primary)
            .await;
        let error = read(
            &client,
            ReadKind::Specs,
            format!("{}{route}", primary.uri()),
        )
        .await
        .unwrap_err();
        assert_eq!(client.network_retry_decision(&error, 1), expected);
    }
    // A direct read from the other server still reaches it during the first server's cooldown.
    let error = read(&client, ReadKind::Specs, format!("{}/limited", other.uri()))
        .await
        .unwrap_err();
    assert_eq!(client.network_retry_decision(&error, 1), RetryAfterCooldown);
}

#[cfg(not(feature = "custom_network_provider"))]
#[tokio::test]
async fn a_stalled_error_body_cannot_delay_a_read_retry() {
    use tokio::{
        io::{AsyncReadExt, AsyncWriteExt},
        net::TcpListener,
    };

    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let url = format!("http://{}/file", listener.local_addr().unwrap());
    let client = client();
    let start = Instant::now();
    let respond = async {
        let (mut socket, _) = listener.accept().await.unwrap();
        let mut buffer = [0; 1024];
        assert!(socket.read(&mut buffer).await.unwrap() > 0);
        socket
            .write_all(
                b"HTTP/1.1 429 Too Many Requests\r\nRetry-After: 9\r\nContent-Length: 3\r\n\r\n",
            )
            .await
            .unwrap();
        socket // hold the connection open with the body unfinished
    };
    let (_, error) = tokio::time::timeout(Duration::from_secs(3), async {
        tokio::join!(respond, read(&client, ReadKind::Specs, url.clone()))
    })
    .await
    .unwrap();
    assert_eq!(error.unwrap_err().status_code(), Some(429));
    let until = client
        .read_cooldowns
        .as_ref()
        .unwrap()
        .until(&(ReadKind::Specs, origin(&url).unwrap()))
        .unwrap();
    assert!(until >= start + Duration::from_secs(9));
}

#[test]
fn cooldown_requires_opt_in() {
    for flag in [None, Some(""), Some("STATE_READ_429_RETRY")] {
        let options = StatsigOptions {
            experimental_flags: flag.map(|f| [f.to_owned()].into()),
            ..Default::default()
        };
        assert!(
            NetworkClient::new("secret-test", None, Some(&options))
                .read_cooldowns
                .is_none()
        );
    }
}
