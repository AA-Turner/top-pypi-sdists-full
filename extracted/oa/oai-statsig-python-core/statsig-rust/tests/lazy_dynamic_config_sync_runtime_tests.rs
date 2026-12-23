#![cfg(all(feature = "testing", not(feature = "custom_network_provider")))]

mod utils;

use serde_json::json;
use statsig_rust::{Statsig, StatsigUser};
use std::{
    sync::{
        Arc,
        atomic::{AtomicUsize, Ordering},
    },
    time::{Duration, Instant},
};
use utils::lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for};
use wiremock::MockServer;

#[test]
fn cold_sync_read_progresses_after_eager_connections_open_on_the_ambient_runtime() {
    // HTTP/2 discovery deliberately avoids direct probes when a system proxy is
    // configured. Re-exec this test with loopback routing without mutating the
    // environment used by other tests or reqwest's system-proxy cache.
    rusty_fork::fork(
        rusty_fork::rusty_fork_test_name!(
            cold_sync_read_progresses_after_eager_connections_open_on_the_ambient_runtime
        ),
        rusty_fork::rusty_fork_id!(),
        |command| {
            for key in [
                "HTTP_PROXY",
                "http_proxy",
                "HTTPS_PROXY",
                "https_proxy",
                "ALL_PROXY",
                "all_proxy",
            ] {
                command.env_remove(key);
            }
            command.env("NO_PROXY", "127.0.0.1,localhost,::1");
            command.env("no_proxy", "127.0.0.1,localhost,::1");
        },
        |child, _| {
            let status = child
                .wait_timeout(Duration::from_secs(30))
                .expect("wait for isolated lazy runtime test")
                .expect("lazy runtime test exceeded 30 seconds");
            assert!(
                status.success(),
                "isolated lazy runtime test failed: {status}"
            );
        },
        || {
            tokio::runtime::Builder::new_current_thread()
                .enable_all()
                .build()
                .unwrap()
                .block_on(check_current_thread_runtime());
        },
    )
    .expect("fork isolated lazy runtime test");
}

async fn check_current_thread_runtime() {
    for prefer_http2 in [false, true] {
        let (server_ready, receive_server) = std::sync::mpsc::sync_channel(1);
        let (stop_server, server_stopped) = tokio::sync::oneshot::channel();
        // The sync call blocks only the SDK's ambient executor, never its server.
        let server_thread = std::thread::spawn(move || {
            tokio::runtime::Builder::new_multi_thread()
                .worker_threads(2)
                .enable_all()
                .build()
                .unwrap()
                .block_on(async move {
                    use tokio::io::{AsyncReadExt, AsyncWriteExt};
                    use tokio::net::{TcpListener, TcpStream};

                    let server = Arc::new(MockServer::builder().start().await);
                    let lazy = Blob::new(json!({"answer": "loaded"}));
                    let eager = Blob::new(json!({"answer": "eager"}));
                    lazy.mount(&server, Duration::from_secs(2)).await;
                    eager.mount(&server, Duration::ZERO).await;
                    mount_dcs(
                        &server,
                        dcs(
                            [
                                (CONFIG_NAME, lazy.config(Some("lazy"), 1)),
                                ("eager", eager.config(None, 1)),
                            ],
                            1,
                        ),
                    )
                    .await;

                    // Relay the existing H1/H2 server and observe the wire preface
                    // so the HTTP/2 case cannot silently exercise only H1 fallback.
                    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
                    let origin = format!("http://{}", listener.local_addr().unwrap());
                    let upstream_addr = *server.address();
                    let h2_connections = Arc::new(AtomicUsize::new(0));
                    let observed_h2 = Arc::clone(&h2_connections);
                    let relay = tokio::spawn(async move {
                        while let Ok((mut downstream, _)) = listener.accept().await {
                            let observed_h2 = Arc::clone(&observed_h2);
                            tokio::spawn(async move {
                                let mut preface = [0; 24];
                                if downstream.read_exact(&mut preface).await.is_err() {
                                    return;
                                }
                                if &preface == b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n" {
                                    observed_h2.fetch_add(1, Ordering::SeqCst);
                                }
                                let mut upstream = TcpStream::connect(upstream_addr).await.unwrap();
                                upstream.write_all(&preface).await.unwrap();
                                let _ =
                                    tokio::io::copy_bidirectional(&mut downstream, &mut upstream)
                                        .await;
                            });
                        }
                    });
                    assert!(
                        server_ready
                            .send((server.clone(), lazy, eager, origin, h2_connections))
                            .is_ok()
                    );
                    let _ = server_stopped.await;
                    relay.abort();
                });
        });
        let (server, lazy, eager, origin, h2_connections) =
            receive_server.recv_timeout(Duration::from_secs(3)).unwrap();
        let mut options = options_for(&server);
        let settings = Arc::make_mut(&mut options);
        settings.specs_url = Some(format!("{origin}/v2/download_config_specs"));
        settings.remote_config_value_source_url = Some(origin);
        settings.prefer_http2 = Some(prefer_http2);
        settings.log_event_connection_reuse = Some(true);
        let sdk = Statsig::new(SDK_KEY, Some(options));
        sdk.initialize().await.unwrap();
        assert_eq!(eager.requests(&server).await, 1);
        assert_eq!(lazy.requests(&server).await, 0);
        // Let eager response drivers return their connections to the pool before
        // the sync lazy read prevents this current-thread executor from running.
        tokio::time::sleep(Duration::from_millis(10)).await;
        let config = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
        assert!(config.details.is_blob_unavailable());
        assert!(config.value.is_empty());
        // Keep this current-thread executor blocked after the fixed sync wait.
        // The owned background runtime must finish without its connection drivers.
        let deadline = Instant::now() + Duration::from_secs(5);
        while sdk
            .get_context()
            .spec_store
            .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
        {
            assert!(
                Instant::now() < deadline,
                "lazy load stalled with ambient runtime blocked"
            );
            std::thread::sleep(Duration::from_millis(5));
        }
        let config = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
        assert_eq!(config.value.get("answer"), Some(&json!("loaded")));
        assert_eq!(lazy.requests(&server).await, 1);
        if prefer_http2 && !cfg!(windows) {
            // One probe and one payload connection for each isolated provider.
            assert!(h2_connections.load(Ordering::SeqCst) >= 4);
        }
        sdk.shutdown().await.unwrap();
        drop(server);
        let _ = stop_server.send(());
        server_thread.join().unwrap();
    }
}
