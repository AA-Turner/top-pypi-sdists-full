use std::collections::HashMap;
use std::io::{Read, Write};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, mpsc};
use std::time::Duration;

use async_trait::async_trait;
use brotli::enc::BrotliEncoderParams;
use parking_lot::Mutex;
use prost::Message;
use rusty_fork::rusty_fork_test;
use serial_test::serial;

use crate::{
    ClientInitResponseOptions, FeatureGateEvaluationOptions, GCIRResponseFormat, SpecStore,
    SpecsCursorUpdate, SpecsSource, SpecsUpdate, SpecsUpdateListener, Statsig, StatsigErr,
    StatsigOptions, StatsigRuntime, StatsigUser,
    data_store_interface::{DataStoreResponse, DataStoreTrait, RequestPath},
    id_lists_adapter::{IdListMetadata, IdListUpdate, IdListsUpdateListener},
    interned_string::InternedString,
    interned_values::interned_store::{preload_mmap_v2_multi_for_test, write_mmap_v2_for_test},
    networking::ResponseData,
    observability::{
        observability_client_adapter::MetricType,
        ops_stats::{OPS_STATS, OpsStatsEvent},
    },
    output_logger::{
        LogLevel, OutputLogProvider, initialize_output_logger, shutdown_output_logger,
    },
    scoped_evaluation_request::ScopedEvaluationRequest,
    scoped_snapshot_registry::EvaluationEngine,
    sdk_event_emitter::{SdkEvent, SdkEventEmitter},
    specs_response::{
        spec_types::{ConditionOperator, SpecsResponseFull},
        statsig_config_specs as pb,
    },
    statsig_options::SnapshotEvaluationSessionInitOptions,
};

struct TestDataStore {
    supports_polling: bool,
    set_bytes_error: Option<&'static str>,
    calls: Mutex<Vec<(String, Option<String>)>>,
}

#[derive(Clone, Debug, PartialEq)]
enum RecordedLog {
    Warn(String, String),
    Init,
    Shutdown,
}

struct TestLogProvider {
    logs: Mutex<Vec<RecordedLog>>,
}

impl TestLogProvider {
    fn new() -> Self {
        Self {
            logs: Mutex::new(Vec::new()),
        }
    }
}

impl TestDataStore {
    fn new(supports_polling: bool) -> Self {
        Self {
            supports_polling,
            set_bytes_error: None,
            calls: Mutex::new(vec![]),
        }
    }

    fn new_with_set_bytes_failure(supports_polling: bool) -> Self {
        Self {
            set_bytes_error: Some("set_bytes failed"),
            ..Self::new(supports_polling)
        }
    }
}

#[async_trait]
impl DataStoreTrait for TestDataStore {
    async fn initialize(&self) -> Result<(), StatsigErr> {
        self.calls.lock().push(("initialize".to_string(), None));
        Ok(())
    }

    async fn shutdown(&self) -> Result<(), StatsigErr> {
        self.calls.lock().push(("shutdown".to_string(), None));
        Ok(())
    }

    async fn get(&self, key: &str) -> Result<DataStoreResponse, StatsigErr> {
        self.calls
            .lock()
            .push(("get".to_string(), Some(key.to_string())));

        Err(StatsigErr::DataStoreFailure("Failed to get".to_string()))
    }

    async fn set(&self, key: &str, value: &str, time: Option<u64>) -> Result<(), StatsigErr> {
        self.calls
            .lock()
            .push(("set".to_string(), Some(format!("{key}:{value}:{time:?}"))));
        Ok(())
    }

    async fn set_bytes(
        &self,
        key: &str,
        value: &[u8],
        time: Option<u64>,
        checksum: Option<String>,
    ) -> Result<(), StatsigErr> {
        self.calls.lock().push((
            "set_bytes".to_string(),
            Some(format!("{key}:{}:{time:?}:{checksum:?}", value.len())),
        ));

        match self.set_bytes_error {
            Some(message) => Err(StatsigErr::DataStoreFailure(message.to_string())),
            None => Err(StatsigErr::BytesNotImplemented),
        }
    }

    async fn support_polling_updates_for(&self, path: RequestPath) -> bool {
        self.calls.lock().push((
            "support_polling_updates_for".to_string(),
            Some(path.to_string()),
        ));
        self.supports_polling
    }
}

impl OutputLogProvider for TestLogProvider {
    fn initialize(&self) {
        self.logs.lock().push(RecordedLog::Init);
    }

    fn debug(&self, _tag: &str, _msg: String) {}

    fn info(&self, _tag: &str, _msg: String) {}

    fn warn(&self, tag: &str, msg: String) {
        self.logs
            .lock()
            .push(RecordedLog::Warn(tag.to_string(), msg));
    }

    fn error(&self, _tag: &str, _msg: String) {}

    fn shutdown(&self) {
        self.logs.lock().push(RecordedLog::Shutdown);
    }
}

#[derive(Default)]
struct DeltaOverrides {
    deletions: pb::RulesetsResponseDeletions,
    corrupt_checksums: bool,
    layer_map: Option<serde_json::Value>,
}

fn apply_eval_project(spec_store: &SpecStore) {
    spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(
                include_bytes!("../../tests/data/eval_proj_dcs.json").to_vec(),
            ),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: Some("initial".to_string()),
            has_updates: None,
        })
        .unwrap();
}

fn json_specs_with_dynamic_config(config: serde_json::Value) -> Vec<u8> {
    serde_json::to_vec(&serde_json::json!({
        "experiment_to_layer": {},
        "condition_map": {},
        "dynamic_configs": {
            "config": config
        },
        "feature_gates": {},
        "layer_configs": {},
        "has_updates": true,
        "time": 1
    }))
    .unwrap()
}

fn json_dynamic_config(
    default_value: serde_json::Value,
    rules: serde_json::Value,
) -> serde_json::Value {
    serde_json::json!({
        "type": "dynamic_config",
        "salt": "salt",
        "defaultValue": default_value,
        "enabled": true,
        "rules": rules,
        "idType": "userID",
        "entity": "dynamic_config",
    })
}

fn initialized_spec_store(name: &str) -> SpecStore {
    let spec_store = SpecStore::new(
        name,
        name.to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    apply_eval_project(&spec_store);
    spec_store
}

rusty_fork_test! {
#[test]
fn spec_store_preserves_session_update_mode_only_when_opted_in() {
    let mut artifact_config = json_dynamic_config(serde_json::json!({}), serde_json::json!([]));
    artifact_config["checksum"] = serde_json::json!("same-checksum");
    let artifact_payload = json_specs_with_dynamic_config(artifact_config.clone());
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("session-update-mode.mmap");
    write_mmap_v2_for_test(&artifact_payload, &path).unwrap();
    preload_mmap_v2_multi_for_test(&[("session-update-mode", &path)]).unwrap();

    artifact_config["sessionUpdateMode"] = serde_json::json!("live");
    let payload = json_specs_with_dynamic_config(artifact_config);
    let config_name = InternedString::from_string("config".to_string());

    let default_store = SpecStore::new(
        "session-update-mode",
        "session-update-mode".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    default_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(payload.clone()),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: Some("initial".to_string()),
            has_updates: None,
        })
        .unwrap();
    assert_eq!(
        default_store
            .load_data()
            .snapshot
            .dynamic_configs
            .get(&config_name)
            .unwrap()
            .session_update_mode(),
        None
    );

    let options = StatsigOptions::builder()
        .preserve_dcs_session_update_mode(Some(true))
        .build();
    let preserving_store = SpecStore::new(
        "session-update-mode",
        "session-update-mode".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        Some(&options),
    );
    preserving_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(payload),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: Some("initial".to_string()),
            has_updates: None,
        })
        .unwrap();
    assert_eq!(
        preserving_store
            .load_data()
            .snapshot
            .dynamic_configs
            .get(&config_name)
            .unwrap()
            .session_update_mode(),
        Some("live")
    );
}
}

