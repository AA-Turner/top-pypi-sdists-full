use super::*;
use crate::{
    StatsigUser,
    evaluation::{
        dynamic_returnable::DynamicReturnableValue,
        evaluation_data::SpecView,
        evaluator::{Evaluator, SpecType},
        evaluator_context::{EvaluatorContext, IdListResolution},
        evaluator_value::EvaluatorValueInner,
    },
    hashing::HashUtil,
    specs_response::parse_options::SpecsResponseParseOptions,
    user::StatsigUserInternal,
};
use rkyv::rancor::Error;
use serde_json::{Value, json};

fn archive(specs: &SpecsResponseFull) -> &'static ArchivedMmapDataV3 {
    let graph = MmapDataV3::from_specs(specs, &Default::default()).unwrap();
    let bytes = Box::leak(Box::new(rkyv::to_bytes::<Error>(&graph).unwrap()));
    rkyv::access::<ArchivedMmapDataV3, Error>(bytes.as_slice()).unwrap()
}

fn round_trip(s: &SpecsResponseFull) -> (SpecsResponseFull, SpecsFieldChecksums) {
    let (response, checksums, _) = archive(s).materialize().unwrap();
    (response, checksums)
}

#[test]
fn shared_control_layers_skip_rejected_rules_and_keep_empty_experiment_lists() {
    let user = StatsigUser::with_user_id("member");
    let user = StatsigUserInternal::new(&user, None);
    let lists = HashMap::new();
    let hashing = HashUtil::new();
    for new_layer_eval in [false, true] {
        let owned: SpecsResponseFull = serde_json::from_value(json!({
            "time": 1, "has_updates": true, "feature_gates": {}, "dynamic_configs": {},
            "experiment_to_layer": {}, "condition_map": {}, "layer_configs": {"layer": {
                "type": "layer", "entity": "layer", "idType": "userID", "salt": "s",
                "enabled": true, "useNewLayerEval": new_layer_eval, "defaultValue": {},
                "rules": [
                    {"name": "rejected", "id": "rejected", "conditions": [], "idType": "userID",
                     "passPercentage": 0, "returnValue": {}, "sharedControlExperiments": [
                         {"name": "experiment", "controlGroupID": "control"}]},
                    {"name": "empty", "id": "empty", "conditions": [], "idType": "userID",
                     "passPercentage": 100, "returnValue": {}, "sharedControlExperiments": []}
                ]
            }}
        }))
        .unwrap();
        let (mapped, _) = round_trip(&owned);
        for specs in [&owned, &mapped] {
            let mut ctx = EvaluatorContext::new(
                &user,
                specs,
                IdListResolution::MapLookup(&lists),
                &hashing,
                None,
                None,
                false,
                false,
            );
            Evaluator::evaluate(&mut ctx, "layer", &SpecType::Layer).unwrap();
            assert_eq!(ctx.result.rule_id.as_deref(), Some("empty"));
            assert_eq!(
                ctx.result.shared_control_experiments.as_deref(),
                Some([].as_slice())
            );
        }
    }
}

