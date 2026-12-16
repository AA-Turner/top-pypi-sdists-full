use std::collections::HashMap;

use serde_json::json;

use crate::{
    StatsigUser,
    evaluation::{
        evaluator::{Evaluator, Recognition, SpecType},
        evaluator_context::{EvaluatorContext, IdListResolution},
    },
    hashing::HashUtil,
    id_lists_adapter::{IdList, IdListMetadata, IdListUpdate},
    specs_response::spec_types::SpecsResponseFull,
    user::StatsigUserInternal,
};

#[test]
fn id_list_conditions_use_the_same_eight_byte_hash_in_both_resolvers() {
    // Independently computed SHA-256/base64 prefixes, including Unicode and NUL.
    for (user_id, expected) in [
        ("", "47DEQpj8"),
        ("alice", "K9gGyX8O"),
        ("用户🙂\0", "++a+4K87"),
        ("é", "SplVfkAz"),
    ] {
        let public_user = StatsigUser::with_user_id(user_id);
        let user = StatsigUserInternal::new(&public_user, None);
        let hashing = HashUtil::new();
        for (operator, negate) in [("in_segment_list", false), ("not_in_segment_list", true)] {
            let specs: SpecsResponseFull = serde_json::from_value(json!({
                "feature_gates": {"membership": {
                    "name": "membership", "type": "feature_gate", "salt": "fixture",
                    "enabled": true, "defaultValue": false, "entity": "feature_gate",
                    "idType": "userID", "rules": [{
                        "name": "member", "id": "member", "passPercentage": 100,
                        "returnValue": true, "idType": "userID", "conditions": ["member"]
                    }]
                }},
                "condition_map": {"member": {
                    "type": "unit_id", "operator": operator, "targetValue": "members",
                    "idType": "userID", "additionalValues": {}
                }},
                "dynamic_configs": {}, "layer_configs": {}, "experiment_to_layer": {},
                "has_updates": true, "time": 1
            }))
            .unwrap();
            for present in [false, true] {
                let metadata = IdListMetadata {
                    name: "members".into(),
                    url: "https://example.com/members".into(),
                    file_id: Some("fixture".into()),
                    size: 0,
                    creation_time: 1,
                };
                let mut list = IdList::new(metadata.clone());
                let mut body = format!("+{}\n+{expected}-suffix\n", &expected[..7]);
                if present {
                    body.push_str(&format!("+{expected}\n"));
                }
                list.apply_update(IdListUpdate {
                    raw_changeset: Some(body),
                    new_metadata: metadata,
                });
                let lists = HashMap::from([("members".into(), list)]);
                let callback = |name: &str, lookup: &str| {
                    assert_eq!(name, "members");
                    assert_eq!(lookup, expected);
                    present
                };
                for resolver in [
                    IdListResolution::MapLookup(&lists),
                    IdListResolution::Callback(&callback),
                ] {
                    let mut context = EvaluatorContext::new(
                        &user, &specs, resolver, &hashing, None, None, false, false,
                    );
                    assert_eq!(
                        Evaluator::evaluate(&mut context, "membership", &SpecType::Gate).unwrap(),
                        Recognition::Recognized
                    );
                    assert_eq!(
                        context.result.bool_value,
                        present != negate,
                        "user={user_id:?}, operator={operator}"
                    );
                }
            }
        }
    }
}