#[test]
fn rejects_unhydrated_json_remote_config_metadata_before_publishing() {
    for config in [
        {
            let mut config = json_dynamic_config(
                serde_json::json!("https://statsigcdn.openai.com/v1/dynamic_config_value/test"),
                serde_json::json!([]),
            );
            config
                .as_object_mut()
                .unwrap()
                .insert("remoteConfigMetadata".to_string(), serde_json::json!({}));
            config
        },
        json_dynamic_config(
            serde_json::json!({}),
            serde_json::json!([{
                "name": "rule",
                "passPercentage": 100.0,
                "returnValue": "https://statsigcdn.openai.com/v1/dynamic_config_value/test",
                "id": "rule",
                "conditions": [],
                "idType": "userID",
                "remoteConfigMetadata": {},
            }]),
        ),
    ] {
        let spec_store = SpecStore::new(
            "unhydrated-json-metadata",
            "unhydrated-json-metadata".to_string(),
            StatsigRuntime::get_runtime(),
            Arc::new(SdkEventEmitter::default()),
            None,
        );
        let result = spec_store.set_values(SpecsUpdate {
            data: ResponseData::from_bytes(json_specs_with_dynamic_config(config)),
            source: SpecsSource::Bootstrap,
            received_at: 2_000,
            source_api: None,
            has_updates: None,
        });

        assert!(matches!(
            result,
            Err(StatsigErr::JsonParseError(_, message))
                if message.contains("before hydration")
        ));
    }
}

#[test]
fn rejects_escaped_unhydrated_json_remote_config_metadata_before_publishing() {
    let mut config = json_dynamic_config(
        serde_json::json!("https://statsigcdn.openai.com/v1/dynamic_config_value/test"),
        serde_json::json!([]),
    );
    config
        .as_object_mut()
        .unwrap()
        .insert("remoteConfigMetadata".to_string(), serde_json::json!({}));
    let payload = String::from_utf8(json_specs_with_dynamic_config(config))
        .unwrap()
        .replace("\"remoteConfigMetadata\"", "\"\\u0072emoteConfigMetadata\"");
    let spec_store = SpecStore::new(
        "escaped-json-metadata",
        "escaped-json-metadata".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );

    let result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(payload.into_bytes()),
        source: SpecsSource::Bootstrap,
        received_at: 2_000,
        source_api: None,
        has_updates: None,
    });

    assert!(matches!(
        result,
        Err(StatsigErr::JsonParseError(_, message))
            if message.contains("before hydration")
    ));
}

#[test]
fn rejects_unhydrated_json_metadata_without_decoding_raw_numbers() {
    let config = json_dynamic_config(
        serde_json::json!({}),
        serde_json::json!([{
            "name": "rule",
            "passPercentage": 100.0,
            "returnValue": "https://statsigcdn.openai.com/v1/dynamic_config_value/test",
            "id": "rule",
            "conditions": [],
            "idType": "userID",
            "remoteConfigMetadata": {},
        }]),
    );
    // Keep this number as a raw lexeme. Production serde_json::Value rejects
    // it without arbitrary_precision, while the Spec path accepts RawValue.
    let payload = String::from_utf8(json_specs_with_dynamic_config(config))
        .unwrap()
        .replacen(
            "\"defaultValue\":{}",
            "\"defaultValue\":{\"large\":1e400}",
            1,
        );
    assert!(payload.contains("\"large\":1e400"));

    let spec_store = SpecStore::new(
        "raw-number-json-metadata",
        "raw-number-json-metadata".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    let result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(payload.into_bytes()),
        source: SpecsSource::Bootstrap,
        received_at: 2_000,
        source_api: None,
        has_updates: None,
    });

    assert!(matches!(
        result,
        Err(StatsigErr::JsonParseError(_, message))
            if message.contains("before hydration")
    ));
}

#[test]
fn allows_remote_config_metadata_as_nested_user_json() {
    let spec_store = SpecStore::new(
        "nested-json-metadata",
        "nested-json-metadata".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    let result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(json_specs_with_dynamic_config(json_dynamic_config(
            serde_json::json!({ "remoteConfigMetadata": "ordinary user data" }),
            serde_json::json!([]),
        ))),
        source: SpecsSource::Bootstrap,
        received_at: 2_000,
        source_api: None,
        has_updates: None,
    });

    assert!(result.is_ok());
}

fn common_fields_json(values: &SpecsResponseFull) -> serde_json::Value {
    let mut json = serde_json::to_value(values).unwrap();
    let fields = json.as_object_mut().unwrap();
    for field in [
        "checksum",
        "company_id",
        "condition_map",
        "dynamic_configs",
        "feature_gates",
        "has_updates",
        "layer_configs",
        "param_stores",
        "response_format",
        "time",
    ] {
        fields.remove(field);
    }
    json
}

fn empty_field_checksums() -> HashMap<String, u64> {
    HashMap::from([
        ("condition_map".to_string(), 0),
        ("dynamic_configs".to_string(), 0),
        ("feature_gates".to_string(), 0),
        ("layer_configs".to_string(), 0),
        ("param_stores".to_string(), 0),
    ])
}

fn proto_headers(lcut: u64, checksum: &str) -> HashMap<String, String> {
    HashMap::from([
        (
            "content-type".to_string(),
            "application/octet-stream".to_string(),
        ),
        ("content-encoding".to_string(), "statsig-br".to_string()),
        ("x-since-time".to_string(), lcut.to_string()),
        ("x-checksum".to_string(), checksum.to_string()),
    ])
}

fn protobuf_delta(
    values: &SpecsResponseFull,
    lcut: u64,
    checksum: &str,
    overrides: DeltaOverrides,
) -> ResponseData {
    let DeltaOverrides {
        deletions,
        corrupt_checksums,
        layer_map,
    } = overrides;
    let mut rest = common_fields_json(values);
    if let Some(map) = layer_map {
        rest["experiment_to_layer"] = map;
    }
    let top_level = pb::SpecsTopLevel {
        has_updates: true,
        time: lcut,
        company_id: values.company_id.clone().unwrap_or_default(),
        response_format: values.response_format.clone().unwrap_or_default(),
        checksum: checksum.to_string(),
        rest: serde_json::to_vec(&rest).unwrap(),
        may_have_remote_config_metadata: None,
    };
    let mut checksums = empty_field_checksums();
    if corrupt_checksums {
        *checksums.get_mut("dynamic_configs").unwrap() += 1;
    }

    let envelopes = [
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::CopyPrev as i32,
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::TopLevel as i32,
            data: Some(top_level.encode_to_vec()),
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Deletions as i32,
            data: Some(deletions.encode_to_vec()),
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Checksums as i32,
            data: Some(
                pb::RulesetsChecksums {
                    field_checksums: checksums,
                }
                .encode_to_vec(),
            ),
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Done as i32,
            ..pb::SpecsEnvelope::default()
        },
    ];

    let mut encoded = Vec::new();
    for envelope in envelopes {
        envelope.encode_length_delimited(&mut encoded).unwrap();
    }

    let mut compressed = Vec::new();
    {
        let mut writer = brotli::CompressorWriter::with_params(
            &mut compressed,
            crate::specs_response::proto_stream_reader::BUFFER_SIZE,
            &BrotliEncoderParams::default(),
        );
        writer.write_all(&encoded).unwrap();
        writer.flush().unwrap();
    }

    ResponseData::from_bytes_with_headers(
        compressed,
        Some(HashMap::from([
            (
                "content-type".to_string(),
                "application/octet-stream".to_string(),
            ),
            ("content-encoding".to_string(), "statsig-br".to_string()),
        ])),
    )
}

#[tokio::test]
async fn layer_map_references_require_deltas_and_a_matching_baseline() {
    for deltas in [None, Some(false), Some(true)] {
        check_layer_map_reuse(deltas);
    }
}

