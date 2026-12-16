#![cfg(feature = "testing")]

mod utils;

use prost::Message;
use serde_json::{Value, json};
use statsig_rust::{
    SpecAdapterConfig, SpecsAdapterType, SpecsSource, SpecsUpdate, Statsig, StatsigUser,
    networking::ResponseData, specs_response::statsig_config_specs as pb,
};
use std::{
    collections::HashSet,
    io::{Read, Write},
    sync::Arc,
    time::Duration,
};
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

fn adapter(kind: SpecsAdapterType, url: Option<String>) -> SpecAdapterConfig {
    SpecAdapterConfig {
        adapter_type: kind,
        specs_url: url,
        init_timeout_ms: 3000,
        authentication_mode: None,
        ca_cert_path: None,
        client_cert_path: None,
        client_key_path: None,
        domain_name: None,
    }
}

fn decode_frames(bytes: &[u8], zstd: bool) -> Vec<pb::SpecsEnvelope> {
    let mut raw = Vec::new();
    if zstd {
        raw = zstd::stream::decode_all(bytes).unwrap();
    } else {
        brotli::Decompressor::new(bytes, 4096)
            .read_to_end(&mut raw)
            .unwrap();
    }
    let mut remaining = raw.as_slice();
    let mut frames = Vec::new();
    while !remaining.is_empty() {
        frames.push(pb::SpecsEnvelope::decode_length_delimited(&mut remaining).unwrap());
    }
    frames
}

fn encode_frames(frames: &[pb::SpecsEnvelope], zstd: bool) -> Vec<u8> {
    let mut raw = Vec::new();
    for frame in frames {
        frame.encode_length_delimited(&mut raw).unwrap();
    }
    if zstd {
        return zstd::stream::encode_all(raw.as_slice(), 3).unwrap();
    }
    let mut bytes = Vec::new();
    {
        let mut writer = brotli::CompressorWriter::new(&mut bytes, 4096, 3, 22);
        writer.write_all(&raw).unwrap();
    }
    bytes
}

fn cached_bytes(store: &MockDataStore, codec: Option<bool>) -> Option<Vec<u8>> {
    match codec {
        None => store.stored_json_bytes(),
        Some(false) => store.stored_proto_bytes(),
        Some(true) => store.stored_zstd_proto_bytes(),
    }
}

