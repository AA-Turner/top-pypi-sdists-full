use rusty_fork::rusty_fork_test;
use std::{
    collections::HashMap,
    io::{Read, Write},
    sync::Arc,
};

use brotli::enc::BrotliEncoderParams;
use prost::Message;

use super::{
    HydratedProtobufDataStoreCapture, ProtobufStoreParseBase, ProtobufUpdate, SpecDecodeStats,
    SpecsFieldChecksums, SpecsResponseFull, apply_entity_update, checksum_for_condition,
    checksum_for_param_store, checksum_for_spec, condition_from_pb, deserialize_protobuf,
    deserialize_protobuf_for_store_with_options, deserialize_protobuf_from_reader,
    deserialize_protobuf_with_options, pb, rules_from_pb, spec_from_pb, sum_checksums,
    validate_envelope_data,
};
use crate::{
    StatsigErr,
    interned_string::InternedString,
    networking::ResponseData,
    observability::ops_stats::OpsStatsForInstance,
    specs_response::{
        parse_options::SpecsResponseParseOptions,
        proto_compression::ProtoCompression,
        proto_stream_reader::{BUFFER_SIZE, ProtoStreamReader},
        spec_types::{ConditionOperator, ConditionType},
        specs_hash_map::{SpecPointer, SpecsHashMap},
    },
};

#[test]
fn frozen_envelope_frame_survives_reader_refills() {
    let first = pb::SpecsEnvelope {
        kind: pb::SpecsEnvelopeKind::DynamicConfig as i32,
        name: "first".to_string(),
        data: Some(vec![1; BUFFER_SIZE * 2]),
        ..Default::default()
    };
    let second = pb::SpecsEnvelope {
        name: "second".to_string(),
        data: Some(vec![2; BUFFER_SIZE * 4]),
        ..first.clone()
    };
    let mut data = compressed_response([first.clone(), second.clone()]);
    let mut reader = ProtoStreamReader::new_for_response(&mut data).unwrap();
    let raw_frame = reader.read_next_delimited_proto().unwrap().freeze();
    let decoded = pb::SpecsEnvelope::decode_length_delimited(raw_frame.clone()).unwrap();
    assert_eq!(decoded, first);

    let next_frame = reader.read_next_delimited_proto().unwrap().freeze();
    assert_eq!(
        pb::SpecsEnvelope::decode_length_delimited(next_frame).unwrap(),
        second
    );
    assert_eq!(raw_frame.as_ref(), first.encode_length_delimited_to_vec());
    assert_eq!(decoded.data, first.data);
}

#[test]
fn borrowed_envelope_data_preserves_decode_and_missing_data_errors() {
    let spec = pb::Spec {
        salt: "large-config".repeat(BUFFER_SIZE),
        ..Default::default()
    };
    let encoded = spec.encode_to_vec();
    let borrowed = validate_envelope_data("DynamicConfig", Some(encoded.as_slice())).unwrap();
    assert_eq!(borrowed.get_ref().as_ptr(), encoded.as_ptr());
    assert_eq!(pb::Spec::decode(borrowed).unwrap(), spec);
    assert_eq!(
        pb::Spec::decode(validate_envelope_data("DynamicConfig", Some(encoded)).unwrap()).unwrap(),
        spec
    );

    for error in [
        validate_envelope_data::<Vec<u8>>("DynamicConfig", None).unwrap_err(),
        validate_envelope_data::<&[u8]>("DynamicConfig", None).unwrap_err(),
    ] {
        assert!(matches!(error, StatsigErr::ProtobufParseError(tag, message)
            if tag == "SpecsEnvelope" && message == "No data in DynamicConfig envelope"));
    }

    let malformed = vec![0x0a, 0x02, b'x']; // Truncated length-delimited salt.
    let borrowed_error = pb::Spec::decode(
        validate_envelope_data("DynamicConfig", Some(malformed.as_slice())).unwrap(),
    )
    .unwrap_err();
    let owned_error =
        pb::Spec::decode(validate_envelope_data("DynamicConfig", Some(malformed)).unwrap())
            .unwrap_err();
    assert_eq!(borrowed_error, owned_error);
}

#[test]
fn hydrated_data_store_capture_preserves_zstd_compression() {
    let mut capture = HydratedProtobufDataStoreCapture::new(ProtoCompression::Zstd).unwrap();
    capture.mark_remote_metadata();
    capture.write_frame(b"hydrated-protobuf").unwrap();

    let compressed = capture.finish().unwrap().unwrap();
    let mut decoded = Vec::new();
    zstd::stream::Decoder::new(compressed.as_slice())
        .unwrap()
        .read_to_end(&mut decoded)
        .unwrap();

    assert_eq!(decoded, b"hydrated-protobuf");
}

async fn hydrated_store_update(
    current: &SpecsResponseFull,
    next: &mut SpecsResponseFull,
    data: &mut crate::networking::ResponseData,
) -> Result<ProtobufUpdate, StatsigErr> {
    hydrated_store_update_with_mode(current, next, data, false).await
}

async fn hydrated_store_update_with_mode(
    current: &SpecsResponseFull,
    next: &mut SpecsResponseFull,
    data: &mut crate::networking::ResponseData,
    preserve_session_update_mode: bool,
) -> Result<ProtobufUpdate, StatsigErr> {
    let options = if preserve_session_update_mode {
        SpecsResponseParseOptions::preserving_session_update_mode()
    } else {
        SpecsResponseParseOptions::default()
    };
    hydrated_store_update_with_options(current, next, data, options).await
}

async fn hydrated_store_update_with_options(
    current: &SpecsResponseFull,
    next: &mut SpecsResponseFull,
    data: &mut crate::networking::ResponseData,
    options: SpecsResponseParseOptions,
) -> Result<ProtobufUpdate, StatsigErr> {
    let ops_stats = Arc::new(OpsStatsForInstance::new());
    let hydrator = super::RemoteConfigValueHydrator::new_with_ops_stats(
        Arc::new(crate::networking::NetworkClient::new(
            "secret-key",
            None,
            None,
        )),
        Arc::clone(&ops_stats),
    );
    super::deserialize_protobuf_for_store_with_hydration(
        &ops_stats,
        current,
        SpecDecodeStats::default(),
        next,
        data,
        &hydrator,
        super::StoreHydrationOptions::new(
            "https://statsigcdn.openai.com/v2/download_config_specs/key.json",
            super::MmapProjectId::for_sdk_key("parser-protocol-tests"),
        )
        .with_parse_options(options),
    )
    .await
    .map(|result| result.update)
}

#[tokio::test]
async fn protobuf_parsers_tolerate_malformed_full_envelopes_but_reject_them_in_deltas() {
    for malformed_kind in [
        pb::SpecsEnvelopeKind::TopLevel as i32,
        pb::SpecsEnvelopeKind::DynamicConfig as i32,
        pb::SpecsEnvelopeKind::Deletions as i32,
        -1, // An unrecognized numeric kind is also tolerated only in full responses.
    ] {
        for is_delta in [false, true] {
            let mut envelopes = Vec::new();
            if is_delta {
                envelopes.push(pb::SpecsEnvelope {
                    kind: pb::SpecsEnvelopeKind::CopyPrev as i32,
                    ..Default::default()
                });
            }
            envelopes.extend([
                pb::SpecsEnvelope {
                    kind: pb::SpecsEnvelopeKind::TopLevel as i32,
                    data: Some(
                        pb::SpecsTopLevel {
                            time: 1,
                            rest: br#"{"experiment_to_layer":{}}"#.to_vec(),
                            ..Default::default()
                        }
                        .encode_to_vec(),
                    ),
                    ..Default::default()
                },
                pb::SpecsEnvelope {
                    kind: malformed_kind,
                    ..Default::default()
                },
                entity_envelope(pb::SpecsEnvelopeKind::FeatureGate, "surviving-gate", 7),
                pb::SpecsEnvelope {
                    kind: pb::SpecsEnvelopeKind::Done as i32,
                    ..Default::default()
                },
            ]);
            let current = SpecsResponseFull::default();
            let mut sync_next = SpecsResponseFull::default();
            let mut async_next = SpecsResponseFull::default();
            let sync_result = deserialize_protobuf_for_store_with_options(
                &OpsStatsForInstance::new(),
                ProtobufStoreParseBase::new(
                    &current,
                    SpecDecodeStats::default(),
                    &SpecsFieldChecksums::default(),
                    &Default::default(),
                ),
                &mut sync_next,
                &mut compressed_response(envelopes.clone()),
                SpecsResponseParseOptions::default(),
            );
            let async_result = hydrated_store_update(
                &current,
                &mut async_next,
                &mut compressed_response(envelopes),
            )
            .await;
            assert_eq!(sync_result.is_err(), is_delta, "kind={malformed_kind}");
            assert_eq!(format!("{sync_result:?}"), format!("{async_result:?}"));
            if is_delta {
                assert!(sync_next.feature_gates.is_empty());
                assert!(async_next.feature_gates.is_empty());
            } else {
                assert_eq!(sync_next.feature_gates.len(), 1);
                assert_eq!(sync_next.feature_gates, async_next.feature_gates);
            }
        }
    }
}