#[test]
fn unavailable_remote_membership_blocks_only_a_potential_match() {
    let rule = |name: &str, conditions: &[&str]| {
        json!({
            "name": name, "id": name, "passPercentage": 100,
            "returnValue": true, "idType": "userID", "conditions": conditions
        })
    };
    let gate = |conditions: &[&str]| {
        json!({
            "type": "feature_gate", "entity": "feature_gate", "salt": "s",
            "enabled": true, "defaultValue": false, "idType": "userID",
            "rules": [rule("first", conditions), rule("fallback", &["public"])]
        })
    };
    let mut layer = gate(&["public"]);
    layer["useNewLayerEval"] = json!(true);
    layer["rules"][0]["returnValue"] = json!({"value": 42});
    layer["rules"][1]["configDelegate"] = json!("experiment");
    let mut delegate = rule("delegate", &["not_member"]);
    delegate["configDelegate"] = json!("experiment");
    let mut shared_control = rule("shared_control", &["not_member"]);
    shared_control["sharedControlExperiments"] = json!([]);
    // "s.ramp.alice" hashes to bucket 7190, outside the 25% rollout.
    let mut ramp = rule("ramp", &["not_member"]);
    ramp["passPercentage"] = json!(25);
    layer["rules"]
        .as_array_mut()
        .unwrap()
        .extend([delegate, shared_control, ramp.clone()]);
    let specs: SpecsResponseFull = serde_json::from_value(json!({
        "overrides": {"local_first": [{"new_config_name": "always", "rules": [
            {"rule_name": "ramp"}, {"rule_name": "unsupported_first"}, {"rule_name": "unsupported_last"}
        ]}]},
        "override_rules": {
            "ramp": ramp,
            "unsupported_first": rule("first", &["public", "unsupported", "not_member"]),
            "unsupported_last": rule("last", &["not_member", "public", "unsupported"])
        },
        "feature_gates": {
            "excluded": gate(&["not_member", "public"]), "nested": gate(&["fail_excluded"]),
            "always": gate(&["public"]),
            "local_first": gate(&["fail_always", "not_member"]),
            "remote_first": gate(&["not_member", "fail_always"])
        },
        "condition_map": {
            "not_member": {"type": "unit_id", "operator": "not_in_segment_list", "targetValue": "members", "idType": "userID"},
            "fail_excluded": {"type": "fail_gate", "targetValue": "excluded", "idType": "userID"},
            "fail_always": {"type": "fail_gate", "targetValue": "always", "idType": "userID"},
            "unsupported": {"type": "multi_pass_gate", "idType": "userID"},
            "public": {"type": "public", "idType": "userID"}
        },
        "dynamic_configs": {"experiment": gate(&["not_member"])}, "layer_configs": {"layer": layer}, "experiment_to_layer": {},
        "has_updates": true, "time": 1
    })).unwrap();
    let sdk = crate::Statsig::new(
        "secret-test",
        Some(std::sync::Arc::new(crate::StatsigOptions {
            experimental_flags: Some(["remote_id_lists".into()].into()),
            ..Default::default()
        })),
    );
    sdk.set_test_id_list_mode("members", "remote");
    let lists = HashMap::new();
    let public_user = StatsigUser::with_user_id("alice");
    let user = StatsigUserInternal::new(&public_user, None);
    let hashing = HashUtil::new();
    let resolver = IdListResolution::MapLookup(&lists);
    let mut ctx = EvaluatorContext::new(&user, &specs, resolver, &hashing, None, None, false, true);
    ctx.remote_id_lists = sdk.remote_id_list_session(None);
    for gate in ["excluded", "nested"] {
        ctx.reset_result();
        Evaluator::evaluate(&mut ctx, gate, &SpecType::Gate).unwrap();
        assert!(ctx.result.blob_unavailable, "{gate}");
        assert!(!ctx.result.bool_value, "{gate}");
        assert!(ctx.result.rule_id.is_none(), "{gate}");
    }
    for gate in ["local_first", "remote_first"] {
        ctx.reset_result();
        Evaluator::evaluate(&mut ctx, gate, &SpecType::Gate).unwrap();
        assert!(!ctx.result.blob_unavailable, "{gate}");
        assert_eq!(ctx.result.rule_id.as_ref().unwrap().as_str(), "fallback");
        assert_eq!(ctx.result.secondary_exposures[0].gate.as_str(), "always");
    }
    ctx.reset_result();
    Evaluator::evaluate(&mut ctx, "layer", &SpecType::Layer).unwrap();
    assert!(!ctx.result.unsupported && !ctx.result.blob_unavailable);
    assert_eq!(
        ctx.result.json_value.as_ref().unwrap().get_json().unwrap()["value"],
        42
    );
}
