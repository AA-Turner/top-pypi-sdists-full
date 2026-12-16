use std::sync::Arc;

use serde_json::{Value, json};
use statsig_rust::{
    Statsig, StatsigBootstrapSpecsAdapter, StatsigOptions, StatsigUser, StatsigUserBuilder,
};

const REASON: &str = ":PartialEvaluation:IdListUnavailable";

fn rule(id: &str, condition: &str, percent: u8, value: Value) -> Value {
    json!({"name": id, "id": id, "idType": "userID", "passPercentage": percent,
           "conditions": [condition], "returnValue": value})
}

fn gate(name: &str, default: bool, rules: Vec<Value>) -> Value {
    json!({"name": name, "type": "feature_gate", "entity": "feature_gate", "idType": "userID",
           "enabled": true, "salt": name, "defaultValue": default, "rules": rules})
}

async fn setup(configure: impl FnOnce(&mut Value)) -> Statsig {
    setup_with_options(
        configure,
        StatsigOptions {
            disable_network: Some(true),
            ..Default::default()
        },
    )
    .await
}

async fn setup_with_options(
    configure: impl FnOnce(&mut Value),
    options: StatsigOptions,
) -> Statsig {
    let allow = rule("allow", "everyone", 100, json!(true));
    let deny_listed = rule("deny listed users", "listed", 0, json!(true));
    let mut specs = json!({
        "feature_gates": {
            "deny_then_allow": gate("deny_then_allow", false, vec![deny_listed, allow]),
            "exclude": gate("exclude", false, vec![rule("not listed", "not_listed", 100, json!(true))]),
            "default_on": gate("default_on", true, vec![rule("turn off", "not_listed", 100, json!(false))])
        },
        "dynamic_configs": {"limits": {
            "name": "limits", "type": "dynamic_config", "entity": "dynamic_config", "idType": "userID",
            "enabled": true, "salt": "limits", "version": 17, "servedVersion": 16,
            "defaultValue": {"limit": 5}, "rules": [
                rule("not excluded", "fails_exclude", 100, json!({"limit": 70})),
                rule("allow", "everyone", 100, json!({"limit": 100}))
            ]
        }},
        "condition_map": {
            "listed": {"type": "unit_id", "operator": "in_segment_list", "idType": "userID", "targetValue": "blocklist"},
            "not_listed": {"type": "unit_id", "operator": "not_in_segment_list", "idType": "userID", "targetValue": "blocklist"},
            "fails_exclude": {"type": "fail_gate", "targetValue": "exclude", "idType": "userID"},
            "everyone": {"type": "public", "idType": "userID"}
        },
        "layer_configs": {}, "experiment_to_layer": {}, "has_updates": true, "time": 100
    });
    configure(&mut specs);
    let options = StatsigOptions {
        specs_adapter: Some(Arc::new(StatsigBootstrapSpecsAdapter::new(
            specs.to_string(),
        ))),
        disable_all_logging: Some(true),
        ..options
    };
    let sdk = Statsig::new("secret-missing-list-test", Some(Arc::new(options)));
    sdk.initialize().await.unwrap();
    sdk
}