fn checksum_only_delta(current: &SpecsResponseFull, lcut: u64, checksum: &str) -> ResponseData {
    let mut common_fields = serde_json::to_value(current).unwrap();
    let fields = common_fields.as_object_mut().unwrap();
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

    let field_checksums = HashMap::from([
        (
            "condition_map".to_string(),
            sum_checksums(current.condition_map.values().map(checksum_for_condition)),
        ),
        (
            "dynamic_configs".to_string(),
            sum_checksums(current.dynamic_configs.0.values().map(checksum_for_spec)),
        ),
        (
            "feature_gates".to_string(),
            sum_checksums(current.feature_gates.0.values().map(checksum_for_spec)),
        ),
        (
            "layer_configs".to_string(),
            sum_checksums(current.layer_configs.0.values().map(checksum_for_spec)),
        ),
        (
            "param_stores".to_string(),
            sum_checksums(
                current
                    .param_stores
                    .as_ref()
                    .map(|stores| stores.values().map(checksum_for_param_store))
                    .into_iter()
                    .flatten(),
            ),
        ),
    ]);
    let envelopes = [
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::CopyPrev as i32,
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::TopLevel as i32,
            data: Some(
                pb::SpecsTopLevel {
                    has_updates: true,
                    time: lcut,
                    company_id: current.company_id.clone().unwrap_or_default(),
                    response_format: current.response_format.clone().unwrap_or_default(),
                    checksum: checksum.to_string(),
                    rest: serde_json::to_vec(&common_fields).unwrap(),
                    may_have_remote_config_metadata: None,
                }
                .encode_to_vec(),
            ),
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Checksums as i32,
            data: Some(pb::RulesetsChecksums { field_checksums }.encode_to_vec()),
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Done as i32,
            ..pb::SpecsEnvelope::default()
        },
    ];

    compressed_response(envelopes)
}

fn full_response_with_unhydrated_remote_config_metadata() -> ResponseData {
    let envelopes = [
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::TopLevel as i32,
            data: Some(
                pb::SpecsTopLevel {
                    has_updates: true,
                    time: 1,
                    rest: br#"{"experiment_to_layer":{}}"#.to_vec(),
                    ..pb::SpecsTopLevel::default()
                }
                .encode_to_vec(),
            ),
            ..pb::SpecsEnvelope::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::DynamicConfig as i32,
            name: "remote_config".to_string(),
            checksum: "checksum".to_string(),
            data: Some(
                pb::Spec {
                    entity: pb::EntityType::EntityDynamicConfig as i32,
                    remote_config_metadata: Some(pb::RemoteConfigValueMetadata::default()),
                    ..pb::Spec::default()
                }
                .encode_to_vec(),
            ),
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::Done as i32,
            ..pb::SpecsEnvelope::default()
        },
    ];

    compressed_response(envelopes)
}

fn compressed_response(envelopes: impl IntoIterator<Item = pb::SpecsEnvelope>) -> ResponseData {
    let mut encoded = Vec::new();
    for envelope in envelopes {
        envelope.encode_length_delimited(&mut encoded).unwrap();
    }

    let mut compressed = Vec::new();
    {
        let mut writer = brotli::CompressorWriter::with_params(
            &mut compressed,
            BUFFER_SIZE,
            &BrotliEncoderParams::default(),
        );
        writer.write_all(&encoded).unwrap();
        writer.flush().unwrap();
    }
    ResponseData::from_bytes(compressed)
}

fn session_update_mode_envelope(mode: Option<&str>) -> pb::SpecsEnvelope {
    pb::SpecsEnvelope {
        name: "test_gate".to_string(),
        checksum: "checksum".to_string(),
        data: Some(
            pb::Spec {
                entity: pb::EntityType::EntityFeatureGate as i32,
                session_update_mode: mode.map(str::to_string),
                ..pb::Spec::default()
            }
            .encode_to_vec(),
        ),
        ..pb::SpecsEnvelope::default()
    }
}

fn matching_preloaded_spec(_: &InternedString) -> Option<SpecPointer> {
    Some(SpecPointer::from_spec(
        spec_from_pb(
            "checksum".to_string(),
            pb::Spec {
                entity: pb::EntityType::EntityFeatureGate as i32,
                ..pb::Spec::default()
            },
        )
        .unwrap(),
    ))
}

fn no_preloaded_spec(_: &InternedString) -> Option<SpecPointer> {
    None
}

#[test]
fn spec_from_pb_preserves_session_update_mode() {
    let spec = spec_from_pb(
        "checksum".to_string(),
        pb::Spec {
            entity: pb::EntityType::EntityFeatureGate as i32,
            session_update_mode: Some("live".to_string()),
            ..pb::Spec::default()
        },
    )
    .unwrap();

    assert_eq!(spec.session_update_mode.as_deref(), Some("live"));
}

#[test]
fn spec_from_pb_preserves_served_version_when_serialized_for_delta_generation() {
    let spec = spec_from_pb(
        "checksum".to_string(),
        pb::Spec {
            entity: pb::EntityType::EntityDynamicConfig as i32,
            version: 42,
            served_version: Some(41),
            ..pb::Spec::default()
        },
    )
    .unwrap();

    let json = serde_json::to_value(spec).unwrap();
    assert_eq!(json["version"], 42);
    assert_eq!(json["servedVersion"], 41);
}

#[test]
fn spec_from_pb_rejects_unhydrated_remote_config_metadata() {
    let result = spec_from_pb(
        "checksum".to_string(),
        pb::Spec {
            entity: pb::EntityType::EntityDynamicConfig as i32,
            remote_config_metadata: Some(pb::RemoteConfigValueMetadata::default()),
            ..pb::Spec::default()
        },
    );

    assert!(matches!(
        result,
        Err(crate::StatsigErr::ProtobufParseError(tag, message))
            if tag == "proto::RemoteConfigMetadata"
                && message.contains("before hydration")
    ));
}

#[test]
fn full_protobuf_response_rejects_unhydrated_remote_config_metadata() {
    let current = SpecsResponseFull::default();
    let mut next = SpecsResponseFull::default();
    let mut data = full_response_with_unhydrated_remote_config_metadata();

    let result = deserialize_protobuf(&OpsStatsForInstance::new(), &current, &mut next, &mut data);

    assert!(matches!(
        result,
        Err(crate::StatsigErr::ProtobufParseError(tag, message))
            if tag == "proto::RemoteConfigMetadata"
                && message.contains("before hydration")
    ));
    assert!(next.dynamic_configs.is_empty());
}

#[tokio::test]
async fn matching_gate_or_layer_checksum_cannot_hide_forbidden_metadata() {
    for kind in [
        pb::SpecsEnvelopeKind::FeatureGate,
        pb::SpecsEnvelopeKind::LayerConfig,
    ] {
        let mut envelope = entity_envelope(kind, "cached", 7);
        let mut current = SpecsResponseFull::default();
        let mut initial = full_dynamic_config_response(std::slice::from_ref(&envelope), 1);
        hydrated_store_update(&SpecsResponseFull::default(), &mut current, &mut initial)
            .await
            .unwrap();

        let mut spec = pb::Spec::decode(envelope.data.as_deref().unwrap()).unwrap();
        spec.remote_config_metadata = Some(Default::default());
        envelope.data = Some(spec.encode_to_vec());
        let mut update = full_dynamic_config_response(&[envelope], 2);
        let error = hydrated_store_update(&current, &mut SpecsResponseFull::default(), &mut update)
            .await
            .expect_err("a matching checksum must not bypass validation");
        assert!(error.to_string().contains("unsupported_entity"), "{error}");
    }
}

