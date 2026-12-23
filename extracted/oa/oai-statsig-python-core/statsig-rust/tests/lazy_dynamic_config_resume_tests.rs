#![cfg(feature = "testing")]

mod utils;

use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use statsig_rust::{
    OverrideAdapter, SpecsSource, SpecsUpdate, Statsig, StatsigOptions, StatsigUser,
    evaluation::evaluator_result::EvaluatorResult, interned_string::InternedString,
    networking::ResponseData, sdk_event_emitter::SdkEvent, specs_response::spec_types::Spec,
    statsig_types::DynamicConfig,
};
use std::{
    collections::HashMap,
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, AtomicUsize, Ordering},
    },
    time::Duration,
};
use tokio::{
    io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader},
    net::TcpListener,
    sync::{Barrier, oneshot},
    task::{JoinHandle, JoinSet},
};
use utils::{
    lazy_dynamic_configs::{Blob, HeldBlob, SDK_KEY, dcs, mount_dcs, options_for},
    mock_event_logging_adapter::MockEventLoggingAdapter,
};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

/// These are application callbacks, so replaying them can change the answer.
/// Every prefix gate passes only its first visit within this test's getter.
#[derive(Default)]
struct PrefixOverrides {
    calls: Mutex<Vec<String>>,
    repeatable: AtomicBool,
}

impl PrefixOverrides {
    fn record(&self, kind: &str, name: &str) -> bool {
        let key = format!("{kind}:{name}");
        let mut calls = self.calls.lock().unwrap();
        let first = !calls.contains(&key);
        calls.push(key);
        first
    }

    fn count(&self, key: &str) -> usize {
        self.calls
            .lock()
            .unwrap()
            .iter()
            .filter(|call| *call == key)
            .count()
    }
}

impl OverrideAdapter for PrefixOverrides {
    fn has_any_overrides_for_gate(&self, name: &str) -> bool {
        name.ends_with("_prefix")
    }

    fn get_gate_override(&self, _: &StatsigUser, name: &str, result: &mut EvaluatorResult) -> bool {
        let first = self.record("gate", name);
        result.bool_value = first || self.repeatable.load(Ordering::SeqCst);
        result.rule_id = Some(InternedString::from_str_ref("prefix-override"));
        true
    }

    fn get_dynamic_config_override(
        &self,
        _: &StatsigUser,
        name: &str,
        _: &mut EvaluatorResult,
    ) -> bool {
        self.record("config", name);
        false
    }

    fn get_experiment_override(
        &self,
        _: &StatsigUser,
        name: &str,
        _: &mut EvaluatorResult,
        _: Option<&Spec>,
    ) -> bool {
        self.record("experiment", name);
        false
    }

    fn get_layer_override(&self, _: &StatsigUser, _: &str, _: &mut EvaluatorResult) -> bool {
        false
    }
    fn get_parameter_store_override(
        &self,
        _: &StatsigUser,
        _: &str,
        _: &mut EvaluatorResult,
    ) -> bool {
        false
    }
    fn override_gate(&self, _: &str, _: bool, _: Option<&str>) {}
    fn override_dynamic_config(&self, _: &str, _: HashMap<String, Value>, _: Option<&str>) {}
    fn override_experiment(&self, _: &str, _: HashMap<String, Value>, _: Option<&str>) {}
    fn override_experiment_by_group_name(&self, _: &str, _: &str, _: Option<&str>) {}
    fn override_layer(&self, _: &str, _: HashMap<String, Value>, _: Option<&str>) {}
    fn override_parameter_store(&self, _: &str, _: HashMap<String, Value>, _: Option<&str>) {}
    fn remove_gate_override(&self, _: &str, _: Option<&str>) {}
    fn remove_dynamic_config_override(&self, _: &str, _: Option<&str>) {}
    fn remove_experiment_override(&self, _: &str, _: Option<&str>) {}
    fn remove_layer_override(&self, _: &str, _: Option<&str>) {}
    fn remove_parameter_store_override(&self, _: &str, _: Option<&str>) {}
    fn remove_all_overrides(&self) {}
}

fn config(answer: &str) -> Value {
    json!({
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": true,
        "salt": "salt", "idType": "userID", "version": 1, "checksum": "1",
        "defaultValue": {"answer": answer}, "rules": []
    })
}

fn rule(name: &str, conditions: &[&str], delegate: Option<&str>) -> Value {
    let mut rule = json!({
        "name": name, "id": name, "salt": name, "idType": "userID",
        "passPercentage": 100, "conditions": conditions, "returnValue": {"answer": name}
    });
    if let Some(delegate) = delegate {
        rule["configDelegate"] = json!(delegate);
    }
    rule
}

fn add_conditions(specs: &mut Value) {
    for name in ["outer_prefix", "middle_prefix", "fresh_prefix"] {
        specs["condition_map"][name] = json!({
            "type": "pass_gate", "targetValue": name, "idType": "userID"
        });
        specs["feature_gates"][name] = json!({
            "type": "feature_gate", "entity": "feature_gate", "enabled": true,
            "salt": name, "idType": "userID", "defaultValue": false, "rules": []
        });
    }
    let mut assignment = config("assignment-default");
    assignment["entity"] = json!("experiment");
    assignment["isActive"] = json!(true);
    let mut treatment = rule("treatment", &[], None);
    treatment["groupName"] = json!("Treatment");
    treatment["isExperimentGroup"] = json!(true);
    assignment["rules"] = json!([treatment]);
    specs["dynamic_configs"]["assignment"] = assignment;
    specs["condition_map"]["assigned"] = json!({
        "type": "experiment_group", "field": "assignment", "operator": "any",
        "targetValue": ["Treatment"], "idType": "userID"
    });
}

fn delegated_specs(leaf: &Blob) -> Value {
    let mut parent = config("parent-fallback");
    parent["rules"] = json!([rule(
        "selected",
        &["outer_prefix", "assigned"],
        Some("leaf")
    )]);
    let mut specs = dcs(
        [("parent", parent), ("leaf", leaf.config(Some("lazy"), 1))],
        1,
    );
    add_conditions(&mut specs);
    specs
}

