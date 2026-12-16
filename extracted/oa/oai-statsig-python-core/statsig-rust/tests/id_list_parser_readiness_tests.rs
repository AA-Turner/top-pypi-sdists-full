#![cfg(feature = "ffi-support")]

use std::sync::Arc;

use serde_json::{Value, json};
use statsig_rust::user::StatsigUserInternal;
use statsig_rust::{
    Statsig, StatsigBootstrapSpecsAdapter, StatsigOptions, StatsigUser, StatsigUserBuilder,
};

// Country lookup is process-wide, so this test must start in its own test binary.
fn country_specs() -> Value {
    let mut specs: Value =
        serde_json::from_str(include_str!("data/lazy_id_lists_dcs.json")).unwrap();
    specs["condition_map"]["country"] = json!({
        "type": "ip_based", "field": "country", "operator": "any", "targetValue": ["US"], "idType": "userID"
    });
    specs
}

async fn setup(specs: Value, lazy: bool, flag: Option<&str>) -> (Statsig, StatsigUser) {
    let sdk = Statsig::new(
        "secret-parser-readiness",
        Some(Arc::new(StatsigOptions {
            specs_adapter: Some(Arc::new(StatsigBootstrapSpecsAdapter::new(
                specs.to_string(),
            ))),
            disable_country_lookup: Some(true),
            experimental_flags: flag.map(|f| [f.to_owned()].into()),
            disable_network: Some(true),
            lazy_load_id_lists: Some(lazy),
            ..Default::default()
        })),
    );
    sdk.initialize().await.unwrap();
    let user = StatsigUserBuilder::new_with_user_id("alice")
        .ip(Some("8.8.8.8".into()))
        .build();
    (sdk, user)
}

#[tokio::test]
async fn a_missing_list_does_not_mask_an_unavailable_country_lookup() {
    let mut specs = country_specs();
    specs["dynamic_configs"]["mapped"] = specs["dynamic_configs"]["membership"].clone();
    let rules = specs["dynamic_configs"]["membership"]["rules"]
        .as_array_mut()
        .unwrap();
    let mut country_rule = rules[0].clone();
    country_rule["id"] = json!("country");
    country_rule["conditions"] = json!(["country"]);
    rules.insert(0, country_rule.clone());
    // Mapping resets its rule result before falling back to the caller's spec.
    specs["override_rules"]["country"] = country_rule;
    specs["overrides"]["mapped"] = json!([{
        "new_config_name": "membership", "rules": [{"rule_name": "country", "start_time": 0}]
    }]);
    specs["dynamic_configs"]["released"] = specs["dynamic_configs"]["mapped"].clone();
    specs["override_rules"]["listed"] = specs["dynamic_configs"]["released"]["rules"][0].take();
    specs["dynamic_configs"]["released"]["rules"] = json!([]);
    specs["overrides"]["released"] =
        json!([{"new_config_name":"alias","rules":[{"rule_name":"listed"}]}]);
    specs["overrides"]["alias"] =
        json!([{"new_config_name":"deleted","rules":[{"rule_name":"country"}]}]);

    let (sdk, user) = setup(specs, false, None).await;
    let internal = StatsigUserInternal::new(&user, Some(&sdk));
    for config in ["membership", "mapped"] {
        sdk.use_typed_config(&internal, config, Default::default(), |raw, source, _| {
            assert_eq!(
                raw.details.reason,
                "CountryLookupNotLoaded:Recognized:PartialEvaluation:IdListUnavailable",
                "{config}"
            );
            assert!(!raw.is_usable_for_typed_config(source));
        });
    }
    // The parser was never needed to serve this release: the other destination was deleted.
    sdk.use_typed_config(
        &internal,
        "released",
        Default::default(),
        |raw, source, _| {
            assert!(
                raw.is_usable_for_typed_config(source),
                "{}",
                raw.details.reason
            );
        },
    );
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn a_ruled_out_list_preserves_a_later_country_lookup_failure() {
    let mut specs = country_specs();
    specs["condition_map"]["bob"] =
        json!({"type": "unit_id", "operator": "any", "targetValue": ["bob"], "idType": "userID"});
    specs["condition_map"]["public"] = json!({"type": "public", "idType": "userID"});
    let rules = specs["dynamic_configs"]["membership"]["rules"]
        .as_array_mut()
        .unwrap();
    rules[0]["conditions"] = json!(["member", "bob"]);
    for id in ["country", "public"] {
        let mut rule = rules[0].clone();
        rule["conditions"] = json!([id]);
        rule["id"] = json!(id);
        rules.push(rule);
    }
    // The second config checks country only in the already-failed first rule.
    let mut dead = specs["dynamic_configs"]["membership"].clone();
    dead["name"] = json!("dead");
    dead["rules"][0]["conditions"] = json!(["member", "bob", "country"]);
    dead["rules"].as_array_mut().unwrap().remove(1);
    specs["dynamic_configs"]["dead"] = dead;

    for flag in [
        None,
        Some("skip_pure_failed_rule_conditions"),
        Some("stop_after_rule_failure"),
    ] {
        let (sdk, user) = setup(specs.clone(), true, flag).await;
        for name in ["membership", "dead"] {
            let skipped = name == "dead" && flag.is_some();
            let config = sdk.get_dynamic_config(&user, name);
            assert_eq!(config.rule_id, "public");
            assert_eq!(config.get_opt::<bool>("member"), Some(true));
            if skipped {
                assert!(config.details.reason.ends_with(":Recognized"));
                assert!(!config.details.reason.contains("CountryLookupNotLoaded"));
            } else {
                assert_eq!(config.details.reason, "CountryLookupNotLoaded:Recognized");
            }
            sdk.use_typed_config(
                &StatsigUserInternal::new(&user, Some(&sdk)),
                name,
                Default::default(),
                |raw, source, _| assert_eq!(raw.is_usable_for_typed_config(source), skipped),
            );
        }
        sdk.shutdown().await.unwrap();
    }
}