#[tokio::test]
async fn matching_config_checksum_cannot_hide_unmarked_remote_rule() {
    let mut envelope = entity_envelope(pb::SpecsEnvelopeKind::DynamicConfig, "cached", 7);
    let mut current = SpecsResponseFull::default();
    let mut initial = full_dynamic_config_response(std::slice::from_ref(&envelope), 1);
    hydrated_store_update(&SpecsResponseFull::default(), &mut current, &mut initial)
        .await
        .unwrap();

    let mut spec = pb::Spec::decode(envelope.data.as_deref().unwrap()).unwrap();
    spec.rules.push(pb::Rule {
        remote_config_metadata: Some(Default::default()),
        ..Default::default()
    });
    envelope.data = Some(spec.encode_to_vec());
    let mut update = full_dynamic_config_response(&[envelope], 2);
    let sync = deserialize_protobuf(
        &OpsStatsForInstance::new(),
        &current,
        &mut SpecsResponseFull::default(),
        &mut update,
    );
    update.rewind().unwrap();
    let hydrated =
        hydrated_store_update(&current, &mut SpecsResponseFull::default(), &mut update).await;
    for error in [sync.unwrap_err(), hydrated.unwrap_err()] {
        assert!(
            super::is_unhydrated_remote_config_metadata_error(&error),
            "{error}"
        );
    }
}