fn mapped_specs(middle: &Blob, leaf: &Blob) -> Value {
    let mut bridge = config("bridge-fallback");
    bridge["rules"] = json!([rule("bridge-delegate", &[], Some("middle"))]);
    let mut middle_config = middle.config(Some("lazy"), 1);
    middle_config["rules"] = json!([rule("middle-delegate", &["middle_prefix"], Some("leaf"))]);
    let mut specs = dcs(
        [
            ("parent", config("mapping-fallback")),
            ("bridge", bridge),
            ("middle", middle_config),
            ("leaf", leaf.config(Some("lazy"), 1)),
        ],
        1,
    );
    add_conditions(&mut specs);
    specs["overrides"] = json!({"parent": [{
        "new_config_name": "bridge", "rules": [{"rule_name": "select-bridge"}]
    }]});
    specs["override_rules"] = json!({
        "select-bridge": rule("select-bridge", &["outer_prefix", "assigned"], None)
    });
    specs
}

struct Harness {
    sdk: Arc<Statsig>,
    overrides: Arc<PrefixOverrides>,
    emitted: Arc<Mutex<Vec<String>>>,
    logged: Arc<MockEventLoggingAdapter>,
}

impl Harness {
    async fn new(server: &MockServer, specs: Value) -> Self {
        Self::with_options(server, specs, |_| {}).await
    }

    async fn with_options(
        server: &MockServer,
        specs: Value,
        configure: impl FnOnce(&mut StatsigOptions),
    ) -> Self {
        mount_dcs(server, specs).await;
        let overrides = Arc::new(PrefixOverrides::default());
        let logged = Arc::new(MockEventLoggingAdapter::new_with_background_flush(false));
        let mut options = options_for(server);
        let settings = Arc::make_mut(&mut options);
        settings.sdk_instance_id = Some(uuid::Uuid::new_v4().to_string());
        settings.override_adapter = Some(overrides.clone());
        settings.disable_all_logging = Some(false);
        settings.disable_remote_telemetry = Some(true);
        settings.disable_country_lookup = Some(true);
        settings.event_logging_adapter = Some(logged.clone());
        configure(settings);
        let sdk = Arc::new(Statsig::new(SDK_KEY, Some(options)));
        sdk.initialize().await.unwrap();
        let emitted = Arc::new(Mutex::new(Vec::new()));
        sdk.subscribe(SdkEvent::ALL, {
            let emitted = Arc::clone(&emitted);
            move |event| {
                let entry = match event {
                    SdkEvent::ExperimentEvaluated {
                        experiment_name,
                        group_name,
                        ..
                    } => {
                        format!(
                            "experiment:{experiment_name}:{}",
                            group_name.unwrap_or("none")
                        )
                    }
                    SdkEvent::DynamicConfigEvaluated { config_name, .. } => {
                        format!("config:{config_name}")
                    }
                    _ => return,
                };
                emitted.lock().unwrap().push(entry);
            }
        });
        Self {
            sdk,
            overrides,
            emitted,
            logged,
        }
    }

    async fn read(&self, asynchronous: bool) -> DynamicConfig {
        let sdk = Arc::clone(&self.sdk);
        tokio::time::timeout(Duration::from_secs(5), async move {
            if asynchronous {
                sdk.get_dynamic_config_async(&StatsigUser::with_user_id("resume"), "parent")
                    .await
            } else {
                tokio::task::spawn_blocking(move || {
                    sdk.get_dynamic_config(&StatsigUser::with_user_id("resume"), "parent")
                })
                .await
                .unwrap()
            }
        })
        .await
        .expect("the getter completes")
    }

    async fn mount_pending_blob(&self, server: &MockServer, blob: &Blob) {
        let emitted = Arc::clone(&self.emitted);
        let response = blob.body.clone();
        Mock::given(method("GET"))
            .and(path(blob.path.clone()))
            .respond_with(move |_: &wiremock::Request| {
                assert!(
                    emitted.lock().unwrap().is_empty(),
                    "a cold condition must not report an incomplete experiment assignment"
                );
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(response.clone())
            })
            .expect(1)
            .mount(server)
            .await;
    }

    async fn assert_final_reporting(&self, expected: &DynamicConfig, assignment: bool) {
        let experiments: &[&str] = if assignment {
            &["experiment:assignment:Treatment"]
        } else {
            &[]
        };
        self.assert_reporting(expected, experiments).await;
    }

    async fn assert_reporting(&self, expected: &DynamicConfig, experiments: &[&str]) {
        let mut callbacks = experiments
            .iter()
            .map(|event| (*event).to_owned())
            .collect::<Vec<_>>();
        callbacks.push("config:parent".to_owned());
        assert_eq!(
            *self.emitted.lock().unwrap(),
            callbacks,
            "only the completed evaluation reports callbacks"
        );
        self.sdk.flush_events().await;
        let logged = self.logged.logged_payloads.lock().unwrap();
        let exposures = logged
            .iter()
            .flat_map(|payload| payload.events.as_array().unwrap())
            .filter(|event| event["eventName"] == "statsig::config_exposure")
            .collect::<Vec<_>>();
        assert_eq!(
            exposures.len(),
            1,
            "a suspended prefix is not a config exposure"
        );
        assert_eq!(exposures[0]["metadata"]["config"], "parent");
        assert_eq!(exposures[0]["metadata"]["reason"], expected.details.reason);
    }
}