#[test]
fn archive_preserves_megalayer_parameter_sources() {
    let layer = json!({
        "type": "dynamic_config", "entity": "layer", "idType": "ads_segment_id",
        "salt": "s", "defaultValue": {}, "enabled": true, "rules": [],
    });
    let specs = SpecsResponseFull::deserialize_json_with_options(
        &serde_json::to_vec(&json!({
            "time": 1, "has_updates": true, "feature_gates": {}, "dynamic_configs": {},
            "layer_configs": {"megalayer": layer, "auction": layer, "scoring": layer},
            "experiment_to_layer": {}, "condition_map": {},
        }))
        .unwrap(),
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap();
    let mut graph = MmapDataV3::from_specs(&specs, &Default::default()).unwrap();
    let sources: [(&str, &[&str]); 2] = [
        ("auction", &["auction_preset_id", "auction_tuning"]),
        ("scoring", &["pctr_preset_id"]),
    ];
    let direct_string = |s: &str| spec::DirectString::from(&InternedString::from_str_ref(s));
    graph
        .layer_configs
        .get_mut("megalayer")
        .unwrap()
        .parameter_sources = Some(
        sources
            .iter()
            .map(|&(layer, names)| spec::DirectLayerParameterSource {
                layer_name: direct_string(layer),
                parameter_names: names.iter().map(|&name| direct_string(name)).collect(),
            })
            .collect(),
    );

    let bytes = rkyv::to_bytes::<Error>(&graph).unwrap();
    let archived = rkyv::access::<ArchivedMmapDataV3, Error>(bytes.as_slice()).unwrap();
    let routes = archived
        .layer_configs
        .get("megalayer")
        .unwrap()
        .parameter_sources
        .as_ref()
        .unwrap();
    assert_eq!(routes.len(), sources.len());
    for (route, (layer, names)) in routes.iter().zip(sources) {
        assert_eq!(route.layer_name.as_str(), layer);
        assert_eq!(
            route
                .parameter_names
                .iter()
                .map(|name| name.as_str())
                .collect::<Vec<_>>(),
            names,
        );
    }
    assert!(
        archived
            .layer_configs
            .get("auction")
            .unwrap()
            .parameter_sources
            .is_none()
    );
}

#[test]
fn full_fixture_preserves_evaluator_state_and_checksums() {
    let source = SpecsResponseFull::deserialize_json_with_options(
        include_bytes!("../../../tests/data/eval_proj_dcs.json"),
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap();
    let (attached, sums) = round_trip(&source);
    assert_eq!(sums, SpecsFieldChecksums::from_specs(&source));
    assert_eq!(sums, SpecsFieldChecksums::from_specs(&attached));
    assert_eq!(attached, source);
    assert!(
        attached
            .condition_map
            .values()
            .filter_map(|c| c.target_value.as_ref())
            .all(|v| matches!(&v.inner, EvaluatorValueInner::Direct(_)))
    );
    for specs in [
        &attached.feature_gates,
        &attached.dynamic_configs,
        &attached.layer_configs,
    ] {
        assert!(
            specs
                .iter()
                .all(|(_, spec)| matches!(spec.view(), SpecView::Direct(..)))
        );
    }
    assert!(attached.dynamic_configs.iter().any(|(_, s)| matches!(
        s.view().default_value().to_owned().value,
        DynamicReturnableValue::JsonArchived(_)
    )));
}

fn project(text: &str) -> SpecsResponseFull {
    let mut v = json!({
        "time": 100, "has_updates": true, "feature_gates": {}, "layer_configs": {},
        "experiment_to_layer": {}
    });
    // Deliberately reuse names, times, and entity checksums across projects.
    v["dynamic_configs"] = json!({"shared": {
        "type": "dynamic_config", "entity": "dynamic_config", "idType": "userID",
        "salt": "s", "defaultValue": {"payload": text}, "enabled": true, "rules": [],
        "checksum": "44", "sessionUpdateMode": "live", "servedVersion": 17
    }});
    let precise =
        serde_json::from_str::<Value>("1400000000000000000000000000000000000.0000000000000000001")
            .unwrap();
    v["param_stores"] = json!({"shared": {
        "parameters": {"precise": {"ref_type": "static", "param_type": "number", "value": precise}},
        "version": 2
    }});
    v["condition_map"] = json!({
        "case":{"type":"user_field","operator":"any_case_sensitive","targetValue":["Apple","apple",""],"idType":"userID"},
        "regex":{"type":"user_field","operator":"str_matches","targetValue":"(?i)^abc$","idType":"userID"},
    });
    SpecsResponseFull::deserialize_json_with_options(
        &serde_json::to_vec(&v).unwrap(),
        SpecsResponseParseOptions::preserving_session_update_mode(),
    )
    .unwrap()
}

#[test]
fn project_local_refs_preserve_mode_exact_keys_regex_and_optional_checksum() {
    let a = project("first");
    let b = project("second");
    let (ra, _) = round_trip(&a);
    let (rb, _) = round_trip(&b);
    for (r, s, text) in [(&ra, &a, "first"), (&rb, &b, "second")] {
        let key = InternedString::from_str_ref("shared");
        let entity = r.dynamic_configs.get(&key).unwrap();
        assert_eq!(entity.session_update_mode(), Some("live"));
        assert_eq!(entity.view().served_version(), Some(17));
        assert_eq!(entity.as_spec_ref().served_version, Some(17));
        assert_eq!(
            entity.view().default_value().json_value().unwrap()["payload"],
            text
        );
        assert_eq!(r.checksum, None);
        assert_eq!(r.param_stores, s.param_stores);
        let targets = r.condition_map[&InternedString::from_str_ref("case")]
            .target_value
            .as_ref()
            .unwrap()
            .as_value_ref();
        for spelling in ["Apple", "apple", ""] {
            assert!(targets.array_contains_exact_string(spelling, None))
        }
        assert!(!targets.array_contains_exact_string("APPLE", None));
        let regex = r.condition_map[&InternedString::from_str_ref("regex")]
            .target_value
            .as_ref()
            .unwrap()
            .as_value_ref()
            .regex_value()
            .unwrap();
        assert!(regex.is_match("AbC").unwrap());
    }
}

#[test]
fn archived_cron_window_preserves_its_schedule() {
    let key = InternedString::from_str_ref("window");
    let condition = serde_json::from_value(json!({
        "type": "current_time", "operator": "in_cron_window",
        "targetValue": "* * * * *|15", "idType": "userID"
    }))
    .unwrap();
    let mut source = SpecsResponseFull {
        time: 1,
        has_updates: true,
        ..Default::default()
    };
    source.condition_map.insert(key.clone(), condition);
    let archive = archive(&source);
    let (enabled, _, _) = archive.materialize().unwrap();
    let window = enabled.condition_map[&key]
        .compiled_cron_window
        .as_ref()
        .unwrap();
    assert!(window.is_active_at_millis(0));
    assert!(!window.is_active_at_millis(15_000));
}

#[test]
fn archive_rejects_incompatible_schema_even_when_structurally_valid() {
    let specs = SpecsResponseFull {
        time: 1,
        has_updates: true,
        ..SpecsResponseFull::default()
    };
    let mut graph = MmapDataV3::from_specs(&specs, &Default::default()).unwrap();
    let valid = |graph: &MmapDataV3| {
        let bytes = rkyv::to_bytes::<Error>(graph).unwrap();
        rkyv::access::<ArchivedMmapDataV3, Error>(&bytes)
            .unwrap()
            .valid_main(false)
    };
    assert!(valid(&graph));
    graph.format_version += 1;
    assert!(!valid(&graph));
}
