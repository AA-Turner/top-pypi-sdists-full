use serde_json::{Value, json};
use std::{collections::HashMap, sync::Arc};

use crate::{
    OverrideAdapter, StatsigLocalOverrideAdapter, StatsigUser,
    evaluation::{
        compiled::ResolvedSpecCache,
        evaluator::{Evaluator, SpecType},
        evaluator_context::{EvaluatorContext, IdListResolution, MissingIdList},
        evaluator_result::EvaluatorResult,
    },
    hashing::HashUtil,
    specs_response::spec_types::SpecsResponseFull,
    user::{
        StatsigUserInternal,
        fast_statsig_user::{FastStatsigUser, FastUserData},
    },
};

// Name every field so adding new observable state requires an explicit parity decision.
fn observe(r: &EvaluatorResult) -> Value {
    let EvaluatorResult {
        name,
        bool_value,
        unsupported,
        blob_unavailable,
        pending_lazy_dynamic_config,
        is_experiment_group,
        is_experiment_active,
        is_in_layer,
        id_type,
        json_value,
        rule_id,
        rule_id_suffix,
        group_name,
        explicit_parameters,
        config_delegate,
        secondary_exposures,
        undelegated_secondary_exposures,
        override_reason,
        version,
        served_version,
        sampling_rate,
        rule_pass_percentage,
        forward_all_exposures,
        override_config_name,
        has_seen_analytical_gates,
        parameter_rule_ids,
        shared_control_experiments,
    } = r;
    json!([
        [
            name,
            bool_value,
            unsupported,
            blob_unavailable,
            pending_lazy_dynamic_config,
            is_experiment_group,
            is_experiment_active,
            is_in_layer,
            id_type,
            json_value,
            rule_id,
            rule_id_suffix,
            group_name,
            explicit_parameters,
            config_delegate
        ],
        [
            secondary_exposures,
            undelegated_secondary_exposures,
            override_reason,
            version,
            served_version,
            sampling_rate,
            rule_pass_percentage,
            forward_all_exposures,
            override_config_name,
            has_seen_analytical_gates,
            parameter_rule_ids,
            shared_control_experiments
        ]
    ])
}

fn compare(
    specs: &Arc<SpecsResponseFull>,
    plan: &ResolvedSpecCache,
    user: &StatsigUserInternal,
    name: &str,
    kind: SpecType,
    adapter: Option<&Arc<dyn OverrideAdapter>>,
    manual: bool,
) -> Value {
    let lists = HashMap::new();
    let hashing = HashUtil::new();
    let run = |enable: bool, skip: bool| {
        let mut ctx = EvaluatorContext::new(
            user,
            specs,
            IdListResolution::MapLookup(&lists),
            &hashing,
            specs.app_id.as_ref(),
            adapter,
            false,
            true,
        );
        ctx.manual_layer_exposure_only = manual;
        if matches!(kind, SpecType::Gate | SpecType::DynamicConfig) {
            ctx.missing_id_list = MissingIdList::UseSpecDefault;
        }
        ctx.compiled = enable.then_some(plan);
        ctx.skip_pure_failed_rule_conditions = skip;
        let recognition = Evaluator::evaluate(&mut ctx, name, &kind);
        let nested: Vec<_> = ctx
            .nested_experiment_exposures
            .iter()
            .map(|x| json!([x.experiment_name, x.recognized, observe(&x.result)]))
            .collect();
        json!({"result":observe(&ctx.result),"recognition":format!("{recognition:?}"),"nested":nested,
               "depth":ctx.nested_count,"memo":ctx.nested_gate_memo.len(),"sampling":ctx.sampling_metadata_revision,
               "missing":ctx.missing_id_list as u8})
    };
    let baseline = run(false, false);
    assert_eq!(baseline, run(true, false), "{kind:?} {name}");
    assert_eq!(
        run(false, true),
        run(true, true),
        "skip pure {kind:?} {name}"
    );
    baseline
}

