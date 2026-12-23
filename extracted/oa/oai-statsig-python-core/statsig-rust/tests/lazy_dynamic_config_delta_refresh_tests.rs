#![cfg(feature = "testing")]

mod utils;

use prost::Message;
use serde_json::json;
use statsig_rust::{
    SpecsSource, SpecsUpdate, Statsig, StatsigUser, networking::ResponseData,
    specs_response::statsig_config_specs as pb,
};
use std::{collections::HashMap, io::Read, io::Write, sync::Arc, time::Duration};
use utils::lazy_dynamic_configs::{
    Blob, CONFIG_NAME, HeldBlob, SDK_KEY, options_for, protobuf_response,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

const TEST_TIMEOUT: Duration = Duration::from_secs(5);

fn inline_or_delete_response(
    blob: &Blob,
    version: u64,
    delta: bool,
    zstd: bool,
    delete: bool,
) -> ResponseData {
    let bytes = protobuf_response(blob, Some("lazy"), version, delta, zstd)
        .read_to_bytes()
        .unwrap();
    let raw = if zstd {
        zstd::stream::decode_all(bytes.as_slice()).unwrap()
    } else {
        let mut raw = Vec::new();
        brotli::Decompressor::new(bytes.as_slice(), 4096)
            .read_to_end(&mut raw)
            .unwrap();
        raw
    };
    let mut remaining = raw.as_slice();
    let mut output = Vec::new();
    while !remaining.is_empty() {
        let mut frame = pb::SpecsEnvelope::decode_length_delimited(&mut remaining).unwrap();
        match pb::SpecsEnvelopeKind::try_from(frame.kind).unwrap() {
            pb::SpecsEnvelopeKind::TopLevel => {
                let mut top = pb::SpecsTopLevel::decode(frame.data.as_deref().unwrap()).unwrap();
                top.may_have_remote_config_metadata = Some(false);
                frame.data = Some(top.encode_to_vec());
            }
            pb::SpecsEnvelopeKind::DynamicConfig if delete => {
                frame = pb::SpecsEnvelope {
                    kind: pb::SpecsEnvelopeKind::Deletions as i32,
                    data: Some(
                        pb::RulesetsResponseDeletions {
                            dynamic_configs: vec![CONFIG_NAME.into()],
                            ..Default::default()
                        }
                        .encode_to_vec(),
                    ),
                    ..Default::default()
                };
            }
            pb::SpecsEnvelopeKind::DynamicConfig => {
                let mut spec = pb::Spec::decode(frame.data.as_deref().unwrap()).unwrap();
                spec.default_value = Some(pb::ReturnValue {
                    value: Some(pb::return_value::Value::RawValue(blob.body.clone())),
                });
                spec.remote_config_metadata = None;
                frame.data = Some(spec.encode_to_vec());
            }
            pb::SpecsEnvelopeKind::Checksums if delete => {
                let mut checksums =
                    pb::RulesetsChecksums::decode(frame.data.as_deref().unwrap()).unwrap();
                checksums
                    .field_checksums
                    .insert("dynamic_configs".into(), 0);
                frame.data = Some(checksums.encode_to_vec());
            }
            _ => {}
        }
        frame.encode_length_delimited(&mut output).unwrap();
    }
    let bytes = if zstd {
        zstd::stream::encode_all(output.as_slice(), 3).unwrap()
    } else {
        let mut bytes = Vec::new();
        {
            let mut writer = brotli::CompressorWriter::new(&mut bytes, 4096, 3, 22);
            writer.write_all(&output).unwrap();
        }
        bytes
    };
    let mut headers = HashMap::from([
        ("content-type".into(), "application/octet-stream".into()),
        (
            "content-encoding".into(),
            if zstd { "statsig-zstd" } else { "statsig-br" }.into(),
        ),
    ]);
    if delta {
        headers.insert("x-deltas-used".into(), "true".into());
    }
    ResponseData::from_bytes_with_headers(bytes, Some(headers))
}

async fn mount_initial(server: &MockServer, mut data: ResponseData, zstd: bool) {
    Mock::given(method("GET"))
        .and(path("/v2/download_config_specs"))
        .respond_with(
            ResponseTemplate::new(200)
                .insert_header("content-type", "application/octet-stream")
                .insert_header(
                    "content-encoding",
                    if zstd { "statsig-zstd" } else { "statsig-br" },
                )
                .set_body_bytes(data.read_to_bytes().unwrap()),
        )
        .mount(server)
        .await;
}

fn publish(sdk: &Statsig, data: ResponseData) {
    sdk.get_context()
        .spec_store
        .set_values(SpecsUpdate {
            data,
            source: SpecsSource::Network,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .expect("delta checksums match the latest producer revision");
}

fn assert_revision(sdk: &Statsig, version: u64, answer: Option<&str>) {
    let snapshot = sdk.specs_snapshot();
    assert_eq!(snapshot.time, version);
    assert_eq!(
        snapshot.checksum.as_deref(),
        Some(format!("snapshot-{version}").as_str())
    );
    let config = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
    if let Some(answer) = answer {
        assert_eq!(config.value.get("answer"), Some(&json!(answer)));
        assert_eq!(
            config.__evaluation.as_ref().unwrap().base.version,
            Some(version as u32)
        );
    } else {
        assert!(snapshot.dynamic_configs.is_empty());
        assert!(config.details.reason.contains("Unrecognized"));
    }
}

async fn update_while_refresh_is_pending(zstd: bool, delete: bool) {
    let server = MockServer::start().await;
    let first = Blob::new(json!({"answer": "first"}));
    let second = Blob::new(json!({"answer": "second"}));
    let third = Blob::new(json!({"answer": "third"}));
    let mut held = HeldBlob::new(&second).await;
    mount_initial(
        &server,
        inline_or_delete_response(&first, 1, false, zstd, false),
        zstd,
    )
    .await;
    let mut options = options_for(&server);
    Arc::make_mut(&mut options).remote_config_value_source_url = Some(held.uri.clone());
    let sdk = Statsig::new(SDK_KEY, Some(options));
    sdk.initialize().await.unwrap();
    assert_revision(&sdk, 1, Some("first"));

    publish(
        &sdk,
        protobuf_response(&second, Some("lazy"), 2, true, zstd),
    );
    held.wait_for_request().await;
    let store = sdk.get_context().spec_store;
    assert!(store.is_dynamic_config_deferred_for_testing(CONFIG_NAME));
    let serving = sdk.get_dynamic_config(&StatsigUser::with_user_id("test"), CONFIG_NAME);
    assert_eq!(serving.value.get("answer"), Some(&json!("first")));
    assert_eq!(serving.__evaluation.as_ref().unwrap().base.version, Some(1));

    // Poll a waiter before replacing/deleting the config so it retains v2's
    // slot. Awaiting it below exercises completion of that obsolete revision.
    let mut old_load = Box::pin(store.resolve_dynamic_config_for_testing(CONFIG_NAME));
    assert!(futures::poll!(old_load.as_mut()).is_pending());
    publish(
        &sdk,
        inline_or_delete_response(&third, 3, true, zstd, delete),
    );
    let answer = (!delete).then_some("third");
    assert_revision(&sdk, 3, answer);
    held.finish().await;
    let _ = tokio::time::timeout(TEST_TIMEOUT, old_load)
        .await
        .expect("the obsolete lazy revision completes");
    assert_revision(&sdk, 3, answer);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn protobuf_replacement_delta_uses_pending_producer_checksum() {
    for zstd in [false, true] {
        update_while_refresh_is_pending(zstd, false).await;
    }
}

#[tokio::test]
async fn protobuf_deletion_delta_uses_pending_producer_checksum() {
    for zstd in [false, true] {
        update_while_refresh_is_pending(zstd, true).await;
    }
}

#[tokio::test]
async fn protobuf_deltas_preserve_eager_loading_when_lazy_is_disabled_or_unset() {
    for zstd in [false, true] {
        for control in [None, Some(false)] {
            let server = MockServer::start().await;
            let first = Blob::new(json!({"answer": "first"}));
            let second = Blob::new(json!({"answer": "second"}));
            first.mount(&server, Duration::ZERO).await;
            mount_initial(
                &server,
                protobuf_response(&first, Some("lazy"), 1, false, zstd),
                zstd,
            )
            .await;
            let mut options = options_for(&server);
            Arc::make_mut(&mut options).enable_lazy_load_dc_to_lazy_load = control;
            let sdk = Statsig::new(SDK_KEY, Some(options));
            sdk.initialize().await.unwrap();
            assert_revision(&sdk, 1, Some("first"));
            assert_eq!(first.requests(&server).await, 1);
            assert!(
                !sdk.get_context()
                    .spec_store
                    .is_dynamic_config_deferred_for_testing(CONFIG_NAME)
            );
            publish(
                &sdk,
                inline_or_delete_response(&second, 2, true, zstd, false),
            );
            assert_revision(&sdk, 2, Some("second"));
            publish(
                &sdk,
                inline_or_delete_response(&second, 3, true, zstd, true),
            );
            assert_revision(&sdk, 3, None);
            sdk.shutdown().await.unwrap();
        }
    }
}
