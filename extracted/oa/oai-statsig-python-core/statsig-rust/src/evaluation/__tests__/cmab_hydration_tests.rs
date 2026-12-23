use super::HydrationCmabDraws;
use crate::specs_response::{cmab_types::CMABConfig, spec_types::SpecsResponseFull};
use serde_json::json;
use std::{collections::HashMap, sync::Arc};

fn snapshot(version: u32, salt: &str) -> Arc<SpecsResponseFull> {
    let cmab: CMABConfig = serde_json::from_value(json!({
        "salt": salt, "defaultValue": {}, "idType": "userID", "version": version,
        "enabled": true, "sampleRate": 1.0, "higherIsBetter": true, "config": {},
        "groups": [{"name": "A", "id": "a", "parameterValues": {}},
                   {"name": "B", "id": "b", "parameterValues": {}}]
    }))
    .unwrap();
    Arc::new(SpecsResponseFull {
        cmab_configs: Some(HashMap::from([
            ("first".to_owned(), cmab.clone()),
            ("second".to_owned(), cmab),
        ])),
        ..Default::default()
    })
}

#[test]
fn hydration_replays_each_experiments_draws_in_order() {
    let mut draws = HydrationCmabDraws::default();
    draws.prepare(&snapshot(1, "salt"));
    assert_eq!(draws.draw("first", || 0.1), 0.1);
    assert_eq!(draws.draw("second", || 0.2), 0.2);
    assert_eq!(draws.draw("first", || 0.8), 0.8);

    // Hydration replaces the snapshot, but unchanged experiment definitions
    // retain their individual draw sequences even when their visits interleave.
    draws.prepare(&snapshot(1, "salt"));
    assert_eq!(draws.draw("second", || panic!("redrawn")), 0.2);
    assert_eq!(draws.draw("first", || panic!("redrawn")), 0.1);
    assert_eq!(draws.draw("first", || panic!("redrawn")), 0.8);
    assert_eq!(draws.draw("first", || 0.4), 0.4);

    draws.prepare(&snapshot(1, "salt"));
    for value in [0.1, 0.8, 0.4] {
        assert_eq!(draws.draw("first", || panic!("redrawn")), value);
    }
}

#[test]
fn hydration_drops_draws_when_the_experiment_definition_changes() {
    let mut draws = HydrationCmabDraws::default();
    draws.prepare(&snapshot(1, "salt"));
    draws.draw("first", || 0.1);
    draws.draw("second", || 0.2);

    let mut changed = snapshot(1, "salt");
    Arc::get_mut(&mut changed)
        .unwrap()
        .cmab_configs
        .as_mut()
        .unwrap()
        .get_mut("first")
        .unwrap()
        .salt = "changed-without-version-bump".to_owned();
    draws.prepare(&changed);
    assert_eq!(draws.draw("first", || 0.7), 0.7);
    assert_eq!(
        draws.draw("second", || panic!("unchanged experiment redrawn")),
        0.2
    );

    draws.prepare(&snapshot(2, "salt"));
    assert_eq!(draws.draw("first", || 0.9), 0.9);
    draws.prepare(&Arc::new(SpecsResponseFull::default()));
    draws.prepare(&snapshot(2, "salt"));
    assert_eq!(draws.draw("first", || 0.3), 0.3);
}