fn check_layer_map_reuse(deltas: Option<bool>) {
    let options = StatsigOptions {
        enable_dcs_deltas: deltas,
        ..Default::default()
    };
    let store = SpecStore::new(
        "layer-map",
        "layer-map".into(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        Some(&options),
    );
    let mut bootstrap: serde_json::Value =
        serde_json::from_slice(include_bytes!("../../tests/data/eval_proj_dcs.json")).unwrap();
    bootstrap["experiment_to_layer"]["added"] = "x".repeat(4096).into();
    apply_delta(
        &store,
        ResponseData::from_bytes(serde_json::to_vec(&bootstrap).unwrap()),
        SpecsSource::Network,
        "initial",
    )
    .unwrap();
    let initial = store.load_data();
    let cursor = store.get_current_specs_info();
    assert!(store.experiment_to_layer_sha256(&cursor).is_none());
    let mut values = store.get_current_values().unwrap();
    let send = |values: &SpecsResponseFull, overrides| {
        let time = store.load_data().lcut() + 1;
        apply_delta(
            &store,
            protobuf_delta(values, time, &time.to_string(), overrides),
            SpecsSource::Network,
            "proxy",
        )
    };
    // The first inline protobuf map is identical to the JSON snapshot.
    // Even a cursor-only update must establish the digest for the next poll.
    send(&values, DeltaOverrides::default()).unwrap();
    let updated = store.load_data();
    assert_eq!(updated.lcut(), initial.lcut() + 1);
    assert!(Arc::ptr_eq(&initial.snapshot, &updated.snapshot));
    let digest = || store.experiment_to_layer_sha256(&store.get_current_specs_info());
    if deltas != Some(true) {
        assert!(digest().is_none());
        assert_eq!(
            store.load_data().snapshot.experiment_to_layer,
            values.experiment_to_layer
        );
        return;
    }
    let reference = format!(
        "sha256:{}",
        crate::hashing::lowercase_hex(&digest().unwrap())
    );
    let compact = || DeltaOverrides {
        layer_map: Some(reference.clone().into()),
        ..Default::default()
    };
    assert!(store.experiment_to_layer_sha256(&cursor).is_none());

    // An exact inline repeat can still carry a meaningful metadata change.
    let original = digest().unwrap();
    values.default_environment = Some("inline".into());
    send(&values, DeltaOverrides::default()).unwrap();
    let inline = store.load_data();
    assert_eq!(
        inline.snapshot.default_environment,
        values.default_environment
    );
    assert_eq!(
        inline.snapshot.experiment_to_layer,
        values.experiment_to_layer
    );
    assert_eq!(digest(), Some(original));

    values.default_environment = Some("changed".into());
    send(&values, compact()).unwrap();
    let current = store.load_data();
    assert!(Arc::ptr_eq(
        &updated.snapshot.experiment_to_layer,
        &current.snapshot.experiment_to_layer,
    ));
    assert_eq!(
        current.snapshot.experiment_to_layer,
        values.experiment_to_layer
    );
    assert_eq!(
        current.snapshot.default_environment,
        values.default_environment
    );
    assert!(matches!(
        send(
            &values,
            DeltaOverrides {
                layer_map: Some(format!("sha256:{}", "0".repeat(64)).into()),
                ..Default::default()
            }
        ),
        Err(StatsigErr::ChecksumFailure(_))
    ));
    assert_eq!(store.load_data().lcut(), current.lcut());
    let mut missing = compact();
    missing.deletions.experiment_to_layer.push("absent".into());
    let expected_digest = digest();
    send(&values, missing).unwrap();
    assert_eq!(digest(), expected_digest);
    assert!(Arc::ptr_eq(
        &current.snapshot.experiment_to_layer,
        &store.load_data().snapshot.experiment_to_layer,
    ));

    let mut removed = compact();
    removed.deletions.experiment_to_layer.push("added".into());
    send(&values, removed).unwrap();
    assert!(current.snapshot.experiment_to_layer.contains_key("added"));
    assert!(
        !store
            .load_data()
            .snapshot
            .experiment_to_layer
            .contains_key("added")
    );
    assert!(digest().is_none());
    assert!(matches!(
        send(&values, compact()),
        Err(StatsigErr::ChecksumFailure(_))
    ));

    // Re-sending the original bytes must restore a deleted entry. Changing
    // a value without changing its length must invalidate the old reference.
    send(&values, DeltaOverrides::default()).unwrap();
    assert_eq!(
        store.load_data().snapshot.experiment_to_layer,
        values.experiment_to_layer
    );
    assert_eq!(digest(), Some(original));
    Arc::make_mut(&mut values.experiment_to_layer).insert("added".into(), "y".repeat(4096));
    send(&values, DeltaOverrides::default()).unwrap();
    assert_ne!(digest().unwrap(), original);
    assert_eq!(
        store.load_data().snapshot.experiment_to_layer,
        values.experiment_to_layer
    );
    assert!(matches!(
        send(&values, compact()),
        Err(StatsigErr::ChecksumFailure(_))
    ));

    // Two absent digests do not prove equality. Small maps still need to
    // be decoded and validated, even after the previous digest was cleared.
    Arc::make_mut(&mut values.experiment_to_layer).clear();
    send(&values, DeltaOverrides::default()).unwrap();
    assert!(digest().is_none());
    let before = store.load_data();
    assert!(matches!(
        send(&values, DeltaOverrides {
            layer_map: Some(serde_json::json!({"added": 7})),
            ..Default::default()
        }),
        Err(StatsigErr::ProtobufParseError(tag, _)) if tag == "proto::experiment_to_layer"
    ));
    assert_eq!(store.load_data().lcut(), before.lcut());
    Arc::make_mut(&mut values.experiment_to_layer).insert("added".into(), "small".into());
    send(&values, DeltaOverrides::default()).unwrap();
    assert_eq!(
        store.load_data().snapshot.experiment_to_layer,
        values.experiment_to_layer
    );
    assert!(digest().is_none());
}

fn zstd_delta(mut brotli_delta: ResponseData) -> ResponseData {
    let brotli_bytes = brotli_delta.read_to_bytes().unwrap();
    let mut encoded = Vec::new();
    brotli::Decompressor::new(
        brotli_bytes.as_slice(),
        crate::specs_response::proto_stream_reader::BUFFER_SIZE,
    )
    .read_to_end(&mut encoded)
    .unwrap();

    ResponseData::from_bytes_with_headers(
        zstd::stream::encode_all(encoded.as_slice(), 3).unwrap(),
        Some(HashMap::from([
            (
                "content-type".to_string(),
                "application/octet-stream".to_string(),
            ),
            ("content-encoding".to_string(), "statsig-zstd".to_string()),
            ("x-deltas-used".to_string(), "true".to_string()),
        ])),
    )
}

fn zstd_full(mut brotli_full: ResponseData) -> ResponseData {
    let brotli_bytes = brotli_full.read_to_bytes().unwrap();
    let mut encoded = Vec::new();
    brotli::Decompressor::new(
        brotli_bytes.as_slice(),
        crate::specs_response::proto_stream_reader::BUFFER_SIZE,
    )
    .read_to_end(&mut encoded)
    .unwrap();

    ResponseData::from_bytes_with_headers(
        zstd::stream::encode_all(encoded.as_slice(), 3).unwrap(),
        Some(HashMap::from([
            (
                "content-type".to_string(),
                "application/octet-stream".to_string(),
            ),
            ("content-encoding".to_string(), "statsig-zstd".to_string()),
        ])),
    )
}

fn apply_delta(
    spec_store: &SpecStore,
    data: ResponseData,
    source: SpecsSource,
    source_api: &str,
) -> Result<(), StatsigErr> {
    spec_store.set_values(SpecsUpdate {
        data,
        source,
        received_at: 3000,
        source_api: Some(source_api.to_string()),
        has_updates: None,
    })
}

async fn receive_proto_outcome(
    receiver: &mut tokio::sync::broadcast::Receiver<OpsStatsEvent>,
    timeout: Duration,
) -> Option<String> {
    tokio::time::timeout(timeout, async {
        loop {
            let OpsStatsEvent::Observability(event) = receiver.recv().await.ok()? else {
                continue;
            };
            if event.metric_name == "config_proto_update.count" {
                return event.tags.and_then(|mut tags| tags.remove("outcome"));
            }
        }
    })
    .await
    .ok()
    .flatten()
}

async fn receive_proto_latency(
    receiver: &mut tokio::sync::broadcast::Receiver<OpsStatsEvent>,
    timeout: Duration,
) -> Option<(String, f64)> {
    tokio::time::timeout(timeout, async {
        loop {
            let OpsStatsEvent::Observability(event) = receiver.recv().await.ok()? else {
                continue;
            };
            if event.metric_name == "config_proto_update.latency" {
                assert!(matches!(&event.metric_type, MetricType::Dist));
                let outcome = event.tags?.remove("outcome")?;
                return Some((outcome, event.value));
            }
        }
    })
    .await
    .ok()
    .flatten()
}

async fn receive_spec_decode_tags(
    receiver: &mut tokio::sync::broadcast::Receiver<OpsStatsEvent>,
    timeout: Duration,
) -> Option<HashMap<String, String>> {
    tokio::time::timeout(timeout, async {
        loop {
            let OpsStatsEvent::Observability(event) = receiver.recv().await.ok()? else {
                continue;
            };
            if event.metric_name == "interned_mmap.spec_decode.count" {
                assert!(matches!(&event.metric_type, MetricType::Increment));
                return event.tags;
            }
        }
    })
    .await
    .ok()
    .flatten()
}

#[tokio::test]
#[serial]
async fn test_spec_decode_metric_reports_owned_materialized_updates_only() {
    let sdk_key = "secret-owned-metric-test";
    let ops_stats = OPS_STATS.get_for_instance(sdk_key);
    let mut receiver = ops_stats.subscribe_for_test();
    let store = SpecStore::new(
        sdk_key,
        sdk_key.to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );

    store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(
                br#"{
                    "experiment_to_layer": {},
                    "condition_map": {},
                    "dynamic_configs": {},
                    "feature_gates": {
                        "owned_metric_gate": {
                            "type": "feature_gate",
                            "salt": "owned-metric-salt",
                            "defaultValue": false,
                            "enabled": true,
                            "rules": [],
                            "idType": "userID",
                            "entity": "feature_gate"
                        }
                    },
                    "layer_configs": {},
                    "has_updates": true,
                    "time": 1
                }"#
                .to_vec(),
            ),
            source: SpecsSource::Network,
            received_at: 2_000,
            source_api: None,
            has_updates: None,
        })
        .unwrap();

    let tags = receive_spec_decode_tags(&mut receiver, Duration::from_millis(100))
        .await
        .expect("materialized update should emit spec decode telemetry");
    assert_eq!(tags.get("source").map(String::as_str), Some("owned"));
    assert_eq!(
        tags.get("reason").map(String::as_str),
        Some("spec_preload_unavailable")
    );
    assert_eq!(
        tags.get("sdk_key").map(String::as_str),
        Some("secret-owned-")
    );

    store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(
                br#"{
                    "experiment_to_layer": {},
                    "condition_map": {},
                    "dynamic_configs": {},
                    "feature_gates": {},
                    "layer_configs": {},
                    "has_updates": true,
                    "time": 2
                }"#
                .to_vec(),
            ),
            source: SpecsSource::Network,
            received_at: 2_001,
            source_api: None,
            has_updates: None,
        })
        .unwrap();
    assert_eq!(
        receive_spec_decode_tags(&mut receiver, Duration::from_millis(100)).await,
        None
    );

    store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(br#"{"has_updates":false}"#.to_vec()),
            source: SpecsSource::Network,
            received_at: 2_002,
            source_api: None,
            has_updates: Some(false),
        })
        .unwrap();
    assert_eq!(
        receive_spec_decode_tags(&mut receiver, Duration::from_millis(100)).await,
        None
    );
}

