#![cfg(feature = "testing")]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{Statsig, StatsigUser, sdk_event_emitter::SdkEvent};
use std::{
    sync::{Arc, Mutex},
    time::Duration,
};
use utils::lazy_dynamic_configs::{Blob, SDK_KEY, dcs, mount_dcs, options_for};
use wiremock::MockServer;

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn sync_hydration_preserves_the_selected_cmab_branch() {
    selected_branch_survives_hydration(false).await;
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn async_hydration_preserves_the_selected_cmab_branch() {
    selected_branch_survives_hydration(true).await;
}

async fn selected_branch_survives_hydration(asynchronous: bool) {
    const READS: usize = 128;
    let server = MockServer::start().await;
    let mut specs = dcs([], 1);
    specs["cmab_configs"] = json!({"dice": {
        "salt": "dice", "defaultValue": {}, "idType": "userID", "version": 1,
        "enabled": true, "sampleRate": 1.0, "higherIsBetter": true, "config": {},
        "groups": [{"name": "A", "id": "a", "parameterValues": {}},
                   {"name": "B", "id": "b", "parameterValues": {}}]
    }});
    specs["condition_map"] = json!({"picked-a": {
        "type": "experiment_group", "field": "dice", "operator": "any",
        "targetValue": ["A"], "idType": "userID"
    }});
    let mut cases = Vec::new();
    for index in 0..READS {
        let parent = format!("parent-{index}");
        let leaf = format!("leaf-{index}");
        let blob = Blob::new(json!({"branch": "A", "index": index, "async": asynchronous}));
        blob.mount(&server, Duration::ZERO).await;
        specs["dynamic_configs"][&leaf] = blob.config(Some("lazy"), 1);
        specs["dynamic_configs"][&parent] = json!({
            "type": "dynamic_config", "entity": "dynamic_config", "enabled": true,
            "salt": "parent", "idType": "userID", "version": 1,
            "defaultValue": {"branch": "B"},
            "rules": [{"name": "A", "id": "a", "salt": "a", "idType": "userID",
                "passPercentage": 100, "returnValue": {}, "conditions": ["picked-a"],
                "configDelegate": leaf}]
        });
        cases.push((parent, blob));
    }
    mount_dcs(&server, specs).await;
    let sdk = Arc::new(Statsig::new(SDK_KEY, Some(options_for(&server))));
    sdk.initialize().await.unwrap();
    let reported = Arc::new(Mutex::new(Vec::new()));
    sdk.subscribe(SdkEvent::EXPERIMENT_EVALUATED, {
        let reported = Arc::clone(&reported);
        move |event| {
            if let SdkEvent::ExperimentEvaluated {
                experiment_name: "dice",
                group_name,
                ..
            } = event
            {
                reported
                    .lock()
                    .unwrap()
                    .push(group_name.unwrap().to_owned());
            }
        }
    });

    let mut successful_cold_reads = 0;
    for (parent, blob) in cases {
        let value = if asynchronous {
            sdk.get_dynamic_config_async(&StatsigUser::with_user_id("cmab"), &parent)
                .await
        } else {
            let sdk = Arc::clone(&sdk);
            tokio::task::spawn_blocking(move || {
                sdk.get_dynamic_config(&StatsigUser::with_user_id("cmab"), &parent)
            })
            .await
            .unwrap()
        };
        let groups = std::mem::take(&mut *reported.lock().unwrap());
        if value.details.is_blob_unavailable() {
            // A busy CI host may exhaust the fixed 30ms sync budget. Such calls
            // do not complete the retry whose assignment this test exercises.
            assert!(!asynchronous, "async read unexpectedly unavailable");
            assert!(
                groups.is_empty(),
                "incomplete attempts must not report a group"
            );
            continue;
        }
        let fetched_a = blob.requests(&server).await != 0;
        if fetched_a {
            successful_cold_reads += 1;
        }
        let expected = if fetched_a { "A" } else { "B" };
        assert_eq!(
            value.value.get("branch"),
            Some(&Value::from(expected)),
            "hydration must not redraw a different branch after fetching A"
        );
        assert_eq!(
            groups,
            [expected],
            "report only the final, preserved assignment"
        );
    }
    assert!(
        successful_cold_reads >= 16,
        "too few completed cold reads to exercise replay"
    );
    sdk.shutdown().await.unwrap();
}