async fn mixed_cache_roundtrip(codec: Option<bool>) {
    for lazy_first in [false, true] {
        for reader_lazy in [true, false] {
            // Keep each case's origin separate across concurrent Tokio test
            // runtimes; the SDK transport can retain pooled HTTP connections.
            let server = MockServer::builder().start().await;
            let eager = Blob::new(json!({"answer": "eager", "number": 9007199254740993_u64}));
            let lazy = Blob::new(json!({"answer": "lazy"}));
            eager.mount(&server, Duration::ZERO).await;
            lazy.mount(&server, Duration::ZERO).await;
            if let Some(zstd) = codec {
                let mut frames = decode_frames(
                    &protobuf_response(&lazy, Some("lazy"), 1, false, zstd)
                        .read_to_bytes()
                        .unwrap(),
                    zstd,
                );
                let mut eager_frame = decode_frames(
                    &protobuf_response(&eager, Some("eager"), 1, false, zstd)
                        .read_to_bytes()
                        .unwrap(),
                    zstd,
                )
                .remove(1);
                eager_frame.name = "eager_config".into();
                let mut eager_spec =
                    pb::Spec::decode(eager_frame.data.as_deref().unwrap()).unwrap();
                eager_spec.rules.push(pb::Rule {
                    id: "unused-rule".into(),
                    return_value: eager_spec.default_value.clone(),
                    remote_config_metadata: eager_spec.remote_config_metadata.clone(),
                    ..Default::default()
                });
                eager_frame.data = Some(eager_spec.encode_to_vec());
                frames.insert(if lazy_first { 2 } else { 1 }, eager_frame);
                Mock::given(method("GET"))
                    .and(path("/v2/download_config_specs"))
                    .respond_with(
                        ResponseTemplate::new(200)
                            .insert_header("content-type", "application/octet-stream")
                            .insert_header(
                                "content-encoding",
                                if zstd { "statsig-zstd" } else { "statsig-br" },
                            )
                            .set_body_bytes(encode_frames(&frames, zstd)),
                    )
                    .mount(&server)
                    .await;
            } else {
                let mut configs = vec![
                    ("eager_config", eager.config(Some("eager"), 1)),
                    (CONFIG_NAME, lazy.config(Some("lazy"), 1)),
                ];
                if lazy_first {
                    configs.reverse();
                }
                mount_dcs(&server, dcs(configs, 1)).await;
            }
            let store = Arc::new(MockDataStore::new_with_byte_cache(false).with_write_once());
            let mut options = options_for(&server);
            let opts = Arc::make_mut(&mut options);
            opts.data_store = Some(store.clone());
            opts.experimental_flags = Some(HashSet::from(["enable_dcs_zstd_datastore".into()]));
            opts.spec_adapters_config = Some(vec![adapter(
                SpecsAdapterType::NetworkHttp,
                opts.specs_url.clone(),
            )]);
            let leader = Statsig::new(SDK_KEY, Some(options.clone()));
            leader.initialize().await.unwrap();
            assert_eq!(eager.requests(&server).await, 1);
            assert_eq!(lazy.requests(&server).await, 0);
            store.wait_for_set_bytes_call().await;
            let cached = tokio::time::timeout(Duration::from_secs(2), async {
                loop {
                    if let Some(bytes) = cached_bytes(&store, codec) {
                        break bytes;
                    }
                    tokio::task::yield_now().await;
                }
            })
            .await
            .unwrap();
            leader.shutdown().await.unwrap();
            if let Some(zstd) = codec {
                let frames = decode_frames(&cached, zstd);
                let top = pb::SpecsTopLevel::decode(frames[0].data.as_deref().unwrap()).unwrap();
                assert_eq!(top.may_have_remote_config_metadata, Some(true));
                let config = |name: &str| {
                    pb::Spec::decode(
                        frames
                            .iter()
                            .find(|f| f.name == name)
                            .unwrap()
                            .data
                            .as_deref()
                            .unwrap(),
                    )
                    .unwrap()
                };
                let a = config("eager_config");
                assert!(
                    a.remote_config_metadata.is_none(),
                    "eager default must be persisted inline"
                );
                assert!(
                    a.rules[0].remote_config_metadata.is_none(),
                    "eager rule must be persisted inline"
                );
                assert_eq!(
                    config(CONFIG_NAME).remote_config_metadata.unwrap().sha256,
                    lazy.sha
                );
            } else {
                let body: Value = serde_json::from_slice(&cached).unwrap();
                assert!(body["dynamic_configs"]["eager_config"]["remoteConfigMetadata"].is_null());
                assert_eq!(
                    body["dynamic_configs"]["eager_config"]["defaultValue"]["answer"],
                    "eager"
                );
                assert_eq!(
                    body["dynamic_configs"][CONFIG_NAME]["remoteConfigMetadata"]["sha256"],
                    lazy.sha
                );
            }
            // The eager endpoint is unavailable on restart. Only B can be fetched.
            server.reset().await;
            lazy.mount(&server, Duration::ZERO).await;
            let opts = Arc::make_mut(&mut options);
            opts.enable_lazy_load_dc_to_lazy_load = Some(reader_lazy);
            opts.spec_adapters_config = Some(vec![adapter(SpecsAdapterType::DataStore, None)]);
            let follower = Statsig::new(SDK_KEY, Some(options));
            follower.initialize().await.unwrap();
            let user = StatsigUser::with_user_id("test");
            let value = follower.get_dynamic_config(&user, "eager_config");
            assert_eq!(value.value.get("answer"), Some(&json!("eager")));
            assert_eq!(
                value.value.get("number"),
                Some(&json!(9007199254740993_u64))
            );
            assert_eq!(eager.requests(&server).await, 0);
            if reader_lazy {
                assert_eq!(lazy.requests(&server).await, 0);
                follower
                    .get_context()
                    .spec_store
                    .resolve_dynamic_config_for_testing(CONFIG_NAME)
                    .await
                    .unwrap();
            }
            assert_eq!(
                follower
                    .get_dynamic_config(&user, CONFIG_NAME)
                    .value
                    .get("answer"),
                Some(&json!("lazy"))
            );
            assert_eq!(lazy.requests(&server).await, 1);
            if let (true, Some(zstd)) = (reader_lazy, codec) {
                // Hydrated A retains the producer checksum, so subsequent
                // deltas must still apply against the cached snapshot.
                let updated = Blob::new(json!({"answer": "updated lazy"}));
                updated.mount(&server, Duration::ZERO).await;
                let mut delta = protobuf_response(&updated, Some("lazy"), 2, true, zstd);
                let headers = std::collections::HashMap::from([
                    ("content-type".into(), "application/octet-stream".into()),
                    (
                        "content-encoding".into(),
                        if zstd { "statsig-zstd" } else { "statsig-br" }.into(),
                    ),
                    ("x-deltas-used".into(), "true".into()),
                ]);
                let mut frames = decode_frames(&delta.read_to_bytes().unwrap(), zstd);
                let frame = frames
                    .iter_mut()
                    .find(|frame| frame.kind == pb::SpecsEnvelopeKind::Checksums as i32)
                    .unwrap();
                let mut checksums =
                    pb::RulesetsChecksums::decode(frame.data.as_deref().unwrap()).unwrap();
                checksums
                    .field_checksums
                    .insert("dynamic_configs".into(), 3);
                frame.data = Some(checksums.encode_to_vec());
                let context = follower.get_context();
                context
                    .spec_store
                    .set_values(SpecsUpdate {
                        data: ResponseData::from_bytes_with_headers(
                            encode_frames(&frames, zstd),
                            Some(headers),
                        ),
                        source: SpecsSource::Bootstrap,
                        source_api: None,
                        received_at: 0,
                        has_updates: None,
                    })
                    .unwrap();
                assert!(
                    context
                        .spec_store
                        .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
                );
                context
                    .spec_store
                    .resolve_dynamic_config_for_testing(CONFIG_NAME)
                    .await
                    .unwrap();
                assert_eq!(
                    follower
                        .get_dynamic_config(&user, CONFIG_NAME)
                        .value
                        .get("answer"),
                    Some(&json!("updated lazy"))
                );
                assert_eq!(
                    follower
                        .get_dynamic_config(&user, "eager_config")
                        .value
                        .get("answer"),
                    Some(&json!("eager"))
                );
                assert_eq!(eager.requests(&server).await, 0);
                assert_eq!(updated.requests(&server).await, 1);
            }
            follower.shutdown().await.unwrap();
        }
    }
}

#[tokio::test]
async fn mixed_json_cache_preserves_eager_values_and_lazy_references() {
    mixed_cache_roundtrip(None).await;
}
#[tokio::test]
async fn mixed_brotli_cache_preserves_eager_values_and_lazy_references() {
    mixed_cache_roundtrip(Some(false)).await;
}
#[tokio::test]
async fn mixed_zstd_cache_preserves_eager_values_and_lazy_references() {
    mixed_cache_roundtrip(Some(true)).await;
}