#[tokio::test]
async fn test_spec_store_data_store_updates_forwarded_to_data_store() {
    let data_store = Arc::new(TestDataStore::new(true));

    let options = StatsigOptions {
        data_store: Some(data_store.clone()),
        ..StatsigOptions::default()
    };

    let spec_store = SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        Some(&options),
    );

    let contents = include_bytes!("../../tests/data/eval_proj_dcs.json");
    let update_result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(contents.to_vec()),
        source: SpecsSource::Network,
        received_at: 2000,
        source_api: None,
        has_updates: None,
    });

    assert!(update_result.is_ok());

    // data store updates are async, so we need to wait for them to complete
    tokio::time::sleep(std::time::Duration::from_millis(100)).await;

    let calls = data_store.calls.lock();

    assert_eq!(calls.len(), 2);
    assert_eq!(calls[0].0, "set_bytes");
    assert_eq!(calls[1].0, "set");

    let bytes_call_value = calls[0].1.as_ref().unwrap();
    assert!(bytes_call_value.starts_with("test:"));

    let call_value = calls[1].1.as_ref().unwrap();
    assert!(call_value.len() > 100);
    assert!(call_value.contains("\"feature_gates\""));
}

#[tokio::test]
async fn test_spec_store_data_store_string_fallback_requires_bytes_not_implemented() {
    let data_store = Arc::new(TestDataStore::new_with_set_bytes_failure(true));

    let options = StatsigOptions {
        data_store: Some(data_store.clone()),
        ..StatsigOptions::default()
    };

    let spec_store = SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        Some(&options),
    );

    let contents = include_bytes!("../../tests/data/eval_proj_dcs.json");
    let update_result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(contents.to_vec()),
        source: SpecsSource::Network,
        received_at: 2000,
        source_api: None,
        has_updates: None,
    });

    assert!(update_result.is_ok());

    tokio::time::sleep(std::time::Duration::from_millis(100)).await;

    let calls = data_store.calls.lock();

    assert_eq!(calls.len(), 1);
    assert_eq!(calls[0].0, "set_bytes");
}

#[tokio::test]
async fn test_spec_store_skips_data_store_write_for_delta_responses() {
    let data_store = Arc::new(TestDataStore::new(true));

    let options = StatsigOptions {
        data_store: Some(data_store.clone()),
        ..StatsigOptions::default()
    };

    let spec_store = SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        Some(&options),
    );

    let contents = include_bytes!("../../tests/data/eval_proj_dcs.json");
    let update_result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes_with_headers(
            contents.to_vec(),
            Some(HashMap::from([(
                "x-deltas-used".to_string(),
                "true".to_string(),
            )])),
        ),
        source: SpecsSource::Network,
        received_at: 2000,
        source_api: None,
        has_updates: None,
    });

    assert!(update_result.is_ok());

    tokio::time::sleep(std::time::Duration::from_millis(100)).await;

    let calls = data_store.calls.lock();

    assert!(calls.is_empty());
}

#[tokio::test]
#[serial]
async fn test_spec_store_proto_bytes_warning_requires_polling_support() {
    let provider = Arc::new(TestLogProvider::new());
    initialize_output_logger(&Some(LogLevel::Debug), Some(provider.clone()));

    for supports_polling in [false, true] {
        provider.logs.lock().clear();

        let data_store = Arc::new(TestDataStore::new(supports_polling));
        let options = StatsigOptions {
            data_store: Some(data_store),
            ..StatsigOptions::default()
        };

        let spec_store = SpecStore::new(
            "test",
            "test".to_string(),
            StatsigRuntime::get_runtime(),
            Arc::new(SdkEventEmitter::default()),
            Some(&options),
        );

        let contents = include_bytes!("../../tests/data/eval_proj_dcs.pb.br");
        let update_result = spec_store.set_values(SpecsUpdate {
            data: ResponseData::from_bytes_with_headers(
                contents.to_vec(),
                Some(HashMap::from([
                    (
                        "content-type".to_string(),
                        "application/octet-stream".to_string(),
                    ),
                    ("content-encoding".to_string(), "statsig-br".to_string()),
                ])),
            ),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: None,
            has_updates: None,
        });

        assert!(update_result.is_ok());
        tokio::time::sleep(std::time::Duration::from_millis(100)).await;

        let logged_warning = provider.logs.lock().iter().any(|log| {
            matches!(
                log,
                RecordedLog::Warn(_, msg)
                    if msg.contains(
                        "Failed to write protobuf specs to data store as bytes. Protobuf specs cannot fall back to string writes"
                    )
            )
        });

        assert_eq!(logged_warning, supports_polling);
    }

    shutdown_output_logger();
}

#[test]
fn test_failure_to_update() {
    let spec_store = SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );

    let update_result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(b"test".to_vec()),
        source: SpecsSource::Network,
        received_at: 2000,
        source_api: None,
        has_updates: None,
    });

    assert!(update_result.is_err())
}

#[test]
fn test_no_updates() {
    let spec_store = SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );

    let update_result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(b"{\"has_updates\": false}".to_vec()),
        source: SpecsSource::Network,
        received_at: 2000,
        source_api: None,
        has_updates: None,
    });

    assert!(update_result.is_ok())
}

#[test]
fn test_no_updates_update_field_short_circuit_parse() {
    let spec_store = SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );

    let update_result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes(b"invalid".to_vec()),
        source: SpecsSource::Network,
        received_at: 2000,
        source_api: None,
        has_updates: Some(false),
    });

    assert!(update_result.is_ok())
}

#[test]
fn test_spec_store_published_snapshots_preserve_id_lists_and_source() {
    let spec_store = SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );

    let contents = include_bytes!("../../tests/data/eval_proj_dcs.json");
    spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(contents.to_vec()),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: None,
            has_updates: None,
        })
        .unwrap();

    spec_store.did_receive_id_list_updates(HashMap::from([(
        "employees".to_string(),
        IdListUpdate {
            raw_changeset: Some("+alice\n+bob".to_string()),
            new_metadata: IdListMetadata {
                name: "employees".to_string(),
                url: "https://example.com/employees".to_string(),
                file_id: Some("file-1".to_string()),
                size: 0,
                creation_time: 1,
            },
        },
    )]));

    spec_store.set_source(SpecsSource::Bootstrap);

    let metadata = spec_store.get_current_id_list_metadata();
    assert!(metadata.contains_key("employees"));
    assert_eq!(
        spec_store.get_current_specs_info().source,
        SpecsSource::Bootstrap
    );

    let mut demo_json: serde_json::Value =
        serde_json::from_slice(include_bytes!("../../tests/data/demo_proj_dcs.json")).unwrap();
    demo_json["time"] = serde_json::json!(9_999_999_999_999_u64);
    demo_json["checksum"] = serde_json::json!("snapshot-preservation-test");
    spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&demo_json).unwrap()),
            source: SpecsSource::Network,
            received_at: 3000,
            source_api: None,
            has_updates: None,
        })
        .unwrap();

    let metadata = spec_store.get_current_id_list_metadata();
    assert!(metadata.contains_key("employees"));
    assert_eq!(
        spec_store.get_current_specs_info().source,
        SpecsSource::Network
    );
}

