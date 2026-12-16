use super::DynamicConfigLoadMode;
use crate::specs_response::statsig_config_specs as pb;
use prost::Message;
use serde_json::json;

#[test]
fn only_exact_lazy_dynamic_config_policy_opts_in() {
    for entity in ["dynamic_config", "experiment", "feature_gate", "layer", ""] {
        for mode in [
            None,
            Some(""),
            Some("eager"),
            Some("lazy"),
            Some("Lazy"),
            Some("future"),
        ] {
            let expected = if entity == "dynamic_config" && mode == Some("lazy") {
                DynamicConfigLoadMode::Lazy
            } else {
                DynamicConfigLoadMode::Eager
            };
            assert_eq!(DynamicConfigLoadMode::from_wire(entity, mode), expected);
            let value =
                json!({"entity": entity, "loadMode": mode, "defaultValue": {"loadMode": "lazy"}});
            assert_eq!(
                DynamicConfigLoadMode::from_json_spec(&value.to_string()),
                expected
            );
        }
    }
}

#[test]
fn malformed_or_escaped_json_policy_is_safe() {
    for raw in [
        r#"{"entity":"dynamic_config"}"#,
        r#"{"entity":"dynamic_config","loadMode":true}"#,
        r#"{"entity":"dynamic_config","loadMode":{}}"#,
        r#"{"entity":4,"loadMode":"lazy"}"#,
        "null",
        "invalid",
    ] {
        assert_eq!(
            DynamicConfigLoadMode::from_json_spec(raw),
            DynamicConfigLoadMode::Eager
        );
    }
    assert_eq!(
        DynamicConfigLoadMode::from_json_spec(
            r#"{"entity":"dynamic_config","load\u004dode":"l\u0061zy","defaultValue":1e9999}"#
        ),
        DynamicConfigLoadMode::Lazy
    );
}

#[test]
fn protobuf_policy_presence_roundtrips_without_remote_metadata() {
    for entity in [
        pb::EntityType::EntityDynamicConfig,
        pb::EntityType::EntityExperiment,
    ] {
        for mode in [
            None,
            Some(pb::LoadMode::Unspecified as i32),
            Some(pb::LoadMode::Eager as i32),
            Some(pb::LoadMode::Lazy as i32),
            Some(99),
            Some(-1),
        ] {
            let original = pb::Spec {
                entity: entity as i32,
                load_mode: mode,
                ..Default::default()
            };
            let decoded = pb::Spec::decode(original.encode_to_vec().as_slice()).unwrap();
            assert_eq!(decoded.load_mode, mode);
            assert!(decoded.remote_config_metadata.is_none());
            assert_eq!(
                DynamicConfigLoadMode::from_protobuf_spec(&decoded),
                if entity == pb::EntityType::EntityDynamicConfig
                    && mode == Some(pb::LoadMode::Lazy as i32)
                {
                    DynamicConfigLoadMode::Lazy
                } else {
                    DynamicConfigLoadMode::Eager
                }
            );
        }
    }
}
