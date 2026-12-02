use std::collections::HashSet;

use more_asserts::{assert_gt, assert_lt};
use serde_json::json;
use statsig_rust::{
    StatsigUserDataMap, dyn_value, evaluation::evaluation_types::BaseEvaluation,
    event_logging::exposure_sampling::ExposureSamplingKey, user::user_data::UserData,
};

#[test]
fn test_is_sampled_user_id_only() {
    let mut sampled_count = 0;

    for i in 0..100_000u64 {
        let user_data = UserData {
            user_id: Some(dyn_value!(i)),
            ..Default::default()
        };

        if ExposureSamplingKey::new(None, &user_data, 0, None).is_sampled(Some(100)) {
            sampled_count += 1;
        }
    }

    assert_gt!(sampled_count, 900);
    assert_lt!(sampled_count, 1100);
}

#[test]
fn test_each_custom_id_affects_sampling_key_without_user_id() {
    let mut user = UserData::default();
    // Reuse the map so changing one value doesn't also shuffle iteration order.
    let mut set_id = |name: &str, id: u64| {
        user.custom_ids
            .get_or_insert_default()
            .insert(name.to_string(), dyn_value!(id));
        ExposureSamplingKey::new(None, &user, 0, None)
    };

    let single = set_id("team", 1);
    assert_ne!(single, set_id("team", 2));

    let both = set_id("company", 3);
    let changed_team = set_id("team", 1);
    assert_ne!(both, changed_team);
    assert_ne!(changed_team, set_id("company", 4));
}

#[test]
fn test_duplicate_unit_ids_do_not_cancel_out() {
    let sampled = |id: u64| {
        let user = UserData {
            user_id: Some(dyn_value!(id)),
            custom_ids: Some(StatsigUserDataMap::from([(
                "user_id".to_string(),
                dyn_value!(id),
            )])),
            ..Default::default()
        };
        ExposureSamplingKey::new(None, &user, 0, None).is_sampled(Some(2))
    };

    let first = sampled(0);
    assert!((1..64).any(|id| sampled(id) != first));
}

#[test]
fn test_dedupe_key_is_stable_for_repeated_same_user_input() {
    let user_data = UserData {
        user_id: Some(dyn_value!("user-1")),
        custom_ids: Some(StatsigUserDataMap::from([
            ("companyID".to_string(), dyn_value!("company-a")),
            ("teamID".to_string(), dyn_value!(99)),
        ])),
        ..Default::default()
    };

    let key_a = ExposureSamplingKey::new(
        Some(&fake_evaluation("spec_a", "rule_a")),
        &user_data,
        7,
        Some("companyID"),
    );
    let key_b = ExposureSamplingKey::new(
        Some(&fake_evaluation("spec_a", "rule_a")),
        &user_data,
        7,
        Some("companyID"),
    );

    assert_eq!(key_a, key_b);

    let mut dedupe = HashSet::new();
    assert!(dedupe.insert(key_a));
    assert!(!dedupe.insert(key_b));
}

#[test]
fn test_dedupe_key_changes_when_unit_id_changes_for_experiment_id_type() {
    let mut user_data = UserData {
        user_id: Some(dyn_value!("user-1")),
        custom_ids: Some(StatsigUserDataMap::from([(
            "companyID".to_string(),
            dyn_value!("company-a"),
        )])),
        ..Default::default()
    };

    let key_a = ExposureSamplingKey::new(
        Some(&fake_evaluation("spec_a", "rule_a")),
        &user_data,
        7,
        Some("companyID"),
    );

    let mut updated_custom_ids = user_data.custom_ids.take().unwrap();
    updated_custom_ids.insert("companyID".to_string(), dyn_value!("company-b"));
    user_data.custom_ids = Some(updated_custom_ids);

    let key_b = ExposureSamplingKey::new(
        Some(&fake_evaluation("spec_a", "rule_a")),
        &user_data,
        7,
        Some("companyID"),
    );

    assert_ne!(key_a, key_b);
}

#[test]
fn test_dedupe_key_changes_when_custom_ids_hash_scope_changes() {
    let mut user_data = UserData {
        user_id: Some(dyn_value!("user-1")),
        ..Default::default()
    };

    let key_no_custom = ExposureSamplingKey::new(
        Some(&fake_evaluation("spec_a", "rule_a")),
        &user_data,
        7,
        Some("companyID"),
    );

    user_data.custom_ids = Some(StatsigUserDataMap::from([
        ("companyID".to_string(), dyn_value!("company-a")),
        ("teamID".to_string(), dyn_value!("team-a")),
    ]));

    let key_with_custom = ExposureSamplingKey::new(
        Some(&fake_evaluation("spec_a", "rule_a")),
        &user_data,
        7,
        Some("companyID"),
    );

    assert_ne!(key_no_custom, key_with_custom);
}

fn fake_evaluation(name: &str, rule_id: &str) -> BaseEvaluation {
    serde_json::from_value(json!({
        "name": name,
        "rule_id": rule_id,
        "secondary_exposures": [],
    }))
    .expect("failed to build fake base evaluation")
}