#[test]
fn test_specs_updated_callback_runs_without_holding_store_lock() {
    let event_emitter = Arc::new(SdkEventEmitter::default());
    let spec_store = Arc::new(SpecStore::new(
        "test",
        "test".to_string(),
        StatsigRuntime::get_runtime(),
        event_emitter.clone(),
        None,
    ));
    let callback_store = Arc::downgrade(&spec_store);

    event_emitter.subscribe(SdkEvent::SPECS_UPDATED, move |event| {
        let SdkEvent::SpecsUpdated { source, values, .. } = event else {
            panic!("expected a specs updated event");
        };
        assert_eq!(source, &SpecsSource::Network);
        assert!(values.time > 0);

        callback_store
            .upgrade()
            .expect("spec store should remain alive while its update callback runs")
            .set_source(SpecsSource::Bootstrap);
    });

    let (completed_tx, completed_rx) = mpsc::channel();
    std::thread::spawn(move || {
        let contents = include_bytes!("../../tests/data/eval_proj_dcs.json");
        let result = spec_store.set_values(SpecsUpdate {
            data: ResponseData::from_bytes(contents.to_vec()),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: None,
            has_updates: None,
        });
        completed_tx.send(result).unwrap();
    });

    let result = completed_rx
        .recv_timeout(Duration::from_millis(500))
        .expect("specs updated callback deadlocked while re-entering the spec store");
    assert!(result.is_ok());
}

#[test]
fn test_same_checksum_full_response_advances_cursor_without_replacing_snapshot() {
    let json = include_bytes!("../../tests/data/eval_proj_dcs.json");
    let mut initial: serde_json::Value = serde_json::from_slice(json).unwrap();
    let next_lcut = initial["time"].as_u64().unwrap();
    initial["time"] = (next_lcut - 1).into();

    for full_response in [
        ResponseData::from_bytes(json.to_vec()),
        ResponseData::from_bytes_with_headers(
            include_bytes!("../../tests/data/eval_proj_dcs.pb.br").to_vec(),
            Some(proto_headers(
                next_lcut,
                initial["checksum"].as_str().unwrap(),
            )),
        ),
    ] {
        let spec_store = SpecStore::new(
            "same-checksum-full-test",
            "same-checksum-full-test".to_string(),
            StatsigRuntime::get_runtime(),
            Arc::new(SdkEventEmitter::default()),
            None,
        );
        apply_delta(
            &spec_store,
            ResponseData::from_bytes(serde_json::to_vec(&initial).unwrap()),
            SpecsSource::Bootstrap,
            "initial",
        )
        .unwrap();
        let before = spec_store.load_data();

        apply_delta(&spec_store, full_response, SpecsSource::Network, "full-api").unwrap();

        let after = spec_store.load_data();
        assert!(Arc::ptr_eq(&before.snapshot, &after.snapshot));
        // The HTTP adapter uses this cursor for the next delta request.
        let info = spec_store.get_current_specs_info();
        assert_eq!(info.lcut, Some(next_lcut));
        assert_eq!(info.checksum, before.snapshot.checksum);
        assert_eq!(info.source_api.as_deref(), Some("full-api"));
        assert_eq!(spec_store.get_current_values().unwrap().time, next_lcut);

        // An older full response must not move the cursor back.
        apply_delta(
            &spec_store,
            ResponseData::from_bytes(serde_json::to_vec(&initial).unwrap()),
            SpecsSource::Network,
            "stale-api",
        )
        .unwrap();
        assert_eq!(spec_store.get_current_specs_info().lcut, Some(next_lcut));

        apply_delta(
            &spec_store,
            protobuf_delta(
                &after.snapshot,
                next_lcut + 1,
                "next-delta-checksum",
                DeltaOverrides::default(),
            ),
            SpecsSource::Network,
            "delta-api",
        )
        .unwrap();
        assert_eq!(
            spec_store.get_current_specs_info().lcut,
            Some(next_lcut + 1)
        );
    }
}

#[test]
#[serial]
fn test_checksum_only_delta_reuses_snapshot_and_suppresses_side_effects() {
    let event_emitter = Arc::new(SdkEventEmitter::default());
    let specs_updated = Arc::new(AtomicUsize::new(0));
    let internal_configs_updated = Arc::new(AtomicUsize::new(0));
    let data_store = Arc::new(TestDataStore::new(true));
    let options = StatsigOptions {
        data_store: Some(data_store.clone()),
        ..StatsigOptions::default()
    };
    let spec_store = SpecStore::new(
        "cursor-only-test",
        "cursor-only-test".to_string(),
        StatsigRuntime::get_runtime(),
        event_emitter.clone(),
        Some(&options),
    );
    spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(
                include_bytes!("../../tests/data/eval_proj_dcs.json").to_vec(),
            ),
            source: SpecsSource::Bootstrap,
            received_at: 2000,
            source_api: Some("initial".to_string()),
            has_updates: None,
        })
        .unwrap();

    let specs_updated_for_callback = specs_updated.clone();
    event_emitter.subscribe(SdkEvent::SPECS_UPDATED, move |_| {
        specs_updated_for_callback.fetch_add(1, Ordering::Relaxed);
    });
    let internal_configs_for_callback = internal_configs_updated.clone();
    event_emitter.subscribe(SdkEvent::INTERNAL_SDK_CONFIGS_UPDATED, move |_| {
        internal_configs_for_callback.fetch_add(1, Ordering::Relaxed);
    });

    let before = spec_store.load_data();
    let next_lcut = before.lcut() + 1;
    apply_delta(
        &spec_store,
        protobuf_delta(
            &before.snapshot,
            next_lcut,
            "cursor-only-checksum",
            DeltaOverrides::default(),
        ),
        SpecsSource::Network,
        "cursor-only-api",
    )
    .unwrap();

    let after = spec_store.load_data();
    assert!(Arc::ptr_eq(&before.snapshot, &after.snapshot));
    assert_eq!(after.lcut(), next_lcut);
    assert_eq!(after.source, SpecsSource::Network);
    assert_eq!(after.source_api.as_deref(), Some("cursor-only-api"));
    assert!(after.time_received_at >= before.time_received_at);
    assert_eq!(specs_updated.load(Ordering::Relaxed), 0);
    assert_eq!(internal_configs_updated.load(Ordering::Relaxed), 0);
    assert!(data_store.calls.lock().is_empty());

    let public_values = spec_store.get_current_values().unwrap();
    assert_eq!(public_values.time, next_lcut);
    assert_eq!(
        public_values.checksum.as_deref(),
        Some("cursor-only-checksum")
    );
    assert_eq!(
        public_values.feature_gates.len(),
        before.snapshot.feature_gates.len()
    );
}

