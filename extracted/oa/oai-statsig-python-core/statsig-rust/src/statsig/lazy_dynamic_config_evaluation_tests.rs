use super::*;
use crate::{SpecsSource, SpecsUpdate, networking::ResponseData};
use serde_json::{Value, json};

fn inline_config(answer: &str) -> Value {
    json!({
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": true,
        "salt": "salt", "idType": "userID", "version": 1, "checksum": "1",
        "defaultValue": {"answer": answer}, "rules": []
    })
}

fn parent_config() -> Value {
    let mut parent = inline_config("parent-default");
    parent["rules"] = json!([{
        "name": "delegate", "id": "delegate-rule", "salt": "delegate",
        "passPercentage": 100, "conditions": [], "idType": "userID",
        "configDelegate": "selected",
        "returnValue": {"answer": "rule-fallback"}
    }]);
    parent
}

fn pending_config(sha: &str, byte_length: usize) -> Value {
    let mut config = inline_config("unused");
    config["loadMode"] = json!("lazy");
    config["defaultValue"] = json!({"value": format!("/v1/dynamic_config_value/{sha}")});
    config["remoteConfigMetadata"] = json!({
        "sha256": sha, "byteLength": byte_length,
        "contentType": "application/json", "compression": "none"
    });
    config
}

fn specs(configs: Value, time: u64) -> Value {
    json!({
        "dynamic_configs": configs, "feature_gates": {}, "layer_configs": {},
        "condition_map": {}, "experiment_to_layer": {}, "has_updates": true,
        "time": time, "checksum": format!("snapshot-{time}"),
        "company_id": "lazy-probe-tests", "response_format": "dcs-v2"
    })
}

fn publish(sdk: &Statsig, body: Value) {
    sdk.spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&body).unwrap()),
            source: SpecsSource::Bootstrap,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();
}

fn options() -> StatsigOptions {
    StatsigOptions {
        enable_lazy_load_dc_to_lazy_load: Some(true),
        disable_all_logging: Some(true),
        disable_disk_access: Some(true),
        disable_remote_telemetry: Some(true),
        disable_country_lookup: Some(true),
        ..Default::default()
    }
}

#[tokio::test]
async fn removed_resolved_delegate_cannot_become_a_loggable_parent_fallback() {
    let sdk = Statsig::new("secret-probe-tests", Some(Arc::new(options())));
    let user = StatsigUser::with_user_id("probe");
    let internal = sdk.internalize_user(&user);
    publish(
        &sdk,
        specs(
            json!({
                "parent": parent_config(),
                "selected": pending_config(&"a".repeat(64), 1)
            }),
            1,
        ),
    );
    let (_, pending) = sdk
        .evaluate_lazy_dynamic_config_attempt(
            &internal,
            "parent",
            false,
            true,
            &mut DynamicConfigEvaluationState::new(
                sdk.options.lazy_dynamic_configs_enabled(),
                sdk.lazy_id_list_load_timeout,
            ),
        )
        .await;
    assert_eq!(
        pending.as_ref().map(InternedString::as_str),
        Some("selected")
    );
    let remembered = [InternedString::from_str_ref("parent"), pending.unwrap()];

    // Install the ready payload to model completed hydration; network behavior is
    // covered separately. Removal then occurs strictly before the next probe.
    publish(
        &sdk,
        specs(
            json!({"parent": parent_config(), "selected": inline_config("ready")}),
            2,
        ),
    );
    let (ready, pending) = sdk
        .evaluate_lazy_dynamic_config_attempt(
            &internal,
            "parent",
            false,
            true,
            &mut DynamicConfigEvaluationState {
                required_targets: remembered.to_vec(),
                ..DynamicConfigEvaluationState::new(
                    sdk.options.lazy_dynamic_configs_enabled(),
                    sdk.lazy_id_list_load_timeout,
                )
            },
        )
        .await;
    assert!(pending.is_none());
    assert_eq!(
        Statsig::dynamic_config_from_outcome("parent", ready).value["answer"],
        "ready"
    );
    publish(&sdk, specs(json!({"parent": parent_config()}), 3));

    let (guarded, pending) = sdk
        .evaluate_lazy_dynamic_config_attempt(
            &internal,
            "parent",
            false,
            true,
            &mut DynamicConfigEvaluationState {
                required_targets: remembered.to_vec(),
                ..DynamicConfigEvaluationState::new(
                    sdk.options.lazy_dynamic_configs_enabled(),
                    sdk.lazy_id_list_load_timeout,
                )
            },
        )
        .await;
    assert!(pending.is_none());
    assert!(guarded.details.is_blob_unavailable());
    assert!(guarded.evaluation.is_none());
    let (fresh, pending) = sdk
        .evaluate_lazy_dynamic_config_attempt(
            &internal,
            "parent",
            false,
            true,
            &mut DynamicConfigEvaluationState::new(
                sdk.options.lazy_dynamic_configs_enabled(),
                sdk.lazy_id_list_load_timeout,
            ),
        )
        .await;
    assert!(pending.is_none());
    assert_eq!(
        Statsig::dynamic_config_from_outcome("parent", fresh).value["answer"],
        "rule-fallback"
    );
}