#[tokio::test]
async fn uncertain_higher_priority_rule_returns_the_requested_specs_own_default() {
    let sdk = setup(|_| {}).await;
    let user = StatsigUser::with_user_id("alice");
    let limits = sdk.get_dynamic_config(&user, "limits");
    assert_eq!(json!(limits.value), json!({"limit": 5}));
    assert_eq!(limits.rule_id, "default");
    assert_eq!(limits.details.version, Some(17));
    assert_eq!(limits.details.served_version, Some(16));
    assert!(limits.details.reason.ends_with(REASON));

    for (gate, default) in [("default_on", true), ("deny_then_allow", false)] {
        let result = sdk.get_feature_gate(&user, gate);
        assert_eq!(result.value, default, "{gate}");
        assert!(result.details.reason.ends_with(REASON), "{gate}");
    }
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn async_dynamic_configs_preserve_required_and_ruled_out_missing_list_behavior() {
    for uncertain in [true, false] {
        let sdk = setup_with_options(
            |specs| {
                if !uncertain {
                    specs["dynamic_configs"]["limits"]["rules"][0]["conditions"] =
                        json!(["listed", "not_listed"]);
                }
            },
            StatsigOptions {
                enable_lazy_load_dc_to_lazy_load: Some(true),
                disable_network: Some(true),
                ..Default::default()
            },
        )
        .await;
        let user = StatsigUser::with_user_id("alice");
        let sync = sdk.get_dynamic_config(&user, "limits");
        let asynchronous = sdk.get_dynamic_config_async(&user, "limits").await;
        assert_eq!(asynchronous.value, sync.value);
        assert_eq!(asynchronous.rule_id, sync.rule_id);
        assert_eq!(asynchronous.details.reason, sync.details.reason);
        assert_eq!(
            asynchronous.get_opt::<i64>("limit"),
            Some(if uncertain { 5 } else { 100 })
        );
        assert_eq!(asynchronous.details.reason.ends_with(REASON), uncertain);
        #[cfg(feature = "ffi-support")]
        sdk.use_raw_dynamic_config_with_options_async(&user, "limits", Default::default(), |raw| {
            assert_eq!(
                json!(raw.value.unwrap().get_json().unwrap()),
                json!(asynchronous.value)
            );
            assert_eq!(raw.details.reason, asynchronous.details.reason);
        })
        .await;
        sdk.shutdown().await.unwrap();
    }
}

fn user_in(country: &str) -> StatsigUser {
    StatsigUserBuilder::new_with_user_id("alice")
        .country(Some(country.into()))
        .build()
}

fn country_is(country: &str) -> Value {
    json!({
        "type": "user_field", "field": "country", "operator": "any", "targetValue": [country],
        "idType": "userID"
    })
}

#[tokio::test]
async fn opposite_membership_checks_in_one_rule_never_match() {
    for checks in [
        ["listed", "not_listed"],
        ["passes", "fails_exclude"],
        ["fails_exclude", "passes"],
    ] {
        let sdk = setup(|s| {
            s["condition_map"]["passes"] =
                json!({"type":"pass_gate", "targetValue":"exclude", "idType":"userID"});
            s["dynamic_configs"]["limits"]["rules"][0]["conditions"] = json!(checks);
        })
        .await;
        let config = sdk.get_dynamic_config(&StatsigUser::with_user_id("alice"), "limits");
        assert_eq!(config.get_opt::<i64>("limit"), Some(100));
        assert!(config.details.reason.ends_with(":Recognized"));
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn a_known_false_condition_rules_out_a_missing_list_in_either_order() {
    let sdk = setup(|specs| {
        specs["condition_map"]["us"] = country_is("US");
        specs["condition_map"]["ca"] = country_is("CA");
        for (name, conditions) in [
            ("country_first", ["us", "not_listed"]),
            ("nested_list_first", ["fails_exclude", "us"]),
        ] {
            let mut config = specs["dynamic_configs"]["limits"].clone();
            config["rules"][0]["conditions"] = json!(conditions);
            config["rules"][1] = rule("Canada", "ca", 100, json!({"limit": 100}));
            specs["dynamic_configs"][name] = config;
        }
    })
    .await;

    for name in ["country_first", "nested_list_first"] {
        let ca = sdk.get_dynamic_config(&user_in("CA"), name);
        assert_eq!(ca.get_opt::<i64>("limit"), Some(100), "{name}");
        assert_eq!(ca.rule_id, "Canada");
        assert!(!ca.details.reason.contains("PartialEvaluation"));

        let us = sdk.get_dynamic_config(&user_in("US"), name);
        assert_eq!(us.get_opt::<i64>("limit"), Some(5), "{name}");
        assert_eq!(us.rule_id, "default");
        assert!(us.details.reason.ends_with(REASON));
    }
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn failed_rule_skip_preserves_missing_list_recovery() {
    for switches in [
        vec![],
        vec!["skip_pure_failed_rule_conditions"],
        vec!["stop_after_rule_failure"],
    ] {
        let sdk = setup_with_options(
            |specs| {
                specs["condition_map"]["us"] = country_is("US");
                for (name, conditions) in [
                    ("miss_before", ["fails_exclude", "us", "us", "us"]),
                    ("miss_after", ["us", "us", "us", "fails_exclude"]),
                    ("direct", ["us", "us", "listed", "us"]),
                ] {
                    let mut config = specs["dynamic_configs"]["limits"].clone();
                    config["name"] = json!(name);
                    config["rules"][0]["conditions"] = json!(conditions);
                    specs["dynamic_configs"][name] = config;
                }
            },
            StatsigOptions {
                experimental_flags: Some(switches.iter().map(|s| (*s).to_owned()).collect()),
                disable_network: Some(true),
                ..Default::default()
            },
        )
        .await;
        for name in ["miss_before", "miss_after", "direct"] {
            // A definite failure must still permit the fallback. An unknown
            // membership followed by true comparisons must keep the default.
            let ca = sdk.get_dynamic_config(&user_in("CA"), name);
            assert_eq!(ca.get_opt::<i64>("limit"), Some(100), "{name} {switches:?}");
            assert_eq!(ca.rule_id, "allow");
            assert!(ca.details.reason.ends_with(":Recognized"));
            let us = sdk.get_dynamic_config(&user_in("US"), name);
            assert_eq!(us.get_opt::<i64>("limit"), Some(5), "{name} {switches:?}");
            assert_eq!(us.rule_id, "default");
            assert!(us.details.reason.ends_with(REASON));
        }
        sdk.shutdown().await.unwrap();
    }
}

fn add_segment(specs: &mut Value, name: &str, rules: Vec<Value>) {
    let mut segment = gate(name, false, rules);
    segment["entity"] = json!("segment");
    specs["feature_gates"][name] = segment;

    for (parent, op) in [("members", "pass_gate"), ("nonmembers", "fail_gate")] {
        specs["condition_map"][parent] =
            json!({ "type": op, "targetValue": name, "idType": "userID" });
        specs["feature_gates"][parent] =
            gate(parent, false, vec![rule("match", parent, 100, json!(true))]);
    }
}

#[tokio::test]
async fn a_failed_lazy_load_preserves_exposures_before_and_after_the_miss() {
    let sdk = setup_with_options(
        |specs| {
            let mut child = gate("child", false, vec![]);
            child["version"] = json!(41);
            specs["feature_gates"]["child"] = child;
            specs["condition_map"]["child"] =
                json!({"type": "pass_gate", "targetValue": "child", "idType": "userID"});
            specs["feature_gates"]["paid"] = gate("paid", true, vec![]);
            specs["condition_map"]["paid"] =
                json!({"type": "pass_gate", "targetValue": "paid", "idType": "userID"});

            let config = &mut specs["dynamic_configs"]["limits"];
            config["version"] = Value::Null;
            config["rules"][0]["conditions"] = json!(["child", "fails_exclude"]);
            config["rules"][1]["conditions"] = json!(["paid"]);
        },
        StatsigOptions {
            disable_network: Some(true),
            lazy_load_id_lists: Some(true),
            ..Default::default()
        },
    )
    .await;

    let config = sdk.get_dynamic_config(&StatsigUser::with_user_id("alice"), "limits");
    assert_eq!(config.get_opt::<i64>("limit"), Some(100));
    assert_eq!(config.rule_id, "allow");
    assert_eq!(config.details.version, Some(41));
    assert_eq!(config.details.served_version, Some(16));
    assert!(config.details.reason.ends_with(":Recognized"));
    let exposures = config.__evaluation.unwrap().base.secondary_exposures;
    let names: Vec<_> = exposures.iter().map(|e| e.gate.as_str()).collect();
    assert_eq!(names, ["child", "exclude", "paid"]);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn checking_later_rules_does_not_add_or_drop_experiment_callbacks() {
    use statsig_rust::sdk_event_emitter::SdkEvent;
    use std::sync::atomic::{AtomicUsize, Ordering};

    for (first_condition, expected_callbacks) in [("listed", 1), ("not_listed", 0), ("via_gate", 0)]
    {
        let sdk = setup(|s| {
            let experiment = &mut s["dynamic_configs"]["limits"];
            let mut treatment = rule("treatment", "everyone", 100, json!({}));
            treatment["groupName"] = json!("Treatment");
            treatment["isExperimentGroup"] = json!(true);
            experiment["rules"] = json!([treatment]);
            s["condition_map"]["in-treatment"] = json!({
                "type": "experiment_group", "field": "limits", "operator": "any",
                "idType": "userID", "targetValue": ["Treatment"]
            });
            // The inner gate's public rule matches, so the outer experiment should be skipped.
            s["feature_gates"]["inner"] = gate("inner", false, vec![
                rule("list", "listed", 100, json!(true)), rule("released", "everyone", 100, json!(true))
            ]);
            s["condition_map"]["via_gate"] = json!({"type": "pass_gate", "targetValue": "inner", "idType": "userID"});
            let first = rule("list", first_condition, 100, json!(true));
            let second = rule("experiment", "in-treatment", 100, json!(true));
            s["override_rules"] = json!({"list": first, "experiment": second});
            s["feature_gates"]["released"] = gate("released", true, vec![]);
            s["overrides"]["mapped"] = json!([{
                "new_config_name": "released", "rules": [{"rule_name": "list"}, {"rule_name": "experiment"}]
            }]);
            add_segment(s, "segment:eligible", vec![first, second]);
        })
        .await;
        let callbacks = Arc::new(AtomicUsize::new(0));
        let recorded = Arc::clone(&callbacks);
        sdk.subscribe(SdkEvent::EXPERIMENT_EVALUATED, move |_| {
            recorded.fetch_add(1, Ordering::Relaxed);
        });
        for gate in ["members", "mapped"] {
            let result = sdk.get_feature_gate(&StatsigUser::with_user_id("alice"), gate);
            assert!(
                result.value && result.details.reason.ends_with(":Recognized"),
                "{gate}"
            );
            assert_eq!(
                callbacks.swap(0, Ordering::Relaxed),
                expected_callbacks,
                "{gate}: {first_condition}"
            );
        }
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn inactive_mapping_does_not_change_segment_membership() {
    let sdk = setup(|specs| {
        specs["condition_map"]["us"] = country_is("US");
        add_segment(
            specs,
            "segment:special",
            vec![
                rule("uploaded members", "listed", 100, json!(true)),
                rule("US members", "us", 100, json!(true)),
            ],
        );
        specs["override_rules"]["inactive"] = rule("inactive", "listed", 0, json!(true));
        specs["overrides"]["segment:special"] = json!([{
            "new_config_name": "exclude", "rules": [{"rule_name": "inactive", "start_time": 0}]
        }]);
    })
    .await;
    for (name, expected_in_us) in [("members", true), ("nonmembers", false)] {
        let us = sdk.get_feature_gate(&user_in("US"), name);
        assert_eq!(us.value, expected_in_us, "{name}");
        assert!(!us.details.reason.contains("PartialEvaluation"));
        let ca = sdk.get_feature_gate(&user_in("CA"), name);
        assert!(!ca.value, "{name}");
        assert!(ca.details.reason.ends_with(REASON));
    }
    sdk.shutdown().await.unwrap();
}

async fn serve_segment_lists() -> wiremock::MockServer {
    use wiremock::{
        Mock, MockServer, ResponseTemplate,
        matchers::{method, path},
    };
    let server = MockServer::start().await;
    let alice_and_bob = "+K9gGyX8O\n+gbY32PzS\n"; // base64 SHA-256 prefixes
    let mut manifest = json!({});
    for (name, contents) in [("blocklist", alice_and_bob), ("unlisted", "")] {
        manifest[name] = json!({
            "name": name, "fileID": name, "creationTime": 1,
            "url": format!("{}/{name}", server.uri()), "size": contents.len(),
        });
        Mock::given(method("GET"))
            .and(path(format!("/{name}")))
            .respond_with(ResponseTemplate::new(200).set_body_string(contents))
            .mount(&server)
            .await;
    }
    Mock::given(method("POST"))
        .and(path("/manifest"))
        .respond_with(ResponseTemplate::new(200).set_body_json(manifest))
        .mount(&server)
        .await;
    server
}

async fn segment_sdk(percent: u8, list: &str, manifest_url: &str) -> Statsig {
    let options = StatsigOptions {
        id_lists_url: Some(manifest_url.into()),
        ..Default::default()
    };
    setup_with_options(
        |specs| {
            specs["condition_map"]["listed"]["targetValue"] = json!(list);
            specs["condition_map"]["us"] = country_is("US");
            add_segment(
                specs,
                "segment:beta",
                vec![
                    rule("uploaded", "listed", percent, json!(true)),
                    rule("allow US", "us", 100, json!(true)),
                ],
            );
        },
        options,
    )
    .await
}

#[tokio::test]
async fn missing_membership_agrees_with_on_and_off_list_evaluations() {
    let server = serve_segment_lists().await;
    let manifest = format!("{}/manifest", server.uri());
    for percent in [0, 50] {
        let on_list = segment_sdk(percent, "blocklist", &manifest).await;
        let off_list = segment_sdk(percent, "unlisted", &manifest).await;
        let no_list = segment_sdk(percent, "absent", &manifest).await;
        for (id, country) in [
            ("bob", "US"),
            ("bob", "CA"),
            ("alice", "US"),
            ("alice", "CA"),
        ] {
            let user = StatsigUserBuilder::new_with_user_id(id)
                .country(Some(country.into()))
                .build();
            for gate in ["members", "nonmembers"] {
                let on = on_list.get_feature_gate(&user, gate);
                let off = off_list.get_feature_gate(&user, gate);
                let missing = no_list.get_feature_gate(&user, gate);
                assert!(
                    on.details.reason.ends_with(":Recognized")
                        && off.details.reason.ends_with(":Recognized")
                );
                let (expected, reason) = if on.value == off.value {
                    (on.value, ":Recognized")
                } else {
                    (false, REASON)
                };
                assert!(
                    missing.value == expected && missing.details.reason.ends_with(reason),
                    "{id}/{country}/{percent}%/{gate}: on={}, off={}, missing={} ({})",
                    on.value,
                    off.value,
                    missing.value,
                    missing.details.reason
                );
            }
        }
        for sdk in [on_list, off_list, no_list] {
            sdk.shutdown().await.unwrap();
        }
    }
}

#[tokio::test]
async fn a_missing_exclusion_can_shadow_a_second_missing_list() {
    let sdk = setup(|specs| {
        specs["condition_map"]["invited"] = json!({
            "type": "unit_id", "operator": "in_segment_list", "targetValue": "invitees", "idType": "userID"
        });
        add_segment(specs, "segment:invites", vec![
            rule("deny listed", "listed", 0, json!(true)),
            rule("allow invited", "invited", 100, json!(true)),
            rule("open", "everyone", 100, json!(true)),
        ]);
    }).await;
    let access = sdk.get_feature_gate(&user_in("US"), "members");
    assert!(!access.value);
    assert!(access.details.reason.ends_with(REASON));
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn only_complementary_rules_for_the_same_lookup_guarantee_membership() {
    let mut user = StatsigUser::with_user_id("alice");
    user.set_custom_ids(std::collections::HashMap::from([("deviceID", "tablet")]));
    for (list, id_type, extra_condition, guaranteed) in [
        ("blocklist", "userID", false, true),
        ("another_list", "userID", false, false),
        ("blocklist", "deviceID", false, false),
        ("blocklist", "userID", true, false),
    ] {
        let sdk = setup(|specs| {
            specs["condition_map"]["not_listed"]["targetValue"] = json!(list);
            specs["condition_map"]["not_listed"]["idType"] = json!(id_type);
            let mut listed = rule("members", "listed", 100, json!(true));
            // Repeating the check still leaves only one unknown: membership in blocklist.
            listed["conditions"] = json!(["listed", "listed"]);
            let mut outside = rule("nonmembers", "not_listed", 100, json!(true));
            if extra_condition {
                outside["conditions"] = json!(["not_listed", "invited"]);
                let mut invited = specs["condition_map"]["listed"].clone();
                invited["targetValue"] = json!("invites");
                specs["condition_map"]["invited"] = invited;
            }
            add_segment(specs, "segment:covered", vec![listed, outside]);
        })
        .await;
        let result = sdk.get_feature_gate(&user, "members");
        assert_eq!(
            result.value, guaranteed,
            "{list}/{id_type}/{extra_condition}: {}",
            result.details.reason
        );
        assert!(
            result
                .details
                .reason
                .ends_with(if guaranteed { ":Recognized" } else { REASON })
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn only_the_unresolved_conditions_matter_on_fallthrough() {
    let sdk = setup(|specs| {
        specs["condition_map"]["us"] = country_is("US");
        let mut listed_us = rule("listed US", "listed", 100, json!(true));
        listed_us["conditions"] = json!(["listed", "us"]);
        let unlisted = rule("unlisted", "not_listed", 100, json!(true));
        add_segment(specs, "segment:covered", vec![listed_us, unlisted]);
    })
    .await;

    // A US user who didn't match the first rule must be unlisted. For a
    // Canadian, the first rule could have failed solely on country.
    let us = sdk.get_feature_gate(&user_in("US"), "members");
    assert!(us.value, "{}", us.details.reason);
    assert!(us.details.reason.ends_with(":Recognized"));
    let ca = sdk.get_feature_gate(&user_in("CA"), "members");
    assert!(!ca.value);
    assert!(ca.details.reason.ends_with(REASON));
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn repeating_a_list_is_decisive_only_if_the_earlier_rule_shadows_the_later_one() {
    for (deny_if, allow_if, shadowed) in [
        (json!(["listed"]), json!(["listed"]), true),
        (json!(["listed"]), json!(["invited", "listed"]), true),
        (json!(["listed", "invited"]), json!(["listed"]), false),
    ] {
        let sdk = setup(|specs| {
            let mut invited = specs["condition_map"]["listed"].clone();
            invited["targetValue"] = json!("invitees");
            specs["condition_map"]["invited"] = invited;
            let mut deny = rule("deny", "listed", 0, json!(true));
            deny["conditions"] = deny_if;
            let mut allow = rule("allow", "listed", 100, json!(true));
            allow["conditions"] = allow_if;
            add_segment(specs, "segment:invites", vec![deny, allow]);
        })
        .await;

        let outside = sdk.get_feature_gate(&StatsigUser::with_user_id("alice"), "nonmembers");
        assert_eq!(outside.value, shadowed, "{}", outside.details.reason);
        assert!(
            outside
                .details
                .reason
                .ends_with(if shadowed { ":Recognized" } else { REASON })
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn an_active_mapping_needs_its_list_even_if_the_original_rules_are_decidable() {
    let sdk = setup(|specs| {
        let mut original = specs["dynamic_configs"]["limits"].clone();
        original["rules"][0]["conditions"] = json!(["everyone"]);
        specs["dynamic_configs"]["original"] = original;
        specs["override_rules"]["active"] = rule("active", "listed", 100, json!(true));
        specs["overrides"]["original"] = json!([{
            "new_config_name": "limits", "rules": [{"rule_name": "active", "start_time": 0}]
        }]);
    })
    .await;

    let unresolved = sdk.get_dynamic_config(&StatsigUser::with_user_id("alice"), "original");
    assert_eq!(unresolved.get_opt::<i64>("limit"), Some(5));
    assert!(unresolved.details.reason.ends_with(REASON));
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn a_missing_mapping_target_only_matters_if_an_override_can_supply_it() {
    let sdk = setup(|specs| {
        specs["dynamic_configs"]["limits"]["rules"] =
            json!([rule("released", "everyone", 100, json!({"limit": 100}))]);
        specs["override_rules"]["phase"] = rule("phase", "listed", 100, json!(true));
        specs["overrides"]["limits"] = json!([{
            "new_config_name": "pending", "rules": [{"rule_name": "phase"}]
        }]);
    })
    .await;
    let user = StatsigUser::with_user_id("alice");
    sdk.override_dynamic_config("pending", [("limit".into(), json!(20))].into(), Some("bob"));
    let released = sdk.get_dynamic_config(&user, "limits");
    assert_eq!(released.get_opt::<i64>("limit"), Some(100));
    assert!(released.details.reason.ends_with(":Recognized"));

    let bob = sdk.get_dynamic_config(&StatsigUser::with_user_id("bob"), "limits");
    assert_eq!(bob.get_opt::<i64>("limit"), Some(5));
    assert!(bob.details.reason.ends_with(REASON));

    sdk.override_dynamic_config("pending", [("limit".into(), json!(20))].into(), None);
    let uncertain = sdk.get_dynamic_config(&user, "limits");
    assert_eq!(uncertain.get_opt::<i64>("limit"), Some(5));
    assert!(uncertain.details.reason.ends_with(REASON));
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn only_an_active_release_alias_targeting_the_user_needs_the_list() {
    for (start, country, expected, reason) in [
        (i64::MAX, "CA", 100, ":Recognized"),
        (0, "US", 100, ":Recognized"),
        (0, "CA", 5, REASON),
    ] {
        let sdk = setup(|s| {
            s["dynamic_configs"]["replacement"] = s["dynamic_configs"]["limits"].clone();
            s["dynamic_configs"]["replacement"]["rules"] = json!([]);
            s["dynamic_configs"]["replacement"]["defaultValue"] = json!({"limit":20});
            s["dynamic_configs"]["limits"]["rules"] =
                json!([rule("released", "everyone", 100, json!({"limit":100}))]);
            s["override_rules"]["listed"] = rule("listed", "listed", 100, json!(true));
            s["condition_map"]["ca"] = country_is("CA");
            s["override_rules"]["regional"] = rule("regional", "ca", 100, json!(true));
            s["overrides"] = json!({
                "limits": [{"new_config_name": "alias", "rules": [{"rule_name": "listed"}]}],
                "alias": [{"new_config_name": "replacement", "rules": [{"rule_name": "regional", "start_time": start}]}]
            });
        }).await;
        let result = sdk.get_dynamic_config(&user_in(country), "limits");
        assert_eq!(result.get_opt::<i64>("limit"), Some(expected));
        assert!(
            result.details.reason.ends_with(reason),
            "{}",
            result.details.reason
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn a_missing_list_does_not_make_an_unsupported_config_usable() {
    for split_across_rules in [false, true] {
        let sdk = setup(|specs| {
            specs["condition_map"]["unsupported"] =
                json!({"type": "multi_pass_gate", "idType": "userID", "targetValue": ["exclude"]});
            let rules = &mut specs["dynamic_configs"]["limits"]["rules"];
            if split_across_rules {
                rules[0]["conditions"] = json!(["listed"]);
                rules[1]["conditions"] = json!(["unsupported"]);
            } else {
                rules[0]["conditions"] = json!(["everyone", "unsupported", "listed"]);
            }
        })
        .await;
        let user = StatsigUser::with_user_id("alice");
        let config = sdk.get_dynamic_config(&user, "limits");
        assert!(config.details.reason.ends_with(":Unsupported"));
        assert_eq!(config.get_opt::<i64>("limit"), None);
        #[cfg(feature = "ffi-support")]
        sdk.use_typed_config(
            &statsig_rust::user::StatsigUserInternal::new(&user, Some(&sdk)),
            "limits",
            Default::default(),
            |raw, source, _| assert!(!raw.is_usable_for_typed_config(source)),
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn recovery_preserves_unsupported_from_a_nested_gate() {
    let sdk = setup(|specs| {
        specs["condition_map"]["unsupported"] =
            json!({"type": "multi_pass_gate", "idType": "userID", "targetValue": ["exclude"]});
        // Whether Alice is listed or not, one child reaches its unsupported rule.
        for (child, condition) in [("members", "listed"), ("nonmembers", "not_listed")] {
            specs["feature_gates"][child] = gate(
                child,
                false,
                vec![
                    rule("match", condition, 100, json!(true)),
                    rule("fallback", "unsupported", 100, json!(true)),
                ],
            );
            specs["condition_map"][child] =
                json!({"type": "pass_gate", "targetValue": child, "idType": "userID"});
        }
        specs["condition_map"]["us"] = country_is("US");
        specs["dynamic_configs"]["limits"]["rules"][0]["conditions"] =
            json!(["members", "nonmembers", "us"]);
    })
    .await;
    let config = sdk.get_dynamic_config(&user_in("CA"), "limits");
    assert!(
        config.details.reason.ends_with(":Unsupported"),
        "{}",
        config.details.reason
    );
    assert_eq!(config.get_opt::<i64>("limit"), None);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn unsupported_mapping_with_a_missing_list_keeps_the_released_value() {
    let sdk = setup(|specs| {
        let mut released = specs["dynamic_configs"]["limits"].clone();
        released["name"] = json!("released");
        released["rules"] = json!([rule("allow", "everyone", 100, json!({"limit": 100}))]);
        specs["dynamic_configs"]["released"] = released;
        specs["condition_map"]["unsupported"] =
            json!({"type": "multi_pass_gate", "idType": "userID", "targetValue": ["exclude"]});
        let mut phase = rule("phase", "everyone", 100, json!(true));
        phase["conditions"] = json!(["everyone", "unsupported", "listed"]);
        specs["override_rules"]["phase"] = phase;
        specs["overrides"]["released"] = json!([{
            "new_config_name": "limits", "rules": [{"rule_name": "phase"}]
        }]);
    })
    .await;

    let result = sdk.get_dynamic_config(&StatsigUser::with_user_id("alice"), "released");
    assert_eq!(result.get_opt::<i64>("limit"), Some(100));
    assert!(result.details.reason.ends_with(":Recognized"));
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn only_an_active_catch_all_makes_the_pending_config_certain() {
    let sdk = setup(|specs| {
        specs["dynamic_configs"]["limits"]["rules"] = json!([]);
        let mut pending = specs["dynamic_configs"]["limits"].clone();
        pending["name"] = json!("pending");
        pending["defaultValue"] = json!({"limit": 20});
        specs["dynamic_configs"]["pending"] = pending;
        specs["override_rules"]["phase"] = rule("phase", "listed", 100, json!(true));
        specs["override_rules"]["all"] = rule("all", "everyone", 100, json!(true));

        for (name, start) in [("active", 0), ("scheduled", i64::MAX)] {
            let mut config = specs["dynamic_configs"]["limits"].clone();
            config["name"] = json!(name);
            specs["dynamic_configs"][name] = config;
            specs["overrides"][name] = json!([{
                "new_config_name": "pending",
                "rules": [{"rule_name": "phase"}, {"rule_name": "all", "start_time": start}]
            }]);
        }
    })
    .await;

    let user = StatsigUser::with_user_id("alice");
    let active = sdk.get_dynamic_config(&user, "active");
    assert_eq!(active.get_opt::<i64>("limit"), Some(20));
    assert!(active.details.reason.ends_with(":Recognized"));

    let scheduled = sdk.get_dynamic_config(&user, "scheduled");
    assert_eq!(scheduled.get_opt::<i64>("limit"), Some(5));
    assert!(scheduled.details.reason.ends_with(REASON));
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn replay_must_agree_with_reported_cmab_group() {
    use statsig_rust::sdk_event_emitter::SdkEvent;
    use std::sync::Mutex;
    let sdk = setup(|s| {
        s["cmab_configs"]["dice"] = json!({
            "salt":"dice", "defaultValue":{}, "idType":"userID", "version":1, "enabled":true,
            "sampleRate":1.0, "higherIsBetter":true, "config": {},
            "groups":[{"name":"A","id":"a","parameterValues":{}},{"name":"B","id":"b","parameterValues":{}}]
        });
        s["condition_map"]["us"] = country_is("US");
        s["condition_map"]["picked-a"] = json!({
            "type": "experiment_group", "field": "dice", "operator": "any",
            "targetValue": ["A"], "idType": "userID"
        });
        let mut us_on_list = rule("us-on-list", "us", 100, json!(false));
        us_on_list["conditions"] = json!(["us", "listed"]);
        let picked_a = rule("picked-a", "picked-a", 100, json!(true));
        s["feature_gates"]["gate"] = gate("gate", false, vec![us_on_list, picked_a]);
    })
    .await;
    let reported = Arc::new(Mutex::new(None));
    let callback = reported.clone();
    sdk.subscribe(SdkEvent::EXPERIMENT_EVALUATED, move |evt| {
        if let SdkEvent::ExperimentEvaluated {
            experiment_name: "dice",
            group_name,
            ..
        } = evt
        {
            *callback.lock().unwrap() = Some(group_name.unwrap().to_owned());
        }
    });
    let user = StatsigUser::with_user_id("alice");
    for _ in 0..32 {
        let gate = sdk.get_feature_gate(&user, "gate");
        let actual = reported.lock().unwrap().take().unwrap();
        assert_eq!(gate.value, actual == "A");
    }
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn only_redundant_invalid_conditions_can_be_skipped() {
    let conditions = [
        json!({"type": "unit_id", "idType": "userID"}),
        json!({"type": "unit_id", "operator": "unknown", "idType": "userID"}),
        json!({"type": "unknown", "operator": "eq", "idType": "userID"}),
        json!({"type": "current_time", "operator": "in_cron_window", "targetValue": "invalid", "idType": "userID"}),
        json!({"type": "unit_id", "operator": "in_cron_window", "targetValue": "0 22 * * *|43200", "idType": "userID"}),
    ];
    for flag in [
        None,
        Some("skip_pure_failed_rule_conditions"),
        Some("stop_after_rule_failure"),
    ] {
        let sdk = setup_with_options(
            |specs| {
                specs["condition_map"]["never"] = json!({
                    "type": "unit_id", "operator": "eq", "targetValue": "bob", "idType": "userID"
                });
                // A missing reference cannot be classified as a comparison.
                let mut first = rule("first", "never", 100, json!(true));
                first["conditions"] = json!(["never", "absent"]);
                specs["feature_gates"]["missing_ref"] = gate("missing_ref", false, vec![first]);
                for (i, cond) in conditions.iter().enumerate() {
                    let key = format!("invalid_{i}");
                    specs["condition_map"][&key] = cond.clone();
                    for (prefix, checks) in [
                        ("live", json!([key])),
                        ("dead", json!(["never", key])),
                        ("recover", json!(["listed", "never", key])),
                    ] {
                        let name = format!("{prefix}_{i}");
                        let mut first = rule("first", &key, 100, json!(true));
                        first["conditions"] = checks;
                        let later = rule("later", "everyone", 100, json!(true));
                        specs["feature_gates"][&name] = gate(&name, false, vec![first, later]);
                    }
                }
            },
            StatsigOptions {
                disable_network: Some(true),
                experimental_flags: flag.map(|f| [f.to_owned()].into()),
                ..Default::default()
            },
        )
        .await;
        let user = StatsigUser::with_user_id("alice");
        let missing = sdk.get_feature_gate(&user, "missing_ref");
        assert!(!missing.value);
        let missing_reason = if flag == Some("stop_after_rule_failure") {
            ":Recognized"
        } else {
            ":Unsupported"
        };
        assert!(missing.details.reason.ends_with(missing_reason));
        for i in 0..conditions.len() {
            for prefix in ["live", "dead", "recover"] {
                let name = format!("{prefix}_{i}");
                let result = sdk.get_feature_gate(&user, &name);
                let skipped = flag.is_some() && prefix != "live";
                let reason = if skipped {
                    ":Recognized"
                } else {
                    ":Unsupported"
                };
                assert!(
                    result.details.reason.ends_with(reason),
                    "{name}: {}",
                    result.details.reason
                );
                assert_eq!(result.value, skipped, "{name}");
                if skipped {
                    assert_eq!(result.rule_id, "later", "{name}");
                }
            }
        }
        sdk.shutdown().await.unwrap();
    }
}