rusty_fork_test! {
    // Each child sets its environment before constructing any SDK runtime.
    #[test]
    fn test_time_condition_metadata_tracks_delta_deletions() {
        unsafe { std::env::set_var("STATSIG_ENABLE_TIME_DEPENDENCE_METADATA", "true"); }
        let spec_store = SpecStore::new_with_snapshot_evaluation_session_options(
            "time-condition-metadata",
            "time-condition-metadata".into(),
            StatsigRuntime::get_runtime(),
            Arc::new(SdkEventEmitter::default()),
            None,
            &SnapshotEvaluationSessionInitOptions {
                config_only_mode: true,
                ..Default::default()
            },
        );
        apply_eval_project(&spec_store);
        let before = spec_store.load_data();
        let time_conditions: Vec<_> = before
            .snapshot
            .condition_map
            .iter()
            .filter(|(_, condition)| condition.condition_type.as_str() == "current_time")
            .map(|(name, _)| name.as_str().to_string())
            .collect();
        assert!(!time_conditions.is_empty());
        assert!(before.may_have_time_dependent_evaluations);

        // An unrelated delta retains the condition and its snapshot metadata.
        for (offset, deletions, expected) in [
            (1, pb::RulesetsResponseDeletions::default(), true),
            (
                2,
                pb::RulesetsResponseDeletions {
                    condition_map: time_conditions,
                    ..pb::RulesetsResponseDeletions::default()
                },
                false,
            ),
        ] {
            apply_delta(
                &spec_store,
                protobuf_delta(
                    &before.snapshot,
                    before.lcut() + offset,
                    &format!("time-conditions-{offset}"),
                    DeltaOverrides {
                        deletions,
                        ..DeltaOverrides::default()
                    },
                ),
                SpecsSource::Network,
                "time-conditions-test",
            )
            .unwrap();
            assert_eq!(
                spec_store.load_data().may_have_time_dependent_evaluations,
                expected
            );
            assert!(before.may_have_time_dependent_evaluations);
        }
    }

    #[test]
    fn time_dependency_metadata_is_conservative_without_preparation() {
        unsafe { std::env::set_var("STATSIG_ENABLE_TIME_DEPENDENCE_METADATA", "true"); }
        for options in [
            SnapshotEvaluationSessionInitOptions::default(),
            SnapshotEvaluationSessionInitOptions {
                config_only_mode: false,
                ..Default::default()
            },
        ] {
            let store = SpecStore::new_with_snapshot_evaluation_session_options(
                "unprepared-time-metadata",
                "unprepared-time-metadata".into(),
                StatsigRuntime::get_runtime(),
                Arc::new(SdkEventEmitter::default()),
                None,
                &options,
            );
            store
                .set_values(SpecsUpdate {
                    data: ResponseData::from_bytes(json_specs_with_dynamic_config(
                        json_dynamic_config(serde_json::json!({}), serde_json::json!([])),
                    )),
                    source: SpecsSource::Network,
                    received_at: 1,
                    source_api: None,
                    has_updates: None,
                })
                .unwrap();
            assert!(store.load_data().may_have_time_dependent_evaluations);
        }
    }

    #[test]
    fn time_dependency_metadata_is_pinned_across_scheduled_overrides() {
        unsafe { std::env::set_var("STATSIG_ENABLE_TIME_DEPENDENCE_METADATA", "true"); }
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
        let _runtime_guard = runtime.enter();
        let mut specs: serde_json::Value = serde_json::from_slice(&json_specs_with_dynamic_config(
            json_dynamic_config(serde_json::json!({}), serde_json::json!([])),
        ))
        .unwrap();
        let engine = EvaluationEngine::from_fixture(specs.to_string(), None).unwrap();
        let prepare = || {
            crate::EvaluationRequest::new(
                ScopedEvaluationRequest::from_engine(
                    engine.clone(),
                    StatsigUser::with_user_id("time-test"),
                    None,
                ),
                Arc::from("time-test"),
            )
        };
        let original = prepare();
        assert!(!original.may_have_time_dependent_evaluations());
        for (index, start_time) in [0, 1, i64::MAX].into_iter().enumerate() {
            specs["time"] = serde_json::json!(index + 2);
            specs["checksum"] = serde_json::json!(format!("override-{index}"));
            specs["overrides"] = serde_json::json!({"config": [{
                "new_config_name": "replacement", "rules": [{"rule_name": "scheduled", "start_time": start_time}]
            }]});
            engine
                .update_fixture_for_test(SpecsUpdate {
                    data: ResponseData::from_bytes(serde_json::to_vec(&specs).unwrap()),
                    source: SpecsSource::Network,
                    received_at: index as u64 + 2,
                    source_api: None,
                    has_updates: None,
                })
                .unwrap();
            assert_eq!(
                prepare().may_have_time_dependent_evaluations(),
                start_time > 0
            );
            assert!(!original.may_have_time_dependent_evaluations());
        }
    }

    #[test]
    fn time_dependency_metadata_requires_explicit_local_opt_in() {
        const ENV: &str = "STATSIG_ENABLE_TIME_DEPENDENCE_METADATA";
        // Keep this child single-threaded while changing its environment, including after construction.
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
        let _runtime_guard = runtime.enter();
        for config_only_mode in [false, true] {
            for value in [None, Some("false"), Some("0"), Some("true"), Some("1"), Some(""), Some("invalid")] {
                unsafe {
                    match value {
                        Some(value) => std::env::set_var(ENV, value),
                        None => std::env::remove_var(ENV),
                    }
                }
                let enabled = config_only_mode && matches!(value, Some("true") | Some("1"));
                let store = SpecStore::new_with_snapshot_evaluation_session_options(
                    "time-metadata-control", "time-metadata-control".into(),
                    StatsigRuntime::get_runtime(), Arc::new(SdkEventEmitter::default()), None,
                    &SnapshotEvaluationSessionInitOptions { config_only_mode, ..Default::default() },
                );
                // A change after construction cannot partially toggle existing stores.
                unsafe { std::env::set_var(ENV, if enabled { "false" } else { "true" }); }
                for time in [1, 2] {
                    let mut specs: serde_json::Value = serde_json::from_slice(&json_specs_with_dynamic_config(
                        json_dynamic_config(serde_json::json!({}), serde_json::json!([])),
                    )).unwrap();
                    specs["time"] = serde_json::json!(time);
                    store.set_values(SpecsUpdate {
                        data: ResponseData::from_bytes(serde_json::to_vec(&specs).unwrap()),
                        source: SpecsSource::Network, received_at: time, source_api: None, has_updates: None,
                    }).unwrap();
                    // The fixture has no clock dependencies: true proves preparation was skipped.
                    assert_eq!(store.load_data().may_have_time_dependent_evaluations, !enabled);
                }
            }
        }
    }

    #[test]
    fn cron_window_conditions_compile_by_default_across_refreshes() {
        let payload = || serde_json::to_vec(&serde_json::json!({
            "condition_map": {
                "cron": {
                    "type": "current_time",
                    "operator": "in_cron_window",
                    "targetValue": "* * * * *|60",
                    "field": null,
                    "additionalValues": {},
                    "idType": "userID"
                }
            },
            "feature_gates": {},
            "dynamic_configs": {},
            "layer_configs": {},
            "experiment_to_layer": {},
            "has_updates": true,
            "time": 1
        })).unwrap();

        crate::interned_values::interned_store::InternedStore::preload(&payload()).unwrap();
        for options in [None, Some(StatsigOptions::default())] {
            let store = SpecStore::new(
                "cron-window-default",
                "cron-window-default".into(),
                StatsigRuntime::get_runtime(),
                Arc::new(SdkEventEmitter::default()),
                options.as_ref(),
            );
            for time in [1, 2] {
                let mut specs: serde_json::Value = serde_json::from_slice(&payload()).unwrap();
                specs["time"] = serde_json::json!(time);
                store
                    .set_values(SpecsUpdate {
                        data: ResponseData::from_bytes(serde_json::to_vec(&specs).unwrap()),
                        source: SpecsSource::Network,
                        received_at: time,
                        source_api: None,
                        has_updates: None,
                    })
                    .unwrap();
                let data = store.load_data();
                let condition = data.snapshot.condition_map.values().next().unwrap();
                assert_eq!(condition.compiled_operator, ConditionOperator::InCronWindow);
                assert!(condition.compiled_cron_window.is_some());
            }
        }
    }
}

#[test]
fn test_zstd_delta_materializes_through_spec_store() {
    let spec_store = initialized_spec_store("zstd-delta-test");
    let before = spec_store.load_data();
    let deleted_name = before
        .snapshot
        .dynamic_configs
        .keys()
        .next()
        .unwrap()
        .as_str()
        .to_string();
    let next_lcut = before.lcut() + 1;

    apply_delta(
        &spec_store,
        zstd_delta(protobuf_delta(
            &before.snapshot,
            next_lcut,
            "zstd-materialized-delta",
            DeltaOverrides {
                deletions: pb::RulesetsResponseDeletions {
                    dynamic_configs: vec![deleted_name.clone()],
                    ..pb::RulesetsResponseDeletions::default()
                },
                ..DeltaOverrides::default()
            },
        )),
        SpecsSource::Network,
        "zstd-api",
    )
    .unwrap();

    let after = spec_store.load_data();
    assert_eq!(after.lcut(), next_lcut);
    assert!(
        !after
            .snapshot
            .dynamic_configs
            .keys()
            .any(|name| name.as_str() == deleted_name)
    );
}

#[tokio::test]
async fn test_full_zstd_materializes_and_writes_zstd_data_store_key() {
    let data_store = Arc::new(TestDataStore::new(true));
    let options = StatsigOptions {
        data_store: Some(data_store.clone()),
        ..StatsigOptions::default()
    };
    let spec_store = SpecStore::new(
        "full-zstd-test",
        "statsig|/v2/download_config_specs|plain_text|full-zstd-test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        Some(&options),
    );

    let result = spec_store.set_values(SpecsUpdate {
        data: zstd_full(ResponseData::from_bytes(
            include_bytes!("../../tests/data/eval_proj_dcs.pb.br").to_vec(),
        )),
        source: SpecsSource::Network,
        received_at: 2000,
        source_api: None,
        has_updates: None,
    });

    assert!(result.is_ok());
    assert!(spec_store.load_data().lcut() > 0);
    tokio::time::sleep(Duration::from_millis(100)).await;

    let calls = data_store.calls.lock();
    assert_eq!(calls.len(), 2);
    assert_eq!(calls[0].0, "set_bytes");
    assert!(
        calls[0]
            .1
            .as_deref()
            .is_some_and(|value| value.contains("|statsig-zstd|"))
    );
    assert_eq!(calls[1].0, "support_polling_updates_for");
}

