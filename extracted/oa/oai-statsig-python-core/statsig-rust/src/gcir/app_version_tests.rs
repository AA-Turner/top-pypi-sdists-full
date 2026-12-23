use crate::{
    ClientInitResponseOptions, HashAlgorithm, StatsigUser,
    scoped_snapshot_registry::EvaluationEngine,
    snapshot_evaluation_session::SnapshotInitializeMode,
};
use serde_json::json;

#[test]
fn version_filter_only_changes_top_level_snapshot_membership() {
    // The switch is process-wide. Exercise every state without changing the
    // environment of concurrently running tests.
    const CONTROL: &str = "STATSIG_ENABLE_GCIR_VERSION_LIMITS";
    const CHILD: &str = "STATSIG_GCIR_VERSION_TEST_CHILD";
    if std::env::var_os(CHILD).is_none() {
        for value in [
            None,
            Some("false"),
            Some("invalid"),
            Some("true"),
            Some("1"),
        ] {
            let mut child = std::process::Command::new(std::env::current_exe().unwrap());
            child
                .arg("version_filter_only_changes_top_level_snapshot_membership")
                .env(CHILD, "1")
                .env_remove(CONTROL);
            if let Some(value) = value {
                child.env(CONTROL, value);
            }
            assert!(child.status().unwrap().success(), "control: {value:?}");
        }
        return;
    }
    let mut specs: serde_json::Value =
        serde_json::from_slice(include_bytes!("../../tests/data/eval_proj_dcs.json")).unwrap();
    for (section, name) in [
        ("feature_gates", "test_email"),
        ("feature_gates", "test_nested_gate_condition"),
        ("feature_gates", "test_small_pass_gate"),
        ("feature_gates", "test_version_lte"),
        ("dynamic_configs", "test_custom_config"),
        ("dynamic_configs", "test_experiment_no_targeting"),
        ("layer_configs", "layer_with_many_params"),
    ] {
        specs[section][name]["targetAppIDs"] = json!(["android", "ios"]);
    }
    specs["feature_gates"]["test_small_pass_gate"]["sessionUpdateMode"] = json!("live");
    specs["param_stores"]["test_parameter_store"]["targetAppIDs"] = json!(["android"]);
    specs["param_stores"]["test_parameter_store"]["parameters"]["ref"] = json!({
        "ref_type":"gate","param_type":"boolean","gate_name":"test_version_lte",
        "pass_value":true,"fail_value":false
    });
    specs["gcir_config"] = json!({"target_app_max_versions":{"android":{"version_field":"user.appVersion", "bounds":{
        "feature_gates":{"test_email":"1.9","test_nested_gate_condition":"0.bad","test_small_pass_gate":"1.9","test_version_lte":"1.9"},
        "dynamic_configs":{"test_custom_config":"1.9"},
        "experiments":{"test_experiment_no_targeting":"1.9"},
        "layer_configs":{"layer_with_many_params":"1.9"}
    }}}});
    let engine = EvaluationEngine::from_fixture(specs.to_string(), None).unwrap();
    let session = engine.snapshot_evaluation_session(engine.snapshot_evaluation_data());
    let evaluate = |enabled: bool, app: &str, version: &str| {
        let user: StatsigUser = StatsigUser::new(crate::user::user_data::UserData {
            app_version: Some(version.into()),
            ..Default::default()
        });
        let filter = super::app_version::prepare_version_filter(
            &engine.snapshot_evaluation_data().snapshot,
            app,
            |field| {
                assert_eq!(field, "user.appVersion");
                enabled.then(|| version.to_owned())
            },
        );
        let options = ClientInitResponseOptions {
            client_sdk_key: Some("client-test".into()),
            previous_response_hash: Some(String::new()),
            hash_algorithm: Some(HashAlgorithm::None),
            ..filter.map(|(options, _)| options).unwrap_or_default()
        };
        let response = session
            .generate_client_initialize_response(
                &user,
                Some(app),
                &options,
                SnapshotInitializeMode::Full,
            )
            .unwrap()
            .response;
        serde_json::to_value(response).unwrap()
    };
    let full = evaluate(false, "android", "1.10");
    let pruned = evaluate(true, "android", "1.10");
    if !matches!(std::env::var(CONTROL).as_deref(), Ok("1" | "true")) {
        let data = engine.snapshot_evaluation_data();
        let plan = data.gcir_evaluation_plan(&crate::hashing::HashUtil::new());
        assert!(
            plan.feature_gates
                .iter()
                .all(|gate| gate.max_version.is_none())
        );
        assert!(
            super::app_version::prepare_version_filter(&data.snapshot, "android", |_| panic!(
                "disabled"
            ))
            .is_none()
        );
        assert_eq!(full, pruned);
        return;
    }
    for (section, name) in [
        ("feature_gates", "test_email"),
        ("dynamic_configs", "test_custom_config"),
        ("dynamic_configs", "test_experiment_no_targeting"),
        ("layer_configs", "layer_with_many_params"),
    ] {
        assert!(full[section].get(name).is_some(), "{name}");
        assert!(pruned[section].get(name).is_none(), "{name}");
    }
    for name in [
        "test_small_pass_gate",
        "test_version_lte",
        "test_nested_gate_condition",
    ] {
        assert!(pruned["feature_gates"].get(name).is_some());
        assert_eq!(full["feature_gates"][name], pruned["feature_gates"][name]);
    }
    assert_ne!(full["full_checksum"], pruned["full_checksum"]);
    for (app, version) in [
        ("android", "1.9.0"),
        ("android", "2.bad"),
        ("android", "2.0-beta"),
        ("android", "2.1.2.3.4"),
        ("ios", "1.10"),
    ] {
        assert!(
            evaluate(true, app, version)["feature_gates"]
                .get("test_email")
                .is_some()
        );
    }
}