#[tokio::test]
async fn removing_the_requested_parent_is_guarded_even_when_the_last_target_survives() {
    let sdk = Statsig::new("secret-probe-tests", Some(Arc::new(options())));
    let user = StatsigUser::with_user_id("probe");
    let internal = sdk.internalize_user(&user);
    publish(&sdk, specs(json!({"selected": inline_config("ready")}), 2));
    let remembered = [
        InternedString::from_str_ref("parent"),
        InternedString::from_str_ref("selected"),
    ];
    let (guarded, pending) = sdk
        .evaluate_lazy_dynamic_config_attempt(
            &internal,
            "parent",
            false,
            true,
            &mut DynamicConfigEvaluationState {
                required_targets: remembered.to_vec(),
                ..DynamicConfigEvaluationState::new(
                    sdk.options.lazy_dynamic_configs_enabled(),
                    sdk.lazy_id_list_load_timeout,
                )
            },
        )
        .await;
    assert!(pending.is_none());
    assert!(guarded.details.is_blob_unavailable());
    assert!(guarded.evaluation.is_none());
    let (fresh, pending) = sdk
        .evaluate_lazy_dynamic_config_attempt(
            &internal,
            "parent",
            false,
            true,
            &mut DynamicConfigEvaluationState::new(
                sdk.options.lazy_dynamic_configs_enabled(),
                sdk.lazy_id_list_load_timeout,
            ),
        )
        .await;
    assert!(pending.is_none());
    assert!(!fresh.details.is_blob_unavailable());
    assert!(fresh.details.reason.contains("Unrecognized"));
}

#[tokio::test]
async fn originally_absent_alias_can_resolve_its_selected_lazy_target() {
    use sha2::{Digest, Sha256};
    use wiremock::{
        Mock, MockServer, ResponseTemplate,
        matchers::{method, path},
    };

    let server = MockServer::builder().start().await;
    let body = br#"{"answer":"alias-target"}"#;
    let sha = Sha256::digest(body)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    Mock::given(method("GET"))
        .and(path(format!("/v1/dynamic_config_value/{sha}")))
        .respond_with(
            ResponseTemplate::new(200)
                .insert_header("content-type", "application/json")
                .set_body_bytes(body.to_vec()),
        )
        .expect(1)
        .mount(&server)
        .await;
    let mut options = options();
    options.remote_config_value_source_url = Some(server.uri());
    let sdk = Statsig::new("secret-probe-alias", Some(Arc::new(options)));
    let mut body = specs(json!({"selected": pending_config(&sha, body.len())}), 1);
    body["overrides"] =
        json!({"alias": [{"new_config_name": "selected", "rules": [{"rule_name": "always"}]}]});
    body["override_rules"] = json!({"always": {
        "name": "always", "id": "always", "salt": "always", "passPercentage": 100,
        "returnValue": {}, "conditions": [], "idType": "userID"
    }});
    publish(&sdk, body);
    let user = StatsigUser::with_user_id("probe");
    let internal = sdk.internalize_user(&user);
    let (_, pending) = sdk
        .evaluate_lazy_dynamic_config_attempt(
            &internal,
            "alias",
            false,
            true,
            &mut DynamicConfigEvaluationState::new(
                sdk.options.lazy_dynamic_configs_enabled(),
                sdk.lazy_id_list_load_timeout,
            ),
        )
        .await;
    assert_eq!(
        pending.as_ref().map(InternedString::as_str),
        Some("selected")
    );
    let outcome = sdk
        .resolve_dynamic_config_evaluation(&internal, "alias", false, true, &mut None)
        .await;
    assert!(!outcome.details.is_blob_unavailable());
    assert_eq!(
        Statsig::dynamic_config_from_outcome("alias", outcome).value["answer"],
        "alias-target"
    );
    sdk.shutdown().await.unwrap();
}

#[test]
fn sync_hydration_retains_intermediate_delegate_dependencies() {
    let sdk = Statsig::new("secret-sync-probe", Some(Arc::new(options())));
    let user = StatsigUser::with_user_id("probe");
    let internal = sdk.internalize_user(&user);
    let mut middle = parent_config();
    middle["rules"][0]["configDelegate"] = json!("leaf");
    publish(
        &sdk,
        specs(
            json!({
                "parent": parent_config(), "selected": middle,
                "leaf": pending_config(&"a".repeat(64), 1)
            }),
            1,
        ),
    );
    let mut state = DynamicConfigEvaluationState::new(
        sdk.options.lazy_dynamic_configs_enabled(),
        sdk.lazy_id_list_load_timeout,
    );
    let (_, pending) =
        sdk.evaluate_lazy_dynamic_config_sync_attempt(&internal, "parent", false, true, &mut state);
    assert_eq!(pending.as_ref().map(InternedString::as_str), Some("leaf"));

    publish(
        &sdk,
        specs(
            json!({"parent": parent_config(), "leaf": inline_config("ready")}),
            2,
        ),
    );
    let (outcome, pending) =
        sdk.evaluate_lazy_dynamic_config_sync_attempt(&internal, "parent", false, true, &mut state);
    assert!(pending.is_none());
    assert!(outcome.details.is_blob_unavailable());
    assert!(outcome.evaluation.is_none());
}