fn graph(version: u64) -> Arc<SpecsResponseFull> {
    let gate = |id: &str, conds: &[&str]| {
        json!({"type":"feature_gate","entity":"feature_gate","idType":"userID","salt":id,
        "enabled":true,"version":version,"defaultValue":false,"rules":[{"name":"r","id":id,
        "conditions":conds,"returnValue":true,"idType":"userID","passPercentage":100,"samplingRate":3}]})
    };
    let mut leaf = gate("leaf", &["country"]);
    leaf["rules"][0]["passPercentage"] = json!(if version == 1 { 50 } else { 100 });
    let mut exp = gate("exp", &["x", "y"]);
    exp["entity"] = json!("experiment");
    exp["type"] = json!("dynamic_config");
    exp["defaultValue"] = json!({"limit":0});
    exp["rules"][0]["returnValue"] = json!({"limit":5});
    exp["rules"][0]["isExperimentGroup"] = json!(true);
    exp["rules"][0]["groupName"] = json!("treatment");
    exp["explicitParameters"] = json!(["limit"]);
    let mut layer = gate("layer", &["x", "time"]);
    layer["type"] = json!("layer");
    layer["entity"] = json!("layer");
    layer["useNewLayerEval"] = json!(true);
    layer["rules"][0]["configDelegate"] = json!("exp");
    layer["defaultValue"] = json!({"a":true,"limit":1});
    let mut conditions = json!({
        "country":{"type":"user_field","field":"country","operator":"any","targetValue":["US","GB"],"idType":"userID"},
        "time":{"type":"current_time","operator":"after","targetValue":1000,"idType":"userID"},
        "list":{"type":"unit_id","operator":"in_segment_list","targetValue":"absent","idType":"userID"},
        "never":{"type":"user_field","field":"country","operator":"eq","targetValue":"never","idType":"userID"},
        "group":{"type":"experiment_group","field":"exp","operator":"any","targetValue":["treatment"],"idType":"userID"},
        "unknown":{"type":"not_supported","idType":"userID"}
    });
    for (id, op, target) in [
        ("x", "pass_gate", "x"),
        ("y", "pass_gate", "y"),
        ("z", "pass_gate", "leaf"),
        ("nz", "fail_gate", "leaf"),
        ("missing", "fail_gate", "absent"),
    ] {
        conditions[id] = json!({"type":op,"targetValue":target,"idType":"userID"});
    }
    Arc::new(serde_json::from_value(json!({"time":version,"has_updates":true,"condition_map":conditions,
        "feature_gates":{"leaf":leaf,"x":gate("x",&["z"]),"y":gate("y",&["nz"]),
            "root":gate("root",&["never","country","x","y","z","never","country"]),
            "partial":gate("partial",&["x","list","y"]),"unknown":gate("unknown",&["never","unknown"]),
            "absent":gate("absent",&["missing_condition_id"]),"group":gate("group",&["group","x"])},
        "dynamic_configs":{"exp":exp},"layer_configs":{"layer":layer},"experiment_to_layer":{}})).unwrap())
}

#[test]
#[serial_test::serial]
fn compiled_diamond_preserves_order_metadata_and_live_overrides() {
    let snapshot = graph(1);
    let plan = ResolvedSpecCache::for_snapshot(&snapshot);
    let adapter: Arc<dyn OverrideAdapter> = Arc::new(StatsigLocalOverrideAdapter::new());
    let mut state = 784311u64;
    for i in 0..192 {
        state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
        let mut data = json!({"country":(["US","GB","fr",""][state as usize%4]),
            "customIDs":{"stableID":format!("anon-{i}")}});
        if i % 5 != 0 {
            data["userID"] = json!(format!("u{state}"));
        }
        let fast = FastStatsigUser::new(serde_json::from_value::<FastUserData>(data).unwrap());
        let user = StatsigUserInternal::from_fast_user(&fast, None);
        if i % 3 == 0 {
            adapter.override_gate("leaf", i % 2 == 0, None);
        } else {
            adapter.remove_gate_override("leaf", None);
        }
        for name in ["root", "partial", "unknown", "absent", "undefined", "group"] {
            let observed = compare(
                &snapshot,
                &plan,
                &user,
                name,
                SpecType::Gate,
                Some(&adapter),
                false,
            );
            if name == "root" {
                let names: Vec<_> = observed["result"][1][0]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|x| x["gate"].as_str().unwrap())
                    .collect();
                assert_eq!(names, ["leaf", "x", "leaf", "y", "leaf"]);
            }
        }
        for (name, kind) in [
            ("exp", SpecType::DynamicConfig),
            ("exp", SpecType::Experiment),
            ("layer", SpecType::Layer),
        ] {
            compare(&snapshot, &plan, &user, name, kind, None, false);
        }
        compare(
            &snapshot,
            &plan,
            &user,
            "layer",
            SpecType::Layer,
            None,
            true,
        );
    }
}