#[tokio::test]
#[serial]
async fn test_proto_metrics_classify_processing_and_duplicates() {
    let sdk_instance_id = "proto-outcome-metric-test";
    let ops_stats = OPS_STATS.get_for_instance(sdk_instance_id);
    let mut receiver = ops_stats.subscribe_for_test();
    let mut latency_receiver = ops_stats.subscribe_for_test();

    let full_store = SpecStore::new(
        sdk_instance_id,
        "proto-full-test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    full_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes_with_headers(
                include_bytes!("../../tests/data/eval_proj_dcs.pb.br").to_vec(),
                Some(HashMap::from([
                    (
                        "content-type".to_string(),
                        "application/octet-stream".to_string(),
                    ),
                    ("content-encoding".to_string(), "statsig-br".to_string()),
                ])),
            ),
            source: SpecsSource::Network,
            received_at: 2000,
            source_api: None,
            has_updates: None,
        })
        .unwrap();
    assert_eq!(
        receive_proto_outcome(&mut receiver, Duration::from_millis(100)).await,
        None
    );
    assert_eq!(
        receive_proto_latency(&mut latency_receiver, Duration::from_millis(100)).await,
        None
    );

    let current = full_store.get_current_specs_info();
    full_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes_with_headers(
                b"body should not be decoded".to_vec(),
                Some(proto_headers(
                    current.lcut.unwrap(),
                    current.checksum.as_deref().unwrap(),
                )),
            ),
            source: SpecsSource::Network,
            received_at: 2001,
            source_api: None,
            has_updates: None,
        })
        .unwrap();
    assert_eq!(
        receive_proto_outcome(&mut receiver, Duration::from_secs(1)).await,
        Some("duplicate".to_string())
    );
    assert_eq!(
        receive_proto_latency(&mut latency_receiver, Duration::from_millis(100)).await,
        None
    );

    let delta_store = SpecStore::new(
        sdk_instance_id,
        "proto-delta-test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    apply_eval_project(&delta_store);
    let mut spec_decode_receiver = ops_stats.subscribe_for_test();
    let before = delta_store.load_data();
    let deleted_name = before
        .snapshot
        .dynamic_configs
        .keys()
        .next()
        .unwrap()
        .as_str()
        .to_string();
    apply_delta(
        &delta_store,
        protobuf_delta(
            &before.snapshot,
            before.lcut() + 1,
            "materialized-delta",
            DeltaOverrides {
                deletions: pb::RulesetsResponseDeletions {
                    dynamic_configs: vec![deleted_name],
                    ..pb::RulesetsResponseDeletions::default()
                },
                ..DeltaOverrides::default()
            },
        ),
        SpecsSource::Network,
        "metric-api",
    )
    .unwrap();
    let spec_decode_tags =
        receive_spec_decode_tags(&mut spec_decode_receiver, Duration::from_secs(1))
            .await
            .expect("materialized delta should emit spec decode telemetry");
    assert_eq!(
        spec_decode_tags.get("source").map(String::as_str),
        Some("owned")
    );
    let materialized = delta_store.load_data();
    apply_delta(
        &delta_store,
        protobuf_delta(
            &materialized.snapshot,
            materialized.lcut() + 1,
            "cursor-only-delta",
            DeltaOverrides::default(),
        ),
        SpecsSource::Network,
        "metric-api",
    )
    .unwrap();

    assert_eq!(
        receive_proto_outcome(&mut receiver, Duration::from_secs(1)).await,
        Some("materialized".to_string())
    );
    assert_eq!(
        receive_proto_outcome(&mut receiver, Duration::from_secs(1)).await,
        Some("cursor_only".to_string())
    );
    let materialized_latency = receive_proto_latency(&mut latency_receiver, Duration::from_secs(1))
        .await
        .expect("materialized delta should emit processing latency");
    assert_eq!(materialized_latency.0, "materialized");
    assert!(materialized_latency.1 > 0.0);
    let cursor_only_latency = receive_proto_latency(&mut latency_receiver, Duration::from_secs(1))
        .await
        .expect("cursor-only delta should emit processing latency");
    assert_eq!(cursor_only_latency.0, "cursor_only");
    assert!(cursor_only_latency.1 > 0.0);
}

#[test]
#[serial]
fn test_duplicate_proto_headers_skip_decode_but_checksum_repairs_do_not() {
    let spec_store = SpecStore::new(
        "proto-duplicate-test",
        "proto-duplicate-test".to_string(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    apply_eval_project(&spec_store);
    let before = spec_store.load_data();
    let cursor = spec_store.get_current_specs_info();
    let lcut = cursor.lcut.unwrap();
    let checksum = cursor.checksum.unwrap();

    spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes_with_headers(
                b"body should not be decoded".to_vec(),
                Some(proto_headers(lcut, &checksum)),
            ),
            source: SpecsSource::Network,
            received_at: 3000,
            source_api: Some("duplicate-api".to_string()),
            has_updates: None,
        })
        .unwrap();
    assert!(Arc::ptr_eq(
        &before.snapshot,
        &spec_store.load_data().snapshot
    ));

    let repair_result = spec_store.set_values(SpecsUpdate {
        data: ResponseData::from_bytes_with_headers(
            b"body must be validated".to_vec(),
            Some(proto_headers(lcut, "different-checksum")),
        ),
        source: SpecsSource::Network,
        received_at: 3001,
        source_api: Some("repair-api".to_string()),
        has_updates: None,
    });
    assert!(repair_result.is_err());
    assert!(Arc::ptr_eq(
        &before.snapshot,
        &spec_store.load_data().snapshot
    ));
}

#[test]
#[serial]
fn test_cursor_accepts_same_lcut_checksum_repair_and_ignores_stale_or_duplicate_deltas() {
    let spec_store = initialized_spec_store("cursor-ordering-test");

    let initial = spec_store.load_data();
    let lcut = initial.lcut();
    apply_delta(
        &spec_store,
        protobuf_delta(
            &initial.snapshot,
            lcut,
            "same-lcut-repair",
            DeltaOverrides::default(),
        ),
        SpecsSource::Network,
        "repair-api",
    )
    .unwrap();
    let repaired = spec_store.load_data();
    assert!(Arc::ptr_eq(&initial.snapshot, &repaired.snapshot));
    assert_eq!(
        spec_store.get_current_specs_info().checksum.as_deref(),
        Some("same-lcut-repair")
    );
    assert_eq!(repaired.source_api.as_deref(), Some("repair-api"));

    apply_delta(
        &spec_store,
        protobuf_delta(
            &repaired.snapshot,
            lcut - 1,
            "stale-checksum",
            DeltaOverrides::default(),
        ),
        SpecsSource::Bootstrap,
        "stale-api",
    )
    .unwrap();
    apply_delta(
        &spec_store,
        protobuf_delta(
            &repaired.snapshot,
            lcut,
            "same-lcut-repair",
            DeltaOverrides::default(),
        ),
        SpecsSource::Bootstrap,
        "duplicate-api",
    )
    .unwrap();

    let after_ignored = spec_store.load_data();
    assert_eq!(after_ignored.lcut(), lcut);
    assert_eq!(
        spec_store.get_current_specs_info().checksum.as_deref(),
        Some("same-lcut-repair")
    );
    assert_eq!(after_ignored.source, SpecsSource::Network);
    assert_eq!(after_ignored.source_api.as_deref(), Some("repair-api"));
}

#[test]
#[serial]
fn test_checksum_failure_does_not_advance_cursor() {
    for silent in [false, true] {
        let options = StatsigOptions::default().suppress_diagnostic_output(silent);
        let spec_store = SpecStore::new(
            "checksum-failure-test",
            "checksum-failure-test".into(),
            StatsigRuntime::get_runtime(),
            Arc::new(SdkEventEmitter::default()),
            Some(&options),
        );
        apply_eval_project(&spec_store);

        let before = spec_store.load_data();
        let before_info = spec_store.get_current_specs_info();
        let result = apply_delta(
            &spec_store,
            protobuf_delta(
                &before.snapshot,
                before.lcut() + 1,
                "invalid-checksum",
                DeltaOverrides {
                    corrupt_checksums: true,
                    ..DeltaOverrides::default()
                },
            ),
            SpecsSource::Network,
            "invalid-api",
        );

        assert!(matches!(result, Err(StatsigErr::ChecksumFailure(_))));
        let after = spec_store.load_data();
        assert!(Arc::ptr_eq(&before.snapshot, &after.snapshot));
        assert_eq!(after.lcut(), before.lcut());
        assert_eq!(
            spec_store.get_current_specs_info().checksum,
            before_info.checksum
        );
        assert_eq!(after.source_api, before.source_api);
    }
}