#[test]
fn protobuf_session_update_mode_bypasses_matching_preloaded_spec() {
    let existing = SpecsHashMap::default();
    let mut next = SpecsHashMap::default();

    SpecsResponseFull::handle_individual_spec_update(
        "FeatureGate",
        session_update_mode_envelope(Some("live")),
        &existing,
        &mut next,
        matching_preloaded_spec,
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap();

    let spec = next
        .get(&InternedString::from_str_ref("test_gate"))
        .unwrap();
    assert_eq!(spec.session_update_mode(), Some("live"));
}

#[test]
fn protobuf_preserving_parser_reuses_matching_existing_session_update_mode_spec() {
    let name = InternedString::from_str_ref("test_gate");
    let existing_spec = SpecPointer::from_spec(
        spec_from_pb(
            "checksum".to_string(),
            pb::Spec {
                entity: pb::EntityType::EntityFeatureGate as i32,
                session_update_mode: Some("live".to_string()),
                ..pb::Spec::default()
            },
        )
        .unwrap(),
    );
    let existing_pointer = existing_spec.clone().into_pointer().unwrap();
    let mut existing = SpecsHashMap::default();
    existing.insert(name.clone(), existing_spec);
    let mut next = SpecsHashMap::default();

    SpecsResponseFull::handle_individual_spec_update(
        "FeatureGate",
        session_update_mode_envelope(Some("live")),
        &existing,
        &mut next,
        matching_preloaded_spec,
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap();

    let next_pointer = next.get(&name).unwrap().clone().into_pointer().unwrap();
    assert!(Arc::ptr_eq(&existing_pointer, &next_pointer));
}

#[test]
fn protobuf_default_parser_reuses_matching_preloaded_spec_with_session_update_mode() {
    let existing = SpecsHashMap::default();
    let mut next = SpecsHashMap::default();

    SpecsResponseFull::handle_individual_spec_update(
        "FeatureGate",
        session_update_mode_envelope(Some("live")),
        &existing,
        &mut next,
        matching_preloaded_spec,
        SpecsResponseParseOptions::default(),
    )
    .unwrap();

    let spec = next
        .get(&InternedString::from_str_ref("test_gate"))
        .unwrap();
    assert_eq!(spec.session_update_mode(), None);
}

#[test]
fn protobuf_preserving_parser_reuses_matching_existing_spec_without_session_update_mode() {
    let name = InternedString::from_str_ref("test_gate");
    let existing_spec = matching_preloaded_spec(&name).unwrap();
    let existing_pointer = existing_spec.clone().into_pointer().unwrap();
    let mut existing = SpecsHashMap::default();
    existing.insert(name.clone(), existing_spec);
    let mut next = SpecsHashMap::default();

    SpecsResponseFull::handle_individual_spec_update(
        "FeatureGate",
        session_update_mode_envelope(None),
        &existing,
        &mut next,
        no_preloaded_spec,
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap();

    let next_pointer = next.get(&name).unwrap().clone().into_pointer().unwrap();
    assert!(Arc::ptr_eq(&existing_pointer, &next_pointer));
}

#[test]
fn copy_prev_preserves_owned_session_update_mode_spec() {
    let mut payload: serde_json::Value =
        serde_json::from_slice(include_bytes!("../../../tests/data/eval_proj_dcs.json")).unwrap();
    let gates = payload["feature_gates"].as_object_mut().unwrap();
    let name = gates.keys().next().unwrap().clone();
    gates[&name]["sessionUpdateMode"] = serde_json::Value::String("live".to_string());
    let payload = serde_json::to_vec(&payload).unwrap();
    let current = SpecsResponseFull::deserialize_json_with_options(
        &payload,
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap();
    let mut data = checksum_only_delta(&current, current.time + 1, "next-checksum");
    let mut next = SpecsResponseFull::default();

    deserialize_protobuf_with_options(
        &OpsStatsForInstance::new(),
        &current,
        &mut next,
        &mut data,
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap();

    let spec = next
        .feature_gates
        .get(&InternedString::from_str_ref(&name))
        .unwrap();
    assert_eq!(spec.session_update_mode(), Some("live"));
}

fn entity_envelope(kind: pb::SpecsEnvelopeKind, name: &str, checksum: u32) -> pb::SpecsEnvelope {
    let data = match kind {
        pb::SpecsEnvelopeKind::FeatureGate
        | pb::SpecsEnvelopeKind::DynamicConfig
        | pb::SpecsEnvelopeKind::LayerConfig => {
            let entity = match kind {
                pb::SpecsEnvelopeKind::FeatureGate => pb::EntityType::EntityFeatureGate,
                pb::SpecsEnvelopeKind::DynamicConfig => pb::EntityType::EntityDynamicConfig,
                pb::SpecsEnvelopeKind::LayerConfig => pb::EntityType::EntityLayer,
                _ => unreachable!(),
            };
            pb::Spec {
                salt: format!("{name}-salt"),
                enabled: true,
                entity: entity as i32,
                ..pb::Spec::default()
            }
            .encode_to_vec()
        }
        pb::SpecsEnvelopeKind::ParamStore => {
            br#"{"parameters":{},"targetAppIDs":null,"version":null,"checksum":null}"#.to_vec()
        }
        pb::SpecsEnvelopeKind::Condition => pb::Condition {
            condition_type: pb::ConditionType::Public as i32,
            ..pb::Condition::default()
        }
        .encode_to_vec(),
        _ => unreachable!(),
    };

    pb::SpecsEnvelope {
        kind: kind as i32,
        name: name.to_string(),
        checksum: checksum.to_string(),
        data: Some(data),
    }
}

#[test]
fn checksum_only_spec_keeps_published_version_over_preload() {
    let name = InternedString::from_str_ref("test_gate");
    let mut envelope = session_update_mode_envelope(None);
    let mut spec = pb::Spec::decode(envelope.data.take().unwrap().as_slice()).unwrap();
    spec.served_version = Some(9);
    let mut current = SpecsHashMap::default();
    current.insert(
        name.clone(),
        SpecPointer::from_spec(spec_from_pb(envelope.checksum.clone(), spec).unwrap()),
    );
    let mut next = SpecsHashMap::default();
    SpecsResponseFull::handle_individual_spec_update(
        "FeatureGate",
        envelope,
        &current,
        &mut next,
        matching_preloaded_spec,
        SpecsResponseParseOptions::default(),
    )
    .unwrap();
    assert_eq!(next.get(&name).unwrap().view().served_version(), Some(9));
}

#[test]
fn empty_checksum_cannot_substitute_for_missing_entity_data() {
    let mut current = SpecsResponseFull::default();
    let mut checksums = SpecsFieldChecksums::default();
    for kind in [
        pb::SpecsEnvelopeKind::FeatureGate,
        pb::SpecsEnvelopeKind::Condition,
        pb::SpecsEnvelopeKind::ParamStore,
    ] {
        let mut envelope = entity_envelope(kind, "cached", 7);
        envelope.checksum.clear();
        apply_entity_update(
            kind,
            envelope.clone(),
            &SpecsResponseFull::default(),
            &mut current,
            SpecsResponseParseOptions::default(),
            &mut checksums,
        )
        .unwrap();
        envelope.data = None;
        let error = apply_entity_update(
            kind,
            envelope,
            &current,
            &mut SpecsResponseFull::default(),
            SpecsResponseParseOptions::default(),
            &mut checksums,
        )
        .unwrap_err();
        assert!(error.to_string().contains("No data"), "{error}");
    }
}

#[test]
fn incremental_field_checksums_track_replacements_and_deletions() {
    let cases = [
        (
            pb::SpecsEnvelopeKind::FeatureGate,
            "checksum-test-gate",
            11,
            101,
        ),
        (
            pb::SpecsEnvelopeKind::DynamicConfig,
            "checksum-test-config",
            12,
            102,
        ),
        (
            pb::SpecsEnvelopeKind::LayerConfig,
            "checksum-test-layer",
            13,
            103,
        ),
        (
            pb::SpecsEnvelopeKind::ParamStore,
            "checksum-test-store",
            14,
            104,
        ),
        (
            pb::SpecsEnvelopeKind::Condition,
            "checksum-test-condition",
            15,
            105,
        ),
    ];
    let empty = SpecsResponseFull::default();
    let mut current = SpecsResponseFull::default();
    let mut field_checksums = SpecsFieldChecksums::default();

    for &(kind, name, old_checksum, _) in &cases {
        apply_entity_update(
            kind,
            entity_envelope(kind, name, old_checksum),
            &empty,
            &mut current,
            SpecsResponseParseOptions::default(),
            &mut field_checksums,
        )
        .unwrap();
    }

    assert_eq!(field_checksums, SpecsFieldChecksums::from_specs(&current));
    assert_eq!(
        field_checksums,
        SpecsFieldChecksums {
            experiment_to_layer_sha256: None,
            condition_map: 15,
            dynamic_configs: 12,
            feature_gates: 11,
            layer_configs: 13,
            param_stores: 14,
        }
    );

    let mut next = SpecsResponseFull::default();
    next.copy_previous_values_from(&current);
    for &(kind, name, _, new_checksum) in &cases {
        apply_entity_update(
            kind,
            entity_envelope(kind, name, new_checksum),
            &current,
            &mut next,
            SpecsResponseParseOptions::default(),
            &mut field_checksums,
        )
        .unwrap();
    }

    assert_eq!(field_checksums, SpecsFieldChecksums::from_specs(&next));
    assert_eq!(
        field_checksums,
        SpecsFieldChecksums {
            experiment_to_layer_sha256: None,
            condition_map: 105,
            dynamic_configs: 102,
            feature_gates: 101,
            layer_configs: 103,
            param_stores: 104,
        }
    );

    next.apply_deletions(
        pb::RulesetsResponseDeletions {
            dynamic_configs: vec!["checksum-test-config".to_string()],
            feature_gates: vec!["checksum-test-gate".to_string()],
            layer_configs: vec!["checksum-test-layer".to_string()],
            condition_map: vec!["checksum-test-condition".to_string()],
            param_stores: vec!["checksum-test-store".to_string()],
            ..pb::RulesetsResponseDeletions::default()
        },
        &mut field_checksums,
    );

    assert_eq!(field_checksums, SpecsFieldChecksums::default());
    assert_eq!(field_checksums, SpecsFieldChecksums::from_specs(&next));
}

#[tokio::test]
async fn checksum_only_delta_defers_copy_prev_for_the_store() {
    let current: SpecsResponseFull =
        serde_json::from_slice(include_bytes!("../../../tests/data/eval_proj_dcs.json")).unwrap();
    let next_lcut = current.time + 1;
    let mut data = checksum_only_delta(&current, next_lcut, "next-checksum");
    let mut next = SpecsResponseFull::default();

    let update = deserialize_protobuf_for_store_with_options(
        &OpsStatsForInstance::new(),
        ProtobufStoreParseBase::new(
            &current,
            SpecDecodeStats::default(),
            &SpecsFieldChecksums::from_specs(&current),
            &Default::default(),
        ),
        &mut next,
        &mut data,
        SpecsResponseParseOptions::default(),
    )
    .unwrap();

    assert_eq!(
        update,
        ProtobufUpdate::CursorOnly {
            lcut: next_lcut,
            checksum: "next-checksum".to_string(),
            field_checksums: SpecsFieldChecksums::from_specs(&current),
        }
    );
    assert!(next.feature_gates.is_empty());
    assert!(next.dynamic_configs.is_empty());
    assert!(next.condition_map.is_empty());

    let mut hydrated_next = SpecsResponseFull::default();
    let hydrated_update = hydrated_store_update(
        &current,
        &mut hydrated_next,
        &mut checksum_only_delta(&current, next_lcut, "next-checksum"),
    )
    .await
    .unwrap();
    assert_eq!(hydrated_update, update);
    assert!(hydrated_next.feature_gates.is_empty());
    assert!(hydrated_next.dynamic_configs.is_empty());
    assert!(hydrated_next.condition_map.is_empty());
}

#[test]
fn incremental_checksums_match_full_scan_across_update_sequences() {
    let kinds = [
        pb::SpecsEnvelopeKind::FeatureGate,
        pb::SpecsEnvelopeKind::DynamicConfig,
        pb::SpecsEnvelopeKind::LayerConfig,
        pb::SpecsEnvelopeKind::ParamStore,
        pb::SpecsEnvelopeKind::Condition,
    ];
    let mut current = SpecsResponseFull::default();
    let mut checksums = SpecsFieldChecksums::default();
    for kind in kinds {
        apply_entity_update(
            kind,
            entity_envelope(kind, "untouched-entity", 100),
            &SpecsResponseFull::default(),
            &mut current,
            SpecsResponseParseOptions::default(),
            &mut checksums,
        )
        .unwrap();
    }
    let untouched_checksums = checksums;

    for generation in 1..=20 {
        let mut next = SpecsResponseFull::default();
        next.copy_previous_values_from(&current);
        for kind in kinds {
            for checksum in ["0", "4294967295", "not-numeric", "", "42"] {
                let mut envelope = entity_envelope(kind, "sequence-entity", generation);
                envelope.checksum = checksum.to_string();
                apply_entity_update(
                    kind,
                    envelope,
                    &current,
                    &mut next,
                    SpecsResponseParseOptions::default(),
                    &mut checksums,
                )
                .unwrap();
                assert_eq!(checksums, SpecsFieldChecksums::from_specs(&next));
            }

            let mut malformed = entity_envelope(kind, "sequence-entity", generation);
            malformed.data = None;
            let before = checksums;
            assert!(
                apply_entity_update(
                    kind,
                    malformed,
                    &current,
                    &mut next,
                    SpecsResponseParseOptions::default(),
                    &mut checksums,
                )
                .is_err()
            );
            assert_eq!(checksums, before);
            assert_eq!(checksums, SpecsFieldChecksums::from_specs(&next));
        }

        if generation % 2 == 0 {
            let names = vec![
                "sequence-entity".to_string(),
                "sequence-entity".to_string(),
                "missing-entity".to_string(),
            ];
            next.apply_deletions(
                pb::RulesetsResponseDeletions {
                    feature_gates: names.clone(),
                    dynamic_configs: names.clone(),
                    layer_configs: names.clone(),
                    param_stores: names.clone(),
                    condition_map: names,
                    ..pb::RulesetsResponseDeletions::default()
                },
                &mut checksums,
            );
            assert_eq!(checksums, untouched_checksums);
            assert_eq!(checksums, SpecsFieldChecksums::from_specs(&next));
        }
        current = next;
    }
}

#[test]
fn store_decoder_rejects_stale_cached_field_checksums() {
    let current: SpecsResponseFull =
        serde_json::from_slice(include_bytes!("../../../tests/data/eval_proj_dcs.json")).unwrap();
    let mut cached = SpecsFieldChecksums::from_specs(&current);
    cached.dynamic_configs = cached.dynamic_configs.wrapping_add(1);
    let mut data = checksum_only_delta(&current, current.time + 1, "next-checksum");
    let mut next = SpecsResponseFull::default();

    let result = deserialize_protobuf_for_store_with_options(
        &OpsStatsForInstance::new(),
        ProtobufStoreParseBase::new(
            &current,
            SpecDecodeStats::default(),
            &cached,
            &Default::default(),
        ),
        &mut next,
        &mut data,
        SpecsResponseParseOptions::default(),
    );

    assert!(matches!(result, Err(StatsigErr::ChecksumFailure(_))));
}

struct InterruptingShortReader<'a> {
    source: &'a mut dyn Read,
    chunk_size: usize,
    interrupt_next: bool,
}

impl Read for InterruptingShortReader<'_> {
    fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
        self.interrupt_next = !self.interrupt_next;
        if self.interrupt_next {
            return Err(std::io::ErrorKind::Interrupted.into());
        }
        let len = buf.len().min(self.chunk_size);
        self.source.read(&mut buf[..len])
    }
}

#[test]
fn reader_decoder_matches_compressed_snapshot_and_cursor_only_delta() {
    let current: SpecsResponseFull =
        serde_json::from_slice(include_bytes!("../../../tests/data/eval_proj_dcs.json")).unwrap();
    let snapshot = include_bytes!("../../../tests/data/eval_proj_dcs.pb.br").to_vec();
    let delta = checksum_only_delta(&current, current.time + 1, "next-checksum")
        .read_to_bytes()
        .unwrap();
    for compressed in [snapshot, delta] {
        let mut expected = SpecsResponseFull::default();
        deserialize_protobuf(
            &OpsStatsForInstance::new(),
            &current,
            &mut expected,
            &mut ResponseData::from_bytes(compressed.clone()),
        )
        .unwrap();
        for chunk_size in [1, 7, BUFFER_SIZE] {
            let mut decompressor = brotli::Decompressor::new(compressed.as_slice(), BUFFER_SIZE);
            let mut reader = InterruptingShortReader {
                source: &mut decompressor,
                chunk_size,
                interrupt_next: false,
            };
            let mut actual = SpecsResponseFull::default();
            deserialize_protobuf_from_reader(
                &OpsStatsForInstance::new(),
                &current,
                &mut actual,
                &mut reader,
            )
            .unwrap();
            assert_eq!(
                serde_json::to_value(&actual).unwrap(),
                serde_json::to_value(&expected).unwrap()
            );
        }
    }
}

#[test]
fn reader_decoder_returns_errors_for_incomplete_frames_and_io_failures() {
    let mut overflowing_length = Vec::new();
    prost::encode_length_delimiter(usize::MAX, &mut overflowing_length).unwrap();
    let mut failures: Vec<Box<dyn Read>> = vec![
        Box::new(std::io::Cursor::new(overflowing_length)),
        Box::new(std::io::empty()),
        Box::new(std::io::Cursor::new(vec![0x80])),
        Box::new(std::io::Cursor::new(vec![5, 1])),
        Box::new(std::io::Cursor::new(vec![0xff; 10])),
    ];
    struct FailedReader;
    impl Read for FailedReader {
        fn read(&mut self, _: &mut [u8]) -> std::io::Result<usize> {
            Err(std::io::Error::other("reader failed"))
        }
    }
    failures.push(Box::new(FailedReader));
    for mut reader in failures {
        assert!(matches!(
            deserialize_protobuf_from_reader(
                &OpsStatsForInstance::new(),
                &SpecsResponseFull::default(),
                &mut SpecsResponseFull::default(),
                reader.as_mut(),
            ),
            Err(StatsigErr::ProtobufParseError(_, _))
        ));
    }
}

#[test]
fn public_decoder_still_materializes_checksum_only_deltas() {
    let current: SpecsResponseFull =
        serde_json::from_slice(include_bytes!("../../../tests/data/eval_proj_dcs.json")).unwrap();
    let next_lcut = current.time + 1;
    let mut data = checksum_only_delta(&current, next_lcut, "next-checksum");
    let mut next = SpecsResponseFull::default();

    deserialize_protobuf(&OpsStatsForInstance::new(), &current, &mut next, &mut data).unwrap();

    assert!(next.has_same_semantic_values_as(&current));
    assert_eq!(next.time, next_lcut);
    assert_eq!(next.checksum.as_deref(), Some("next-checksum"));
    assert_eq!(next.feature_gates, current.feature_gates);
    assert_eq!(next.dynamic_configs, current.dynamic_configs);
    assert_eq!(next.condition_map, current.condition_map);
}

#[test]
fn rules_from_pb_preserves_shared_control_experiments() {
    let encoded = pb::Rule {
        shared_control_experiments: vec![
            pb::SharedControlExperiment {
                name: "ranking_experiment".to_string(),
                control_group_id: "ranking_control".to_string(),
            },
            pb::SharedControlExperiment {
                name: "pipeline_experiment".to_string(),
                control_group_id: "pipeline_control".to_string(),
            },
        ],
        ..pb::Rule::default()
    }
    .encode_to_vec();

    let rules = rules_from_pb(vec![
        pb::Rule::decode(encoded.as_slice()).expect("protobuf rule should decode"),
        pb::Rule::default(),
    ])
    .expect("protobuf rules should parse");

    let experiments = rules[0]
        .shared_control_experiments
        .as_ref()
        .expect("shared-control experiments should survive protobuf decoding");
    assert_eq!(experiments.len(), 2);
    assert_eq!(experiments[0].name.as_str(), "ranking_experiment");
    assert_eq!(experiments[0].control_group_id.as_str(), "ranking_control");
    assert_eq!(experiments[1].name.as_str(), "pipeline_experiment");
    assert_eq!(experiments[1].control_group_id.as_str(), "pipeline_control");
    assert!(rules[1].shared_control_experiments.is_none());
}

#[test]
fn rules_from_pb_preserves_sampling_rate() {
    let rules = rules_from_pb(vec![pb::Rule {
        name: "rule".to_string(),
        pass_percentage: 100,
        id: "rule-id".to_string(),
        salt: None,
        conditions: vec![],
        id_type: None,
        return_value: None,
        group_name: None,
        config_delegate: None,
        is_experiment_group: None,
        is_control_group: None,
        sampling_rate: Some(201.0),
        pass_percentage_float: None,
        ..pb::Rule::default()
    }])
    .expect("protobuf rule should parse");

    assert_eq!(rules[0].sampling_rate, Some(201));
}

#[test]
fn condition_from_pb_compiles_dispatch_tags() {
    let condition = condition_from_pb(pb::Condition {
        condition_type: pb::ConditionType::UserField as i32,
        operator: Some(pb::Operator::Any as i32),
        field: Some("email".to_string()),
        ..pb::Condition::default()
    })
    .expect("protobuf condition should parse");

    assert_eq!(condition.compiled_condition_type, ConditionType::UserField);
    assert_eq!(condition.compiled_operator, ConditionOperator::Any);
}

#[test]
fn condition_from_pb_rejects_malformed_additional_values_before_invalid_id_type() {
    let error = condition_from_pb(pb::Condition {
        condition_type: pb::ConditionType::UserBucket as i32,
        additional_values: Some(b"{".to_vec()),
        id_type: Some(pb::IdType {
            id_type: Some(pb::id_type::IdType::KnownIdType(-1)),
        }),
        ..Default::default()
    })
    .unwrap_err();
    assert!(
        matches!(error, StatsigErr::ProtobufParseError(tag, _) if tag == "proto::AdditionalValues")
    );
}

#[test]
fn condition_from_pb_compiles_cron_window() {
    let condition = condition_from_pb(pb::Condition {
        condition_type: pb::ConditionType::CurrentTime as i32,
        operator: Some(pb::Operator::InCronWindow as i32),
        target_value: Some(pb::AnyValue {
            value: Some(pb::any_value::Value::StringValue(
                "0 22 * * *|43200".to_string(),
            )),
        }),
        ..pb::Condition::default()
    })
    .expect("cron window protobuf condition should parse");

    assert_eq!(condition.compiled_operator, ConditionOperator::InCronWindow);
    assert!(condition.compiled_cron_window.is_some());
}

#[test]
fn condition_from_pb_maps_experiment_group_semantics() {
    let condition = condition_from_pb(pb::Condition {
        condition_type: pb::ConditionType::ExperimentGroup as i32,
        ..pb::Condition::default()
    })
    .expect("experiment group protobuf conditions should parse");

    assert_eq!(condition.condition_type, "experiment_group");
    assert_eq!(
        condition.compiled_condition_type,
        ConditionType::ExperimentGroup
    );
}

#[test]
fn rules_from_pb_prefers_float_pass_percentage() {
    let rules = rules_from_pb(vec![pb::Rule {
        name: "rule".to_string(),
        pass_percentage: 0,
        id: "rule-id".to_string(),
        salt: None,
        conditions: vec![],
        id_type: None,
        return_value: None,
        group_name: None,
        config_delegate: None,
        is_experiment_group: None,
        is_control_group: None,
        sampling_rate: None,
        pass_percentage_float: Some(0.5),
        ..pb::Rule::default()
    }])
    .expect("protobuf rule should parse");

    assert_eq!(rules[0].pass_percentage, 0.5);
}

#[test]
fn rules_from_pb_respects_explicit_zero_float_pass_percentage() {
    let rules = rules_from_pb(vec![pb::Rule {
        name: "rule".to_string(),
        pass_percentage: 100,
        id: "rule-id".to_string(),
        salt: None,
        conditions: vec![],
        id_type: None,
        return_value: None,
        group_name: None,
        config_delegate: None,
        is_experiment_group: None,
        is_control_group: None,
        sampling_rate: None,
        pass_percentage_float: Some(0.0),
        ..pb::Rule::default()
    }])
    .expect("protobuf rule should parse");

    assert_eq!(rules[0].pass_percentage, 0.0);
}

#[test]
fn rules_from_pb_falls_back_to_legacy_pass_percentage() {
    let rules = rules_from_pb(vec![pb::Rule {
        name: "rule".to_string(),
        pass_percentage: 42,
        id: "rule-id".to_string(),
        salt: None,
        conditions: vec![],
        id_type: None,
        return_value: None,
        group_name: None,
        config_delegate: None,
        is_experiment_group: None,
        is_control_group: None,
        sampling_rate: None,
        pass_percentage_float: None,
        ..pb::Rule::default()
    }])
    .expect("protobuf rule should parse");

    assert_eq!(rules[0].pass_percentage, 42.0);
}

pub(crate) fn full_dynamic_config_response(
    envelopes: &[pb::SpecsEnvelope],
    time: u64,
) -> ResponseData {
    full_response_with_rest(envelopes, time, br#"{"experiment_to_layer":{}}"#.to_vec())
}

fn full_response_with_rest(
    envelopes: &[pb::SpecsEnvelope],
    time: u64,
    rest: Vec<u8>,
) -> ResponseData {
    let mut response = vec![pb::SpecsEnvelope {
        kind: pb::SpecsEnvelopeKind::TopLevel as i32,
        data: Some(
            pb::SpecsTopLevel {
                time,
                has_updates: true,
                may_have_remote_config_metadata: Some(false),
                rest,
                ..Default::default()
            }
            .encode_to_vec(),
        ),
        ..Default::default()
    }];
    response.extend_from_slice(envelopes);
    response.push(pb::SpecsEnvelope {
        kind: pb::SpecsEnvelopeKind::Done as i32,
        ..Default::default()
    });
    compressed_response(response)
}

#[tokio::test]
async fn prepared_protobuf_rejects_unrepresentable_top_level_returnables() {
    use serde_json::json;
    let current = SpecsResponseFull::default();
    for (key, spec, field) in [
        (
            "override_rules",
            json!({
                "name": "rule", "id": "rule", "idType": "userID", "conditions": [],
                "passPercentage": 100, "returnValue": ["invalid"]
            }),
            "returnValue",
        ),
        (
            "cmab_configs",
            json!({
                "salt": "cmab", "idType": "userID", "enabled": true, "version": 1,
                "sampleRate": 1, "higherIsBetter": true, "groups": [], "defaultValue": 42
            }),
            "defaultValue",
        ),
    ] {
        let rest = json!({"experiment_to_layer": {}, key: {"invalid": spec}});
        let response = || full_response_with_rest(&[], 1, serde_json::to_vec(&rest).unwrap());
        let mut ordinary = SpecsResponseFull::default();
        hydrated_store_update(&current, &mut ordinary, &mut response())
            .await
            .unwrap();
        assert_eq!(
            serde_json::to_value(ordinary).unwrap()[key]["invalid"][field],
            json!({})
        );

        let error = hydrated_store_update_with_options(
            &current,
            &mut SpecsResponseFull::default(),
            &mut response(),
            SpecsResponseParseOptions::for_full_snapshot(),
        )
        .await
        .unwrap_err();
        assert!(
            matches!(error, StatsigErr::ProtobufParseError(tag, _) if tag == "proto::SpecsResponsePartial")
        );
    }
}

#[test]
fn archived_field_checksums_preserve_the_v3_wire_order() {
    let checksums = SpecsFieldChecksums {
        experiment_to_layer_sha256: Some([7; 32]),
        condition_map: 11,
        dynamic_configs: 22,
        feature_gates: 33,
        layer_configs: 44,
        param_stores: 55,
    };
    let original = rkyv::to_bytes::<rkyv::rancor::Error>(&[11u64, 22, 33, 44, 55]).unwrap();
    let named = rkyv::to_bytes::<rkyv::rancor::Error>(&checksums).unwrap();
    assert_eq!(original.as_slice(), named.as_slice());
}

#[test]
fn prepared_protobuf_accepts_an_omitted_format() {
    let mut response = full_dynamic_config_response(&[], 1);
    let mut specs = SpecsResponseFull::default();
    deserialize_protobuf_with_options(
        &OpsStatsForInstance::new(),
        &SpecsResponseFull::default(),
        &mut specs,
        &mut response,
        SpecsResponseParseOptions::for_full_snapshot(),
    )
    .unwrap();
    assert_eq!(specs.response_format, None);
}

#[tokio::test]
async fn prepared_protobuf_requires_present_control_checksums_to_agree() {
    let current = SpecsResponseFull::default();
    for (nested, top, done, conflict) in [
        ("", "", "", false),
        ("a", "", "", false),
        ("", "a", "", false),
        ("", "", "a", false),
        ("", "a", "a", false),
        ("a", "a", "a", false),
        ("a", "b", "", true),
        ("a", "", "b", true),
        ("", "a", "b", true),
        ("a", "a", "b", true),
    ] {
        let mut response = compressed_response([
            pb::SpecsEnvelope {
                kind: pb::SpecsEnvelopeKind::TopLevel as i32,
                checksum: top.into(),
                data: Some(
                    pb::SpecsTopLevel {
                        checksum: nested.into(),
                        rest: br#"{"experiment_to_layer":{}}"#.to_vec(),
                        ..Default::default()
                    }
                    .encode_to_vec(),
                ),
                ..Default::default()
            },
            pb::SpecsEnvelope {
                kind: pb::SpecsEnvelopeKind::Done as i32,
                checksum: done.into(),
                ..Default::default()
            },
        ]);
        for (options, reject_conflicts) in [
            (SpecsResponseParseOptions::for_full_snapshot(), true),
            (SpecsResponseParseOptions::default(), false),
            (SpecsResponseParseOptions::for_shared_preload(), false),
        ] {
            let mut sync_specs = SpecsResponseFull::default();
            let mut hydrated_specs = SpecsResponseFull::default();
            response.rewind().unwrap();
            let sync = deserialize_protobuf_with_options(
                &OpsStatsForInstance::new(),
                &current,
                &mut sync_specs,
                &mut response,
                options,
            );
            let hydrated = hydrated_store_update_with_options(
                &current,
                &mut hydrated_specs,
                &mut response,
                options,
            )
            .await
            .map(|_| ());
            for (result, specs) in [(sync, sync_specs), (hydrated, hydrated_specs)] {
                if reject_conflicts && conflict {
                    assert!(
                        matches!(result, Err(StatsigErr::ProtobufParseError(_, message))
                        if message == "Conflicting full snapshot checksums")
                    );
                } else {
                    result.unwrap();
                    assert_eq!(specs.checksum.as_deref(), Some(nested));
                }
            }
        }
    }
}

rusty_fork_test! {
    #[test]
    fn prepared_protobuf_validates_wire_bytes_with_matching_mmap_checksum() {
        use crate::interned_values::interned_store::{
            preload_mmap_v2_for_test, write_mmap_v2_for_test,
        };
        let ops = OpsStatsForInstance::new();
        let empty = SpecsResponseFull::default();
        let mut envelope = entity_envelope(pb::SpecsEnvelopeKind::DynamicConfig, "config", 5);
        let mut artifact = SpecsResponseFull::default();
        deserialize_protobuf(
            &ops, &empty, &mut artifact,
            &mut full_dynamic_config_response(std::slice::from_ref(&envelope), 1),
        ).unwrap();
        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().join("prepared.mmap");
        write_mmap_v2_for_test(&serde_json::to_vec(&artifact).unwrap(), &path).unwrap();
        preload_mmap_v2_for_test(&path).unwrap();

        // The metadata probe skips salt (field 1). A full decode rejects invalid UTF-8.
        envelope.data = Some(vec![0x0a, 1, 0xff]);
        let mut ordinary = SpecsResponseFull::default();
        deserialize_protobuf(
            &ops, &empty, &mut ordinary,
            &mut full_dynamic_config_response(std::slice::from_ref(&envelope), 2),
        ).unwrap();
        let name = InternedString::from_str_ref("config");
        assert!(ordinary.dynamic_configs.get(&name).unwrap().is_mmap());

        let error = deserialize_protobuf_with_options(
            &ops, &artifact, &mut SpecsResponseFull::default(),
            &mut full_dynamic_config_response(&[envelope], 2),
            SpecsResponseParseOptions::for_full_snapshot(),
        ).unwrap_err();
        assert!(matches!(error, StatsigErr::ProtobufParseError(tag, _) if tag == "proto::DynamicConfig"));
    }
}

rusty_fork_test! {
    #[test]
    fn prepared_specs_preserve_wire_session_modes_with_matching_v2_specs() {
        use crate::interned_values::interned_store::{
            preload_mmap_v2_for_test, write_mmap_v2_for_test,
        };
        use crate::specs_response::parse_options::with_parse_options;
        let ops = OpsStatsForInstance::new();
        let empty = SpecsResponseFull::default();
        let mut envelopes = [
            entity_envelope(pb::SpecsEnvelopeKind::FeatureGate, "gate", 1),
            entity_envelope(pb::SpecsEnvelopeKind::DynamicConfig, "config", 2),
            entity_envelope(pb::SpecsEnvelopeKind::LayerConfig, "layer", 3),
        ];
        for envelope in &mut envelopes {
            let mut spec = pb::Spec::decode(envelope.data.as_deref().unwrap()).unwrap();
            spec.session_update_mode = Some("live".to_owned());
            envelope.data = Some(spec.encode_to_vec());
        }
        let mut original = SpecsResponseFull::default();
        deserialize_protobuf(
            &ops,
            &empty,
            &mut original,
            &mut full_dynamic_config_response(&envelopes, 1),
        ).unwrap();
        let json = serde_json::to_vec(&original).unwrap();
        let directory = tempfile::tempdir().unwrap();
        let path = directory.path().join("session-mode.mmap");
        write_mmap_v2_for_test(&json, &path).unwrap();
        preload_mmap_v2_for_test(&path).unwrap();

        let options = SpecsResponseParseOptions::for_full_snapshot();
        let prepared_json: SpecsResponseFull =
            with_parse_options(options, || serde_json::from_slice(&json)).unwrap();
        let mut prepared_proto = SpecsResponseFull::default();
        deserialize_protobuf_with_options(
            &ops,
            &original,
            &mut prepared_proto,
            &mut full_dynamic_config_response(&envelopes, 1),
            options,
        ).unwrap();
        for snapshot in [prepared_json, prepared_proto] {
            for (map, name) in [
                (snapshot.feature_gates, "gate"),
                (snapshot.dynamic_configs, "config"),
                (snapshot.layer_configs, "layer"),
            ] {
                let spec = map.get(&InternedString::from_str_ref(name)).unwrap();
                assert_eq!(spec.session_update_mode(), Some("live"), "{name}");
                assert!(!spec.is_mmap(), "{name}");
            }
        }
    }
}

#[tokio::test]
async fn prepared_specs_reject_unrepresentable_returnables() {
    use crate::specs_response::parse_options::with_parse_options;
    let empty = SpecsResponseFull::default();
    let options = SpecsResponseParseOptions::for_full_snapshot();
    for (kind, map, value, in_rule) in [
        (
            pb::SpecsEnvelopeKind::FeatureGate,
            "feature_gates",
            "12",
            false,
        ),
        (
            pb::SpecsEnvelopeKind::DynamicConfig,
            "dynamic_configs",
            r#"["x"]"#,
            true,
        ),
        (
            pb::SpecsEnvelopeKind::LayerConfig,
            "layer_configs",
            r#""x""#,
            false,
        ),
        (
            pb::SpecsEnvelopeKind::DynamicConfig,
            "dynamic_configs",
            r#"{"x":1e10000}"#,
            false,
        ),
    ] {
        let mut envelope = entity_envelope(kind, "invalid", 1);
        let mut spec = pb::Spec::decode(envelope.data.as_deref().unwrap()).unwrap();
        let raw = Some(pb::ReturnValue {
            value: Some(pb::return_value::Value::RawValue(value.as_bytes().to_vec())),
        });
        if in_rule {
            spec.rules.push(pb::Rule {
                return_value: raw,
                ..Default::default()
            });
        } else {
            spec.default_value = raw;
        }
        envelope.data = Some(spec.encode_to_vec());
        let response = || full_dynamic_config_response(std::slice::from_ref(&envelope), 1);
        let mut ordinary = SpecsResponseFull::default();
        hydrated_store_update(&empty, &mut ordinary, &mut response())
            .await
            .unwrap();
        let mut json = serde_json::to_value(&ordinary).unwrap();
        let field = if in_rule {
            &mut json[map]["invalid"]["rules"][0]["returnValue"]
        } else {
            &mut json[map]["invalid"]["defaultValue"]
        };
        assert_eq!(*field, serde_json::json!({}));
        *field = serde_json::from_str(value).unwrap();
        let bytes = serde_json::to_vec(&json).unwrap();
        assert!(serde_json::from_slice::<SpecsResponseFull>(&bytes).is_ok());
        assert!(
            with_parse_options(options, || serde_json::from_slice::<SpecsResponseFull>(
                &bytes
            ))
            .is_err(),
            "{map}: {value}"
        );
        let mut strict = SpecsResponseFull::default();
        let error =
            hydrated_store_update_with_options(&ordinary, &mut strict, &mut response(), options)
                .await
                .unwrap_err();
        assert!(
            matches!(&error, StatsigErr::ProtobufParseError(tag, _) if tag == "proto::ReturnValue"),
            "{map}: {value}: {error:?}"
        );
    }
}

rusty_fork::rusty_fork_test! {
#[test]
fn async_protobuf_mmap_reuse_preserves_session_mode() {
    use crate::interned_values::interned_store::{preload_mmap_v2_multi_for_test, write_mmap_v2_for_test};
    let mut artifact = SpecsResponseFull::default();
    let mut envelopes = Vec::new();
    for (name, entity) in [("live_config", pb::EntityType::EntityDynamicConfig), ("live_experiment", pb::EntityType::EntityExperiment)] {
        let spec = pb::Spec {
            entity: entity as i32,
            enabled: true,
            version: 8,
            session_update_mode: Some("live".to_string()),
            default_value: Some(pb::ReturnValue { value: Some(pb::return_value::Value::RawValue(br#"{"value":1}"#.to_vec())) }),
            ..Default::default()
        };
        artifact.dynamic_configs.insert(InternedString::from_str_ref(name), SpecPointer::from_spec(spec_from_pb("1".to_string(), spec.clone()).unwrap()));
        envelopes.push(pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::DynamicConfig as i32,
            name: name.to_string(), checksum: "1".to_string(), data: Some(spec.encode_to_vec()),
        });
    }
    let directory = tempfile::tempdir().unwrap();
    let path = directory.path().join("live-configs.mmap");
    write_mmap_v2_for_test(&serde_json::to_vec(&artifact).unwrap(), &path).unwrap();
    preload_mmap_v2_multi_for_test(&[("parser-protocol-tests", &path)]).unwrap();
    tokio::runtime::Runtime::new().unwrap().block_on(async {
        let empty = SpecsResponseFull::default();
        let config_name = InternedString::from_str_ref("live_config");
        let experiment_name = InternedString::from_str_ref("live_experiment");
        let mut ordinary = SpecsResponseFull::default();
        hydrated_store_update(&empty, &mut ordinary, &mut full_dynamic_config_response(&envelopes, 1)).await.unwrap();
        assert_eq!(ordinary.dynamic_configs.get(&config_name).unwrap().session_update_mode(), None);

        let mut live = SpecsResponseFull::default();
        hydrated_store_update_with_mode(&empty, &mut live, &mut full_dynamic_config_response(&envelopes, 1), true).await.unwrap();
        assert!(live.dynamic_configs.get(&config_name).unwrap().is_mmap());
        assert!(live.dynamic_configs.get(&experiment_name).unwrap().is_mmap());
        assert_eq!(live.dynamic_configs.get(&config_name).unwrap().session_update_mode(), Some("live"));
        assert_eq!(live.dynamic_configs.get(&experiment_name).unwrap().session_update_mode(), Some("live"));

        for envelope in &mut envelopes {
            let mut spec = pb::Spec::decode(envelope.data.as_ref().unwrap().as_slice()).unwrap();
            spec.session_update_mode = None;
            envelope.data = Some(spec.encode_to_vec());
        }
        let mut no_longer_live = SpecsResponseFull::default();
        hydrated_store_update_with_mode(&live, &mut no_longer_live, &mut full_dynamic_config_response(&envelopes, 2), true).await.unwrap();
        assert!(no_longer_live.dynamic_configs.get(&config_name).unwrap().is_mmap());
        assert_eq!(no_longer_live.dynamic_configs.get(&config_name).unwrap().session_update_mode(), None);
        assert_eq!(no_longer_live.dynamic_configs.get(&experiment_name).unwrap().session_update_mode(), None);

        let mut changed = pb::Spec::decode(envelopes[0].data.as_ref().unwrap().as_slice()).unwrap();
        changed.version = 9;
        changed.default_value = Some(pb::ReturnValue { value: Some(pb::return_value::Value::RawValue(br#"{"value":2}"#.to_vec())) });
        envelopes[0].checksum = "2".to_string();
        envelopes[0].data = Some(changed.encode_to_vec());
        let mut updated = SpecsResponseFull::default();
        hydrated_store_update(&ordinary, &mut updated, &mut full_dynamic_config_response(&envelopes, 3)).await.unwrap();
        assert!(!updated.dynamic_configs.get(&config_name).unwrap().is_mmap());
        assert_eq!(serde_json::to_value(updated.dynamic_configs.get(&config_name).unwrap()).unwrap()["defaultValue"]["value"], 2);
        assert_eq!(updated.dynamic_configs.get(&config_name).unwrap().as_spec_ref().version, Some(9));
    });
}
}

#[tokio::test]
async fn protobuf_refresh_updates_served_version_even_with_the_same_checksum() {
    let name = InternedString::from_str_ref("config");
    let mut envelope = entity_envelope(pb::SpecsEnvelopeKind::DynamicConfig, "config", 7);
    let mut spec = pb::Spec::decode(envelope.data.as_deref().unwrap()).unwrap();
    let mut current = SpecsResponseFull::default();
    for (i, version) in [Some(1), Some(2), None].into_iter().enumerate() {
        spec.served_version = version;
        envelope.data = Some(spec.encode_to_vec());
        let mut response =
            full_dynamic_config_response(std::slice::from_ref(&envelope), i as u64 + 1);
        let mut next = SpecsResponseFull::default();
        hydrated_store_update(&current, &mut next, &mut response)
            .await
            .unwrap();
        assert_eq!(
            next.dynamic_configs
                .get(&name)
                .unwrap()
                .view()
                .served_version(),
            version
        );
        current = next;
    }
}

#[tokio::test]
async fn async_protobuf_reuse_updates_owned_session_mode() {
    let envelope = entity_envelope(pb::SpecsEnvelopeKind::DynamicConfig, "config", 7);
    let mut initial = SpecsResponseFull::default();
    hydrated_store_update_with_mode(
        &SpecsResponseFull::default(),
        &mut initial,
        &mut full_dynamic_config_response(std::slice::from_ref(&envelope), 1),
        true,
    )
    .await
    .unwrap();
    let name = InternedString::from_str_ref("config");
    assert_eq!(
        initial
            .dynamic_configs
            .get(&name)
            .unwrap()
            .session_update_mode(),
        None
    );
    let mut live_envelope = envelope;
    let mut spec = pb::Spec::decode(live_envelope.data.as_ref().unwrap().as_slice()).unwrap();
    spec.session_update_mode = Some("live".to_string());
    live_envelope.data = Some(spec.encode_to_vec());
    let mut live = SpecsResponseFull::default();
    hydrated_store_update_with_mode(
        &initial,
        &mut live,
        &mut full_dynamic_config_response(&[live_envelope], 2),
        true,
    )
    .await
    .unwrap();
    assert_eq!(
        live.dynamic_configs
            .get(&name)
            .unwrap()
            .session_update_mode(),
        Some("live")
    );
}

#[tokio::test]
async fn async_protobuf_preserving_reuse_keeps_full_and_delta_error_policy() {
    let envelope = entity_envelope(pb::SpecsEnvelopeKind::DynamicConfig, "config", 7);
    let name = InternedString::from_str_ref("config");
    let mut initial = SpecsResponseFull::default();
    hydrated_store_update(
        &SpecsResponseFull::default(),
        &mut initial,
        &mut full_dynamic_config_response(std::slice::from_ref(&envelope), 1),
    )
    .await
    .unwrap();
    let mut malformed = envelope;
    malformed.data = Some(vec![0x7a, 0x04, b'l']); // Truncated sessionUpdateMode.
    let mut full = SpecsResponseFull::default();
    hydrated_store_update_with_mode(
        &initial,
        &mut full,
        &mut full_dynamic_config_response(std::slice::from_ref(&malformed), 2),
        true,
    )
    .await
    .unwrap();
    assert!(full.dynamic_configs.get(&name).is_none());
    let mut delta = vec![
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::CopyPrev as i32,
            ..Default::default()
        },
        pb::SpecsEnvelope {
            kind: pb::SpecsEnvelopeKind::TopLevel as i32,
            data: Some(
                pb::SpecsTopLevel {
                    time: 2,
                    has_updates: true,
                    rest: br#"{"experiment_to_layer":{}}"#.to_vec(),
                    ..Default::default()
                }
                .encode_to_vec(),
            ),
            ..Default::default()
        },
        malformed,
    ];
    delta.push(pb::SpecsEnvelope {
        kind: pb::SpecsEnvelopeKind::Done as i32,
        ..Default::default()
    });
    let error = hydrated_store_update_with_mode(
        &initial,
        &mut SpecsResponseFull::default(),
        &mut compressed_response(delta),
        true,
    )
    .await
    .unwrap_err();
    assert!(matches!(error, StatsigErr::ProtobufParseError(_, _)));
}