#[test]
#[serial_test::serial]
fn published_plan_pins_its_snapshot_across_concurrent_updates() {
    let old = graph(1);
    let plan = ResolvedSpecCache::for_snapshot(&old);
    let later = graph(2);
    let new_plan = ResolvedSpecCache::for_snapshot(&later);
    let weak = Arc::downgrade(&old);
    std::thread::scope(|scope| {
        for n in 0..8 {
            let (specs, compiled) = if n % 2 == 0 {
                (&old, &plan)
            } else {
                (&later, &new_plan)
            };
            scope.spawn(move || {
                for i in 0..64 {
                    let user = StatsigUser::with_user_id(format!("thread-{n}-{i}"));
                    let result = compare(
                        specs,
                        compiled,
                        &StatsigUserInternal::new(&user, None),
                        "root",
                        SpecType::Gate,
                        None,
                        false,
                    );
                    assert_eq!(result["result"][1][3], specs.time);
                }
            });
        }
    });
    drop(old);
    assert!(weak.upgrade().is_some());
    drop(plan);
    assert!(weak.upgrade().is_none());
}

#[test]
#[serial_test::serial]
fn saturated_probe_chain_falls_back_without_crossing_namespaces() {
    use crate::interned_string::InternedString;
    let mut snapshot = graph(2);
    let data = Arc::get_mut(&mut snapshot).unwrap();
    let gate = data
        .feature_gates
        .get(&InternedString::from_str_ref("leaf"))
        .unwrap()
        .clone();
    let config = data
        .dynamic_configs
        .get(&InternedString::from_str_ref("exp"))
        .unwrap()
        .clone();
    let mut names = Vec::new();
    let seed = InternedString::from_str_ref("cold");
    let mask = super::super::compiled::SLOTS - 1;
    let probes = super::super::compiled::PROBES;
    for i in 0..500_000 {
        let n = InternedString::from_string_uninterned(format!("collision-{i}"));
        if (n.hash as usize & mask) == (seed.hash as usize & mask) {
            data.feature_gates.0.insert(n.clone(), gate.clone());
            names.push(n);
            if names.len() > probes {
                break;
            }
        }
    }
    assert_eq!(names.len(), probes + 1);
    data.dynamic_configs.0.insert(names[0].clone(), config);
    let plan = ResolvedSpecCache::for_snapshot(&snapshot);
    assert_eq!(plan.population(), 0);
    for i in 0..32 {
        let name = InternedString::from_string_uninterned(format!("absent-{i}"));
        assert!(plan.find(&name, SpecType::Gate).is_none());
    }
    assert_eq!(plan.population(), 0);
    assert!(plan.find(&names[0], SpecType::Gate).is_some());
    let exp = plan.find(&names[0], SpecType::Experiment).unwrap();
    assert!(std::ptr::eq(
        exp,
        plan.find(&names[0], SpecType::DynamicConfig).unwrap()
    ));
    assert!(plan.find(&names[0], SpecType::Layer).is_none());
    for name in &names[1..probes - 1] {
        assert!(plan.find(name, SpecType::Gate).is_some());
    }
    assert_eq!(plan.population(), probes);
    let user = StatsigUser::with_user_id("test".to_owned());
    let input = StatsigUserInternal::new(&user, None);
    for name in &names[probes - 1..] {
        assert!(plan.find(name, SpecType::Gate).is_none());
        compare(
            &snapshot,
            &plan,
            &input,
            name.as_str(),
            SpecType::Gate,
            None,
            false,
        );
    }
    assert_eq!(plan.population(), probes);
    assert!(std::ptr::eq(
        exp,
        plan.find(&names[0], SpecType::Experiment).unwrap()
    ));
    assert_eq!(plan.bindings(), probes);
}

#[test]
#[serial_test::serial]
fn concurrent_cold_lookups_bind_once_and_never_cache_a_user() {
    use crate::interned_string::InternedString;
    let snapshot = graph(2);
    let plan = ResolvedSpecCache::for_snapshot(&snapshot);
    let barrier = std::sync::Barrier::new(8);
    let name = InternedString::from_str_ref("root");
    std::thread::scope(|scope| {
        let handles: Vec<_> = (0..8)
            .map(|_| {
                scope.spawn(|| {
                    barrier.wait();
                    std::ptr::from_ref(plan.find(&name, SpecType::Gate).unwrap()) as usize
                })
            })
            .collect();
        let ids: Vec<_> = handles.into_iter().map(|t| t.join().unwrap()).collect();
        assert!(ids.iter().all(|id| *id == ids[0]));
    });
    assert_eq!(plan.population(), 1);
    assert_eq!(plan.bindings(), 1);
    for (country, expected) in [("US", true), ("FR", false), ("GB", true)] {
        let fast = FastStatsigUser::new(
            serde_json::from_value::<FastUserData>(json!({"userID":"same-id","country":country}))
                .unwrap(),
        );
        let user = StatsigUserInternal::from_fast_user(&fast, None);
        let result = compare(&snapshot, &plan, &user, "leaf", SpecType::Gate, None, false);
        assert_eq!(result["result"][0][1], expected);
    }
}