#[test]
#[serial]
fn test_cursor_only_delta_updates_evaluation_lcut_without_changing_result() {
    let statsig = Statsig::new(
        "evaluation-cursor-test",
        Some(Arc::new(StatsigOptions {
            disable_all_logging: Some(true),
            disable_network: Some(true),
            ..StatsigOptions::default()
        })),
    );
    let spec_store = statsig.get_context().spec_store;
    apply_eval_project(&spec_store);
    let before = spec_store.load_data();
    let gate_name = before
        .snapshot
        .feature_gates
        .keys()
        .next()
        .unwrap()
        .as_str();
    let user = StatsigUser::with_user_id("cursor-user");
    let options = FeatureGateEvaluationOptions {
        disable_exposure_logging: true,
    };
    let before_evaluation =
        statsig.get_feature_gate_with_options(&user, gate_name, options.clone());

    let next_lcut = before.lcut() + 1;
    apply_delta(
        &spec_store,
        protobuf_delta(
            &before.snapshot,
            next_lcut,
            "evaluation-cursor",
            DeltaOverrides::default(),
        ),
        SpecsSource::Network,
        "evaluation-api",
    )
    .unwrap();
    let after_evaluation = statsig.get_feature_gate_with_options(&user, gate_name, options);

    assert_eq!(after_evaluation.value, before_evaluation.value);
    assert_eq!(after_evaluation.rule_id, before_evaluation.rule_id);
    assert_eq!(before_evaluation.details.lcut, Some(before.lcut()));
    assert_eq!(after_evaluation.details.lcut, Some(next_lcut));
    assert_eq!(statsig.get_client_init_response(&user).time, next_lcut);

    for response_format in [
        GCIRResponseFormat::InitializeWithSecondaryExposureMapping,
        GCIRResponseFormat::InitializeV2,
    ] {
        let response = statsig.get_client_init_response_with_options_as_string(
            &user,
            &ClientInitResponseOptions {
                response_format: Some(response_format),
                ..ClientInitResponseOptions::default()
            },
        );
        let response: serde_json::Value = serde_json::from_str(&response).unwrap();
        assert_eq!(response["time"], serde_json::json!(next_lcut));
    }
}

#[test]
#[serial]
fn test_snapshot_evaluation_session_pins_cursor_and_evaluates() {
    let statsig = Statsig::new(
        "snapshot-session-test",
        Some(Arc::new(StatsigOptions {
            disable_all_logging: Some(true),
            disable_network: Some(true),
            ..StatsigOptions::default()
        })),
    );
    let spec_store = statsig.get_context().spec_store;
    apply_eval_project(&spec_store);
    let before = spec_store.load_data();
    let gate_name = before
        .snapshot
        .feature_gates
        .keys()
        .next()
        .unwrap()
        .as_str()
        .to_string();
    let session = statsig.snapshot_evaluation_session();
    let user = StatsigUser::with_user_id("snapshot-user");
    let checksum = spec_store
        .get_current_specs_info()
        .checksum
        .unwrap_or_default();

    let evaluation = session
        .with_evaluator(&user, None, |evaluator| evaluator.evaluate_gate(&gate_name))
        .unwrap();
    assert!(evaluation.evaluation.is_some());

    spec_store
        .did_advance_specs_cursor(SpecsCursorUpdate {
            lcut: before.lcut() + 1,
            checksum,
            source: SpecsSource::Network,
            source_api: Some("cursor-api".to_string()),
        })
        .unwrap();

    assert_eq!(session.lcut(), before.lcut());
    assert_eq!(
        statsig.snapshot_evaluation_session().lcut(),
        before.lcut() + 1
    );
}

#[test]
fn test_snapshot_session_precomputes_gcir_plan() {
    let engine = EvaluationEngine::from_fixture(
        include_str!("../../tests/data/eval_proj_dcs.json").to_string(),
        None,
    )
    .expect("fixture evaluation engine should initialize");

    assert!(
        engine
            .snapshot_evaluation_data()
            .gcir_evaluation_plan
            .get()
            .is_some()
    );
}

#[test]
fn test_external_cursor_update_reuses_snapshot_and_gcir_plan() {
    let spec_store = initialized_spec_store("external-cursor-test");
    let before = spec_store.load_data();
    let hashing = crate::hashing::HashUtil::new();
    let _ = before.gcir_evaluation_plan(&hashing);
    let checksum = spec_store
        .get_current_specs_info()
        .checksum
        .unwrap_or_default();

    spec_store
        .did_advance_specs_cursor(SpecsCursorUpdate {
            lcut: before.lcut() + 1,
            checksum,
            source: SpecsSource::Adapter("scoped-source".to_string()),
            source_api: Some("external-store".to_string()),
        })
        .unwrap();

    let after = spec_store.load_data();
    assert_eq!(after.lcut(), before.lcut() + 1);
    assert!(Arc::ptr_eq(&before.snapshot, &after.snapshot));
    assert!(Arc::ptr_eq(
        &before.gcir_evaluation_plan,
        &after.gcir_evaluation_plan
    ));
}

#[test]
#[serial]
fn test_nonempty_delta_applies_after_cursor_only_baseline() {
    let spec_store = initialized_spec_store("cursor-baseline-test");

    let initial = spec_store.load_data();
    apply_delta(
        &spec_store,
        protobuf_delta(
            &initial.snapshot,
            initial.lcut() + 1,
            "cursor-baseline",
            DeltaOverrides::default(),
        ),
        SpecsSource::Network,
        "cursor-api",
    )
    .unwrap();
    let cursor_baseline = spec_store.load_data();
    assert!(Arc::ptr_eq(&initial.snapshot, &cursor_baseline.snapshot));

    let deleted_name = cursor_baseline
        .snapshot
        .dynamic_configs
        .keys()
        .next()
        .unwrap()
        .as_str()
        .to_string();
    let deletions = pb::RulesetsResponseDeletions {
        dynamic_configs: vec![deleted_name.clone()],
        ..pb::RulesetsResponseDeletions::default()
    };
    apply_delta(
        &spec_store,
        protobuf_delta(
            &cursor_baseline.snapshot,
            cursor_baseline.lcut() + 1,
            "post-cursor-deletion",
            DeltaOverrides {
                deletions,
                ..DeltaOverrides::default()
            },
        ),
        SpecsSource::Network,
        "deletion-api",
    )
    .unwrap();

    let after_deletion = spec_store.load_data();
    assert!(!Arc::ptr_eq(
        &cursor_baseline.snapshot,
        &after_deletion.snapshot
    ));
    assert!(
        !after_deletion
            .snapshot
            .dynamic_configs
            .keys()
            .any(|name| name.as_str() == deleted_name)
    );
    assert_eq!(after_deletion.lcut(), cursor_baseline.lcut() + 1);
}

#[test]
fn gcir_limit_only_protobuf_deltas_replace_the_snapshot_plan() {
    let store = initialized_spec_store("gcir-limit-update");
    for (field, limit) in [
        ("user.appVersion", Some("1.9")),
        ("user.appVersion", Some("1.11")),
        ("user.custom.version", Some("1.11")),
        ("user.custom.version", None),
    ] {
        let before = store.load_data();
        let mut next = store.get_current_values().unwrap();
        next.gcir_config = limit.map(|limit| {
            serde_json::from_value(serde_json::json!({
                "remove_default_value_gates": false,
                "target_app_max_versions": {"android":{"version_field":field,"bounds":{"feature_gates":{"test_email":limit}}}}
            }))
            .unwrap()
        });
        apply_delta(
            &store,
            protobuf_delta(
                &next,
                before.lcut() + 1,
                &format!("{field}:{}", limit.unwrap_or("cleared")),
                DeltaOverrides::default(),
            ),
            SpecsSource::Network,
            "delta-api",
        )
        .unwrap();
        let after = store.load_data();
        assert_eq!(after.snapshot.gcir_config, next.gcir_config);
        assert!(!Arc::ptr_eq(
            &before.gcir_evaluation_plan,
            &after.gcir_evaluation_plan
        ));
    }
}