async fn delegate_resumes(asynchronous: bool) {
    let server = MockServer::builder().start().await;
    let leaf = Blob::new(json!({"answer": "leaf"}));
    leaf.mount(&server, Duration::ZERO).await;
    let harness = Harness::new(&server, delegated_specs(&leaf)).await;
    assert_eq!(leaf.requests(&server).await, 0);
    let value = harness.read(asynchronous).await;
    assert_eq!(
        value.value.get("answer"),
        Some(&json!("leaf")),
        "a repeated prefix gate would select the parent fallback"
    );
    assert!(!value.details.is_blob_unavailable());
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "experiment:assignment",
        "experiment:leaf",
    ] {
        assert_eq!(
            harness.overrides.count(call),
            1,
            "completed callback {call} must not run again"
        );
    }
    assert_eq!(leaf.requests(&server).await, 1);
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn async_getter_resumes_a_delegate_without_repeating_its_parent_prefix() {
    delegate_resumes(true).await;
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn sync_getter_resumes_a_delegate_without_repeating_its_parent_prefix() {
    delegate_resumes(false).await;
}

async fn nested_mapping_resumes(asynchronous: bool) {
    let server = MockServer::builder().start().await;
    let middle = Blob::new(json!({"answer": "middle-default"}));
    let leaf = Blob::new(json!({"answer": "leaf"}));
    middle.mount(&server, Duration::ZERO).await;
    leaf.mount(&server, Duration::ZERO).await;
    let harness = Harness::new(&server, mapped_specs(&middle, &leaf)).await;
    let value = harness.read(asynchronous).await;
    assert_eq!(value.value.get("answer"), Some(&json!("leaf")));
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "experiment:assignment",
        "config:bridge",
        "experiment:middle",
        "gate:middle_prefix",
        "experiment:leaf",
    ] {
        assert_eq!(
            harness.overrides.count(call),
            1,
            "neither cold target may replay completed callback {call}"
        );
    }
    assert_eq!(middle.requests(&server).await, 1);
    assert_eq!(leaf.requests(&server).await, 1);
    let requests = server.received_requests().await.unwrap();
    let blobs = requests
        .iter()
        .filter_map(|request| {
            let path = request.url.path();
            path.starts_with("/v1/dynamic_config_value/")
                .then_some(path)
        })
        .collect::<Vec<_>>();
    assert_eq!(
        blobs,
        [middle.path.as_str(), leaf.path.as_str()],
        "the leaf is reached only after the middle config resumes"
    );
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn async_getter_resumes_mapping_and_nested_delegates_across_two_cold_targets() {
    nested_mapping_resumes(true).await;
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn sync_getter_resumes_mapping_and_nested_delegates_across_two_cold_targets() {
    nested_mapping_resumes(false).await;
}

async fn changed_snapshot_invalidates_continuation(delete: bool) {
    let server = MockServer::builder().start().await;
    let leaf = Blob::new(json!({"answer": "old-leaf"}));
    let original = delegated_specs(&leaf);
    let harness = Harness::new(&server, original.clone()).await;
    let mut changed = original;
    changed["time"] = json!(2);
    changed["checksum"] = json!("snapshot-2");
    if delete {
        changed["dynamic_configs"]
            .as_object_mut()
            .unwrap()
            .remove("leaf");
    } else {
        let mut parent = config("new-parent-default");
        parent["version"] = json!(2);
        parent["checksum"] = json!("2");
        parent["rules"] = json!([rule("new-parent-rule", &["fresh_prefix"], None)]);
        changed["dynamic_configs"]["parent"] = parent;
    }
    let store = harness.sdk.get_context().spec_store;
    let emitted = Arc::clone(&harness.emitted);
    let response = leaf.body.clone();
    // This handler runs only after the original prefix reaches its cold leaf.
    // Publish before completing that response, with no scheduler-dependent sleep.
    Mock::given(method("GET"))
        .and(path(leaf.path.clone()))
        .respond_with(move |_: &wiremock::Request| {
            assert!(
                emitted.lock().unwrap().is_empty(),
                "suspended callbacks must remain unreported"
            );
            store
                .set_values(SpecsUpdate {
                    data: ResponseData::from_bytes(serde_json::to_vec(&changed).unwrap()),
                    source: SpecsSource::Network,
                    source_api: None,
                    received_at: 0,
                    has_updates: None,
                })
                .unwrap();
            ResponseTemplate::new(200)
                .insert_header("content-type", "application/json")
                .set_body_bytes(response.clone())
        })
        .expect(1)
        .mount(&server)
        .await;

    let value = harness.read(true).await;
    if delete {
        assert!(value.details.is_blob_unavailable());
        assert!(
            value.value.is_empty(),
            "a deleted selected target cannot become the parent's declared fallback"
        );
    } else {
        assert_eq!(value.value.get("answer"), Some(&json!("new-parent-rule")));
        assert_eq!(value.details.version, Some(2));
        assert_eq!(
            harness.overrides.count("config:parent"),
            2,
            "a changed definition must restart the requested config"
        );
        assert_eq!(harness.overrides.count("gate:fresh_prefix"), 1);
    }
    assert_eq!(harness.overrides.count("gate:outer_prefix"), 1);
    assert_eq!(leaf.requests(&server).await, 1);
    harness.assert_final_reporting(&value, false).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_changed_parent_restarts_instead_of_resuming_an_obsolete_selected_branch() {
    changed_snapshot_invalidates_continuation(false).await;
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_deleted_selected_delegate_returns_unavailable_without_reporting_the_old_prefix() {
    changed_snapshot_invalidates_continuation(true).await;
}

fn add_cold_assignment(specs: &mut Value, blob: &Blob) {
    add_named_cold_assignment(specs, "assignment", blob);
}

fn add_named_cold_assignment(specs: &mut Value, name: &str, blob: &Blob) {
    let mut assignment = blob.config(Some("lazy"), 1);
    // A lazy dynamic config can be reached through experiment-group evaluation;
    // experiment entities themselves intentionally remain eager.
    assignment["isActive"] = json!(true);
    let mut treatment = rule("treatment", &[], None);
    treatment["groupName"] = json!("Treatment");
    treatment["isExperimentGroup"] = json!(true);
    assignment["rules"] = json!([treatment]);
    specs["dynamic_configs"][name] = assignment;
}

fn add_real_gate(specs: &mut Value, name: &str, conditions: &[&str]) {
    let mut gate_rule = rule("eligible", conditions, None);
    gate_rule["returnValue"] = json!(true);
    specs["feature_gates"][name] = json!({
        "type": "feature_gate", "entity": "feature_gate", "enabled": true,
        "salt": name, "idType": "userID", "defaultValue": false, "rules": [gate_rule]
    });
    specs["condition_map"][name] = json!({
        "type": "pass_gate", "targetValue": name, "idType": "userID"
    });
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn async_getter_resumes_inside_an_experiment_condition_and_evaluates_its_suffix() {
    let server = MockServer::builder().start().await;
    let assignment = Blob::new(json!({"answer": "experiment-default"}));
    let mut parent = config("parent-fallback");
    parent["rules"] = json!([rule(
        "selected",
        &["outer_prefix", "assigned", "middle_prefix"],
        None
    )]);
    let mut specs = dcs([("parent", parent)], 1);
    add_conditions(&mut specs);
    add_cold_assignment(&mut specs, &assignment);
    let harness = Harness::new(&server, specs).await;
    harness.mount_pending_blob(&server, &assignment).await;

    let value = harness.read(true).await;
    assert_eq!(value.value.get("answer"), Some(&json!("selected")));
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "experiment:assignment",
        "gate:middle_prefix",
    ] {
        assert_eq!(
            harness.overrides.count(call),
            1,
            "resume must preserve the prefix and visit the remaining suffix once: {call}"
        );
    }
    assert_eq!(assignment.requests(&server).await, 1);
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn async_getter_resumes_a_cold_experiment_condition_beneath_a_nested_gate() {
    let server = MockServer::builder().start().await;
    let assignment = Blob::new(json!({"answer": "experiment-default"}));
    let mut parent = config("parent-fallback");
    parent["rules"] = json!([rule(
        "selected",
        &["outer_prefix", "nested", "fresh_prefix"],
        None
    )]);
    let mut specs = dcs([("parent", parent)], 1);
    add_conditions(&mut specs);
    add_cold_assignment(&mut specs, &assignment);
    add_real_gate(&mut specs, "nested", &["middle_prefix", "assigned"]);
    let harness = Harness::new(&server, specs).await;
    harness.mount_pending_blob(&server, &assignment).await;

    let value = harness.read(true).await;
    assert_eq!(value.value.get("answer"), Some(&json!("selected")));
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "gate:middle_prefix",
        "experiment:assignment",
        "gate:fresh_prefix",
    ] {
        assert_eq!(
            harness.overrides.count(call),
            1,
            "the nested gate must restore its caller without repeating {call}"
        );
    }
    let exposures = &value
        .__evaluation
        .as_ref()
        .unwrap()
        .base
        .secondary_exposures;
    assert_eq!(
        exposures
            .iter()
            .filter(|exposure| exposure.gate.as_str() == "nested")
            .count(),
        1
    );
    assert_eq!(assignment.requests(&server).await, 1);
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn async_getter_resumes_cmab_targeting_after_its_cold_config_dependency() {
    let server = MockServer::builder().start().await;
    let assignment = Blob::new(json!({"answer": "experiment-default"}));
    let second_assignment = Blob::new(json!({"answer": "second-experiment-default"}));
    let mut parent = config("parent-fallback");
    parent["rules"] = json!([rule("selected", &["outer_prefix", "selected-bandit"], None)]);
    let mut specs = dcs([("parent", parent)], 1);
    add_conditions(&mut specs);
    add_cold_assignment(&mut specs, &assignment);
    add_named_cold_assignment(&mut specs, "second-assignment", &second_assignment);
    specs["condition_map"]["assigned-again"] = json!({
        "type": "experiment_group", "field": "second-assignment", "operator": "any",
        "targetValue": ["Treatment"], "idType": "userID"
    });
    add_real_gate(
        &mut specs,
        "bandit-targeting",
        &[
            "middle_prefix",
            "assigned",
            "fresh_prefix",
            "assigned-again",
        ],
    );
    specs["cmab_configs"] = json!({"bandit": {
        "salt": "bandit", "defaultValue": {}, "idType": "userID", "version": 1,
        "enabled": true, "sampleRate": 1.0, "higherIsBetter": true, "config": {},
        "targetingGateName": "bandit-targeting",
        "groups": [{"name": "A", "id": "a", "parameterValues": {}}]
    }});
    specs["condition_map"]["selected-bandit"] = json!({
        "type": "experiment_group", "field": "bandit", "operator": "any",
        "targetValue": ["A"], "idType": "userID"
    });
    let harness = Harness::new(&server, specs).await;
    harness.mount_pending_blob(&server, &assignment).await;
    harness
        .mount_pending_blob(&server, &second_assignment)
        .await;

    let value = harness.read(true).await;
    assert_eq!(value.value.get("answer"), Some(&json!("selected")));
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "experiment:bandit",
        "gate:middle_prefix",
        "experiment:assignment",
        "gate:fresh_prefix",
        "experiment:second-assignment",
    ] {
        assert_eq!(
            harness.overrides.count(call),
            1,
            "CMAB targeting must continue without replaying {call}"
        );
    }
    assert_eq!(assignment.requests(&server).await, 1);
    assert_eq!(second_assignment.requests(&server).await, 1);
    harness
        .assert_reporting(
            &value,
            &[
                "experiment:assignment:Treatment",
                "experiment:second-assignment:Treatment",
                "experiment:bandit:A",
            ],
        )
        .await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn missing_list_recovery_resumes_the_cold_declared_default_without_repeating_mapping_prefix()
{
    let server = MockServer::builder().start().await;
    let default = Blob::new(json!({"answer": "declared-default"}));
    let mut specs = dcs(
        [
            ("parent", default.config(Some("lazy"), 1)),
            ("unproven-target", config("must-not-be-selected")),
        ],
        1,
    );
    add_conditions(&mut specs);
    specs["condition_map"]["missing"] = json!({
        "type": "unit_id", "operator": "in_segment_list", "idType": "userID",
        "targetValue": "unavailable-members"
    });
    specs["overrides"] = json!({"parent": [{
        "new_config_name": "unproven-target", "rules": [{"rule_name": "uncertain-mapping"}]
    }]});
    specs["override_rules"] = json!({
        "uncertain-mapping": rule("uncertain-mapping", &["outer_prefix", "assigned", "missing"], None)
    });
    let harness = Harness::new(&server, specs).await;
    harness.mount_pending_blob(&server, &default).await;

    let value = harness.read(true).await;
    assert_eq!(value.value.get("answer"), Some(&json!("declared-default")));
    assert_eq!(value.rule_id, "default");
    assert!(
        value
            .details
            .reason
            .ends_with(":PartialEvaluation:IdListUnavailable")
    );
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "experiment:assignment",
    ] {
        assert_eq!(
            harness.overrides.count(call),
            1,
            "neither missing-list recovery nor hydration may reinvoke {call}"
        );
    }
    assert_eq!(harness.overrides.count("config:unproven-target"), 0);
    assert!(
        value
            .__evaluation
            .as_ref()
            .unwrap()
            .base
            .secondary_exposures
            .is_empty()
    );
    assert_eq!(default.requests(&server).await, 1);
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

fn membership_specs(leaf: &Blob, prefix_before_membership: bool) -> Value {
    let mut specs = delegated_specs(leaf);
    specs["condition_map"]["member"] = json!({
        "type": "unit_id", "operator": "in_segment_list", "idType": "userID", "targetValue": "members"
    });
    let conditions = if prefix_before_membership {
        vec!["outer_prefix", "member", "middle_prefix", "assigned"]
    } else {
        vec!["member", "outer_prefix", "assigned"]
    };
    specs["dynamic_configs"]["parent"]["rules"] =
        json!([rule("selected", &conditions, Some("leaf"))]);
    specs
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn changed_local_membership_invalidates_continuation_without_a_dcs_change() {
    let server = MockServer::builder().start().await;
    let leaf = Blob::new(json!({"answer": "stale-member-value"}));
    let mut held = HeldBlob::new(&leaf).await;
    let generation = Arc::new(AtomicUsize::new(1));
    let list_requests = Arc::new(AtomicUsize::new(0));
    let fingerprint = STANDARD.encode(Sha256::digest(b"resume"));
    Mock::given(method("POST"))
        .and(path("/resume-ids"))
        .respond_with({
            let generation = Arc::clone(&generation);
            let url = format!("{}/members", server.uri());
            move |_: &wiremock::Request| {
                let version = generation.load(Ordering::SeqCst);
                ResponseTemplate::new(200).set_body_json(json!({"members": {
                    "name": "members", "fileID": format!("file-{version}"),
                    "creationTime": version, "size": 10, "url": url
                }}))
            }
        })
        .mount(&server)
        .await;
    Mock::given(method("GET"))
        .and(path("/members"))
        .respond_with({
            let generation = Arc::clone(&generation);
            let list_requests = Arc::clone(&list_requests);
            move |_: &wiremock::Request| {
                list_requests.fetch_add(1, Ordering::SeqCst);
                let sign = if generation.load(Ordering::SeqCst) == 1 {
                    '+'
                } else {
                    '-'
                };
                ResponseTemplate::new(206)
                    .insert_header("content-range", "bytes 0-9/10")
                    .set_body_string(format!("{sign}{}\n", &fingerprint[..8]))
            }
        })
        .mount(&server)
        .await;
    let specs = membership_specs(&leaf, false);
    Mock::given(method("GET"))
        .and(path("/resume-specs"))
        .respond_with({
            let specs = specs.clone();
            let requests = AtomicUsize::new(0);
            move |_: &wiremock::Request| {
                let body = if requests.fetch_add(1, Ordering::SeqCst) == 0 {
                    specs.clone()
                } else {
                    json!({"has_updates": false, "time": 1})
                };
                ResponseTemplate::new(200).set_body_json(body)
            }
        })
        .mount(&server)
        .await;
    let harness = Harness::with_options(&server, specs, |options| {
        options.specs_url = Some(format!("{}/resume-specs", server.uri()));
        options.id_lists_url = Some(format!("{}/resume-ids", server.uri()));
        options.remote_config_value_source_url = Some(held.uri.clone());
    })
    .await;
    harness.overrides.repeatable.store(true, Ordering::SeqCst);
    let snapshot = harness.sdk.specs_snapshot();
    let reading = tokio::spawn({
        let sdk = Arc::clone(&harness.sdk);
        async move {
            sdk.get_dynamic_config_async(&StatsigUser::with_user_id("resume"), "parent")
                .await
        }
    });
    held.wait_for_request().await;
    assert!(harness.emitted.lock().unwrap().is_empty());
    assert_eq!(list_requests.load(Ordering::SeqCst), 1);
    generation.store(2, Ordering::SeqCst);
    tokio::time::timeout(Duration::from_secs(5), harness.sdk.initialize())
        .await
        .unwrap()
        .unwrap();
    assert_eq!(list_requests.load(Ordering::SeqCst), 2);
    held.finish().await;

    let value = tokio::time::timeout(Duration::from_secs(5), reading)
        .await
        .unwrap()
        .unwrap();
    assert_eq!(value.value.get("answer"), Some(&json!("parent-fallback")));
    assert!(!value.details.reason.contains("PartialEvaluation"));
    assert!(
        Arc::ptr_eq(&snapshot, &harness.sdk.specs_snapshot()),
        "only the list changed, not the DCS snapshot"
    );
    assert_eq!(
        harness.overrides.count("config:parent"),
        2,
        "the changed input requires a fresh evaluation"
    );
    assert_eq!(
        harness.overrides.count("gate:outer_prefix"),
        2,
        "a fresh evaluation still visits the remaining conditions after membership is false"
    );
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

fn remote_revision(generation: usize) -> String {
    STANDARD.encode(
        Sha256::new()
            .chain_update(b"statsig-id-list-v1")
            .chain_update((generation as u64).to_be_bytes())
            .chain_update(10_u64.to_be_bytes())
            .chain_update(format!("file-{generation}").as_bytes())
            .finalize(),
    )
}

async fn mount_remote_membership(
    server: &MockServer,
    generation: Arc<AtomicUsize>,
) -> Arc<AtomicUsize> {
    Mock::given(method("POST")).and(path("/resume-ids")).respond_with({
        let generation = Arc::clone(&generation);
        move |_: &wiremock::Request| {
            let version = generation.load(Ordering::SeqCst);
            ResponseTemplate::new(200).set_body_json(json!({"members": {
                "name": "members", "lookupMode": "remote", "fileID": format!("file-{version}"),
                "creationTime": version, "size": 10, "url": "http://localhost/never-download-remote-list"
            }}))
        }
    }).mount(server).await;
    let calls = Arc::new(AtomicUsize::new(0));
    Mock::given(method("POST"))
        .and(path("/v1/id_list_membership"))
        .respond_with({
            let calls = Arc::clone(&calls);
            move |_: &wiremock::Request| {
                calls.fetch_add(1, Ordering::SeqCst);
                let version = generation.load(Ordering::SeqCst);
                ResponseTemplate::new(200).set_body_json(
                    json!({"is_member": version == 1, "revision": remote_revision(version)}),
                )
            }
        })
        .mount(server)
        .await;
    calls
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn resolved_remote_membership_is_reused_when_resuming_after_a_blob_wait() {
    let server = MockServer::builder().start().await;
    let leaf = Blob::new(json!({"answer": "leaf"}));
    let calls = mount_remote_membership(&server, Arc::new(AtomicUsize::new(1))).await;
    let harness = Harness::with_options(&server, membership_specs(&leaf, true), |options| {
        options.id_lists_url = Some(format!("{}/resume-ids", server.uri()));
        options.experimental_flags = Some(["remote_id_lists".to_owned()].into());
    })
    .await;
    // Membership retains its existing batch-and-retry behavior. The later
    // blob wait must resume without a third visit to these completed prefixes.
    harness.overrides.repeatable.store(true, Ordering::SeqCst);
    harness.mount_pending_blob(&server, &leaf).await;

    let value = harness.read(true).await;
    assert_eq!(value.value.get("answer"), Some(&json!("leaf")));
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "gate:middle_prefix",
        "experiment:assignment",
    ] {
        assert_eq!(
            harness.overrides.count(call),
            2,
            "membership retries once; blob completion must not replay {call} again"
        );
    }
    assert_eq!(harness.overrides.count("experiment:leaf"), 1);
    assert_eq!(calls.load(Ordering::SeqCst), 1);
    assert_eq!(leaf.requests(&server).await, 1);
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn removing_a_provisional_fallback_during_membership_wait_keeps_the_member_assignment() {
    let server = MockServer::builder().start().await;
    let fallback = Blob::new(json!({"answer": "non-member-fallback"}));
    fallback.mount(&server, Duration::ZERO).await;
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let origin = format!("http://{}", listener.local_addr().unwrap());
    let (release, released) = oneshot::channel();
    let membership = tokio::spawn(async move {
        let mut released = Some(released);
        for expected_path in ["/v1/get_id_lists", "/v1/id_list_membership"] {
            let (stream, _) = listener.accept().await.unwrap();
            let mut reader = BufReader::new(stream);
            let mut line = String::new();
            reader.read_line(&mut line).await.unwrap();
            assert_eq!(line.split_whitespace().next(), Some("POST"));
            assert_eq!(line.split_whitespace().nth(1), Some(expected_path));
            let mut content_length = 0;
            loop {
                line.clear();
                assert_ne!(reader.read_line(&mut line).await.unwrap(), 0);
                if line == "\r\n" {
                    break;
                }
                if let Some((_, value)) = line
                    .split_once(':')
                    .filter(|(name, _)| name.eq_ignore_ascii_case("content-length"))
                {
                    content_length = value.trim().parse::<usize>().unwrap();
                }
            }
            let mut body = vec![0; content_length];
            reader.read_exact(&mut body).await.unwrap();
            let response = if expected_path == "/v1/get_id_lists" {
                json!({"members": {
                    "name": "members", "lookupMode": "remote", "fileID": "file-1",
                    "creationTime": 1, "size": 10,
                    "url": "http://localhost/never-download-remote-list"
                }})
            } else {
                let request: Value = serde_json::from_slice(&body).unwrap();
                assert_eq!(request["list_id"], "members");
                tokio::time::timeout(Duration::from_secs(5), released.take().unwrap())
                    .await
                    .expect("the changed snapshot is published before the membership reply")
                    .unwrap();
                json!({"is_member": true, "revision": remote_revision(1)})
            };
            let response = serde_json::to_vec(&response).unwrap();
            let mut stream = reader.into_inner();
            stream.write_all(format!("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", response.len()).as_bytes()).await.unwrap();
            stream.write_all(&response).await.unwrap();
            stream.shutdown().await.unwrap();
        }
    });
    let mut parent = config("parent-default");
    parent["rules"] = json!([
        rule("member-assignment", &["member"], None),
        rule("non-member", &[], Some("fallback"))
    ]);
    let mut specs = dcs(
        [
            ("parent", parent),
            ("fallback", fallback.config(Some("lazy"), 1)),
        ],
        1,
    );
    specs["condition_map"]["member"] = json!({
        "type": "unit_id", "operator": "in_segment_list",
        "idType": "userID", "targetValue": "members"
    });
    let harness = Harness::with_options(&server, specs.clone(), |options| {
        options.id_lists_url = Some(format!("{origin}/v1/get_id_lists"));
        options.experimental_flags = Some(["remote_id_lists".to_owned()].into());
    })
    .await;
    let user = StatsigUser::with_user_id("resume");
    let mut reading = Box::pin(harness.sdk.get_dynamic_config_async(&user, "parent"));
    // The first poll reaches the membership wait after tentatively selecting
    // the lazy fallback. Keep its reply held until that fallback is removed.
    assert!(futures::poll!(reading.as_mut()).is_pending());
    assert_eq!(harness.overrides.count("experiment:fallback"), 1);
    assert!(harness.emitted.lock().unwrap().is_empty());
    specs["time"] = json!(2);
    specs["checksum"] = json!("snapshot-2");
    specs["dynamic_configs"]
        .as_object_mut()
        .unwrap()
        .remove("fallback");
    harness
        .sdk
        .get_context()
        .spec_store
        .set_values(SpecsUpdate {
            data: ResponseData::from_bytes(serde_json::to_vec(&specs).unwrap()),
            source: SpecsSource::Network,
            source_api: None,
            received_at: 0,
            has_updates: None,
        })
        .unwrap();
    release.send(()).unwrap();

    let value = tokio::time::timeout(Duration::from_secs(5), reading)
        .await
        .expect("the member assignment completes after the provisional fallback is removed");
    tokio::time::timeout(Duration::from_secs(5), membership)
        .await
        .expect("one manifest and one membership request complete")
        .unwrap();
    assert_eq!(value.value.get("answer"), Some(&json!("member-assignment")));
    assert_eq!(value.rule_id, "member-assignment");
    assert!(!value.details.is_blob_unavailable());
    assert!(!value.details.reason.contains("PartialEvaluation"));
    assert_eq!(harness.overrides.count("config:parent"), 2);
    assert_eq!(fallback.requests(&server).await, 0);
    harness.assert_final_reporting(&value, false).await;
    harness.sdk.shutdown().await.unwrap();
}

/// Neither response is released until both independent requests arrive. A
/// serialized caller exhausts its shared 100ms budget at this barrier; concurrent
/// requests complete together without depending on a narrow response-delay margin.
struct ConcurrentMembershipServer {
    origin: String,
    requests: Arc<AtomicUsize>,
    worker: JoinHandle<()>,
}

impl ConcurrentMembershipServer {
    async fn new() -> Self {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let origin = format!("http://{}", listener.local_addr().unwrap());
        let requests = Arc::new(AtomicUsize::new(0));
        let worker = tokio::spawn({
            let requests = Arc::clone(&requests);
            async move {
                let ready = Arc::new(Barrier::new(2));
                let mut handlers = JoinSet::new();
                loop {
                    let (stream, _) = listener.accept().await.unwrap();
                    let ready = Arc::clone(&ready);
                    let requests = Arc::clone(&requests);
                    handlers.spawn(async move {
                        let mut reader = BufReader::new(stream);
                        let mut line = String::new();
                        reader.read_line(&mut line).await.unwrap();
                        let path = line.split_whitespace().nth(1).unwrap().to_owned();
                        let mut content_length = 0;
                        loop {
                            line.clear();
                            assert_ne!(reader.read_line(&mut line).await.unwrap(), 0);
                            if line == "\r\n" {
                                break;
                            }
                            if let Some((_, value)) = line
                                .split_once(':')
                                .filter(|(name, _)| name.eq_ignore_ascii_case("content-length"))
                            {
                                content_length = value.trim().parse::<usize>().unwrap();
                            }
                        }
                        let mut body = vec![0; content_length];
                        reader.read_exact(&mut body).await.unwrap();
                        let response = if path == "/v1/id_list_membership" {
                            let request: Value = serde_json::from_slice(&body).unwrap();
                            assert!(matches!(request["list_id"].as_str(), Some("first" | "second")));
                            requests.fetch_add(1, Ordering::SeqCst);
                            tokio::time::timeout(Duration::from_secs(1), ready.wait())
                                .await
                                .expect("both lookups must start before either completes");
                            json!({"is_member": true})
                        } else {
                            assert_eq!(path, "/v1/get_id_lists");
                            ["first", "second"].into_iter().map(|name| {
                                (name.to_owned(), json!({
                                    "name": name, "lookupMode": "remote", "fileID": name,
                                    "creationTime": 1, "size": 10,
                                    "url": "http://localhost/never-download-remote-list"
                                }))
                            }).collect::<serde_json::Map<String, Value>>().into()
                        };
                        let response = serde_json::to_vec(&response).unwrap();
                        let mut stream = reader.into_inner();
                        stream.write_all(format!("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", response.len()).as_bytes()).await.unwrap();
                        stream.write_all(&response).await.unwrap();
                        stream.shutdown().await.unwrap();
                    });
                }
            }
        });
        Self {
            origin,
            requests,
            worker,
        }
    }
}

impl Drop for ConcurrentMembershipServer {
    fn drop(&mut self) {
        self.worker.abort();
    }
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn independent_remote_membership_lookups_share_the_deadline_concurrently() {
    for lazy in [false, true] {
        let server = MockServer::builder().start().await;
        let membership = ConcurrentMembershipServer::new().await;
        let blob = Blob::new(json!({"answer": "declared-default"}));
        blob.mount(&server, Duration::ZERO).await;
        let mut parent = if lazy {
            blob.config(Some("lazy"), 1)
        } else {
            config("declared-default")
        };
        parent["rules"] = json!([rule("selected", &["first", "second"], None)]);
        let mut specs = dcs([("parent", parent)], 1);
        for name in ["first", "second"] {
            specs["condition_map"][name] = json!({
                "type": "unit_id", "operator": "in_segment_list",
                "idType": "userID", "targetValue": name
            });
        }
        let harness = Harness::with_options(&server, specs, |options| {
            options.override_adapter = None;
            options.id_lists_url = Some(format!("{}/v1/get_id_lists", membership.origin));
            options.experimental_flags = Some(["remote_id_lists".to_owned()].into());
        })
        .await;
        let value = harness.read(true).await;
        assert_eq!(
            value.value.get("answer"),
            Some(&json!("selected")),
            "lazy={lazy}"
        );
        assert_eq!(value.rule_id, "selected");
        assert!(!value.details.reason.contains("PartialEvaluation"));
        assert_eq!(membership.requests.load(Ordering::SeqCst), 2);
        assert_eq!(blob.requests(&server).await, usize::from(lazy));
        harness.sdk.shutdown().await.unwrap();
    }
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_remote_revision_change_during_blob_fetch_restarts_against_current_membership() {
    let server = MockServer::builder().start().await;
    let leaf = Blob::new(json!({"answer": "stale-member-value"}));
    let mut held = HeldBlob::new(&leaf).await;
    let generation = Arc::new(AtomicUsize::new(1));
    let calls = mount_remote_membership(&server, Arc::clone(&generation)).await;
    let specs = membership_specs(&leaf, false);
    Mock::given(method("GET"))
        .and(path("/resume-specs"))
        .respond_with({
            let specs = specs.clone();
            let requests = AtomicUsize::new(0);
            move |_: &wiremock::Request| {
                let body = if requests.fetch_add(1, Ordering::SeqCst) == 0 {
                    specs.clone()
                } else {
                    json!({"has_updates": false, "time": 1})
                };
                ResponseTemplate::new(200).set_body_json(body)
            }
        })
        .mount(&server)
        .await;
    let harness = Harness::with_options(&server, specs, |options| {
        options.specs_url = Some(format!("{}/resume-specs", server.uri()));
        options.id_lists_url = Some(format!("{}/resume-ids", server.uri()));
        options.remote_config_value_source_url = Some(held.uri.clone());
        options.experimental_flags = Some(["remote_id_lists".to_owned()].into());
    })
    .await;
    harness.overrides.repeatable.store(true, Ordering::SeqCst);
    let snapshot = harness.sdk.specs_snapshot();
    let reading = tokio::spawn({
        let sdk = Arc::clone(&harness.sdk);
        async move {
            sdk.get_dynamic_config_async(&StatsigUser::with_user_id("resume"), "parent")
                .await
        }
    });
    held.wait_for_request().await;
    assert!(harness.emitted.lock().unwrap().is_empty());
    assert_eq!(calls.load(Ordering::SeqCst), 1);
    generation.store(2, Ordering::SeqCst);
    tokio::time::timeout(Duration::from_secs(5), harness.sdk.initialize())
        .await
        .unwrap()
        .unwrap();
    assert!(
        Arc::ptr_eq(&snapshot, &harness.sdk.specs_snapshot()),
        "the manifest refresh must not replace DCS"
    );
    held.finish().await;
    let value = tokio::time::timeout(Duration::from_secs(5), reading)
        .await
        .unwrap()
        .unwrap();
    assert_eq!(value.value.get("answer"), Some(&json!("parent-fallback")));
    assert!(!value.details.reason.contains("PartialEvaluation"));
    assert_eq!(
        calls.load(Ordering::SeqCst),
        2,
        "the obsolete true membership answer cannot be reused"
    );
    assert_eq!(harness.overrides.count("config:parent"), 4);
    assert_eq!(harness.overrides.count("gate:outer_prefix"), 4);
    harness.assert_final_reporting(&value, true).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn sync_timeout_drops_the_continuation_without_reporting_an_incomplete_assignment() {
    let server = MockServer::builder().start().await;
    let leaf = Blob::new(json!({"answer": "leaf"}));
    let mut held = HeldBlob::new(&leaf).await;
    let harness = Harness::with_options(&server, delegated_specs(&leaf), |options| {
        options.remote_config_value_source_url = Some(held.uri.clone());
    })
    .await;
    // The server cannot complete until this sync call has returned, so this
    // proves fallback without a fragile near-30ms HTTP timing assumption.
    let value = harness.read(false).await;
    assert!(value.details.is_blob_unavailable());
    assert!(value.value.is_empty());
    for call in [
        "config:parent",
        "gate:outer_prefix",
        "experiment:assignment",
        "experiment:leaf",
    ] {
        assert_eq!(harness.overrides.count(call), 1);
    }
    harness.assert_final_reporting(&value, false).await;
    held.wait_for_request().await;
    held.finish().await;
    harness
        .sdk
        .get_context()
        .spec_store
        .resolve_dynamic_config_for_testing("leaf")
        .await
        .unwrap();
    // Completing the still-shared job must not resurrect the dropped caller.
    assert_eq!(*harness.emitted.lock().unwrap(), ["config:parent"]);
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn remote_membership_returns_the_declared_default_on_timeout_or_terminal_failure() {
    for terminal_failure in [false, true] {
        let server = MockServer::builder().start().await;
        mount_remote_membership(&server, Arc::new(AtomicUsize::new(1))).await;
        let calls = Arc::new(AtomicUsize::new(0));
        Mock::given(method("POST"))
            .and(path("/v1/id_list_membership"))
            .respond_with({
                let calls = Arc::clone(&calls);
                move |_: &wiremock::Request| {
                    calls.fetch_add(1, Ordering::SeqCst);
                    if terminal_failure {
                        ResponseTemplate::new(403)
                    } else {
                        ResponseTemplate::new(200)
                            .set_delay(Duration::from_millis(500))
                            .set_body_json(
                                json!({"is_member": true, "revision": remote_revision(1)}),
                            )
                    }
                }
            })
            .with_priority(1)
            .mount(&server)
            .await;
        let mut parent = config("declared-default");
        parent["rules"] = json!([rule("selected", &["outer_prefix", "nested"], None)]);
        let mut specs = dcs([("parent", parent)], 1);
        add_conditions(&mut specs);
        specs["condition_map"]["member"] = json!({
            "type": "unit_id", "operator": "in_segment_list", "idType": "userID", "targetValue": "members"
        });
        add_real_gate(&mut specs, "nested", &["middle_prefix", "member"]);
        let harness = Harness::with_options(&server, specs, |options| {
            options.id_lists_url = Some(format!("{}/resume-ids", server.uri()));
            options.experimental_flags = Some(["remote_id_lists".to_owned()].into());
        })
        .await;

        harness.overrides.repeatable.store(true, Ordering::SeqCst);
        let value = harness.read(true).await;
        assert_eq!(
            value.value.get("answer"),
            Some(&json!("declared-default")),
            "an expired or failed membership batch must preserve the declared fallback"
        );
        assert_eq!(value.rule_id, "default");
        assert!(
            value
                .details
                .reason
                .ends_with(":PartialEvaluation:IdListUnavailable")
        );
        assert_eq!(calls.load(Ordering::SeqCst), 1);
        harness.assert_final_reporting(&value, false).await;
        harness.sdk.shutdown().await.unwrap();
    }
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn speculative_alias_membership_replans_before_loading_an_unneeded_cold_default() {
    let server = MockServer::builder().start().await;
    let default = Blob::new(json!({"answer": "declared-default"}));
    default.mount(&server, Duration::ZERO).await;
    let calls = mount_remote_membership(&server, Arc::new(AtomicUsize::new(2))).await;
    let mut specs = dcs(
        [
            ("parent", default.config(Some("lazy"), 1)),
            ("possible-destination", config("must-not-be-selected")),
            ("reporting-target", config("reporting-target")),
        ],
        1,
    );
    specs["condition_map"] = json!({
        "missing": {"type": "unit_id", "operator": "in_segment_list", "idType": "userID", "targetValue": "missing-local-list"},
        "member": {"type": "unit_id", "operator": "in_segment_list", "idType": "userID", "targetValue": "members"}
    });
    specs["overrides"] = json!({
        "parent": [
            {"new_config_name": "alias-without-a-spec", "rules": [{"rule_name": "uncertain"}]},
            {"new_config_name": "reporting-target", "rules": [{"rule_name": "fallback"}]}
        ],
        "alias-without-a-spec": [{"new_config_name": "possible-destination", "rules": [{"rule_name": "remote-route"}]}]
    });
    specs["override_rules"] = json!({
        "uncertain": rule("uncertain", &["missing"], None),
        "fallback": rule("fallback", &[], None),
        "remote-route": rule("remote-route", &["member"], None)
    });
    let harness = Harness::with_options(&server, specs, |options| {
        // A custom override adapter conservatively makes an unseen alias a
        // possible concrete target and would bypass the reachability probe.
        options.override_adapter = None;
        options.id_lists_url = Some(format!("{}/resume-ids", server.uri()));
        options.experimental_flags = Some(["remote_id_lists".to_owned()].into());
    })
    .await;

    let value = harness.read(true).await;
    assert_eq!(value.value.get("answer"), Some(&json!("reporting-target")));
    assert!(!value.details.reason.contains("PartialEvaluation"));
    assert_eq!(calls.load(Ordering::SeqCst), 1);
    assert_eq!(
        default.requests(&server).await,
        0,
        "the speculative pending lookup must replan before honoring its cold-default checkpoint"
    );
    harness.assert_final_reporting(&value, false).await;
    harness.sdk.shutdown().await.unwrap();
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn a_suspended_silent_proof_does_not_report_its_cold_experiment_assignment() {
    let server = MockServer::builder().start().await;
    let assignment = Blob::new(json!({"answer": "experiment-default"}));
    let mut parent = config("declared-default");
    parent["rules"] = json!([
        rule("uncertain", &["missing", "assigned"], None),
        rule("ordinary-fallback", &[], None)
    ]);
    let mut specs = dcs([("parent", parent)], 1);
    add_conditions(&mut specs);
    add_cold_assignment(&mut specs, &assignment);
    specs["condition_map"]["missing"] = json!({
        "type": "unit_id", "operator": "in_segment_list", "idType": "userID", "targetValue": "missing-local-list"
    });
    let harness = Harness::with_options(&server, specs, |options| {
        options.override_adapter = None;
        options.experimental_flags = Some(["stop_after_rule_failure".to_owned()].into());
    })
    .await;
    harness.mount_pending_blob(&server, &assignment).await;

    let value = harness.read(true).await;
    assert_eq!(value.value.get("answer"), Some(&json!("declared-default")));
    assert_eq!(value.rule_id, "default");
    assert!(
        value
            .details
            .reason
            .ends_with(":PartialEvaluation:IdListUnavailable")
    );
    assert!(
        value
            .__evaluation
            .as_ref()
            .unwrap()
            .base
            .secondary_exposures
            .is_empty()
    );
    assert_eq!(assignment.requests(&server).await, 1);
    harness.assert_final_reporting(&value, false).await;
    harness.sdk.shutdown().await.unwrap();
}
