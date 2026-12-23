use super::*;
use crate::event_logging_adapter::EventLoggingAdapter;
use crate::log_event_payload::LogEventRequest;
use crate::{StatsigErr, StatsigUser};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{method, path},
};

#[derive(Default)]
struct Events(Mutex<Vec<Value>>);

#[async_trait::async_trait]
impl EventLoggingAdapter for Events {
    async fn start(&self, _: &Arc<StatsigRuntime>) -> Result<(), StatsigErr> {
        Ok(())
    }
    async fn log_events(&self, request: LogEventRequest) -> Result<bool, StatsigErr> {
        self.0
            .lock()
            .extend(request.payload.events.as_array().unwrap().iter().cloned());
        Ok(true)
    }
    async fn shutdown(&self) -> Result<(), StatsigErr> {
        Ok(())
    }
    fn should_schedule_background_flush(&self) -> bool {
        false
    }
}

#[tokio::test]
async fn sync_hydration_checks_unversioned_list_identity() {
    for change in [
        "unchanged",
        "unrelated",
        "recreated",
        "local_then_remote",
        "expired",
    ] {
        check_hydration(false, change).await;
    }
}

#[tokio::test]
async fn async_hydration_checks_unversioned_list_identity() {
    for change in [
        "unchanged",
        "unrelated",
        "recreated",
        "local_then_remote",
        "expired",
    ] {
        check_hydration(true, change).await;
    }
}

#[tokio::test]
async fn sync_hydration_invalidates_unversioned_creation_time_change() {
    check_hydration(false, "creation_time").await;
}

#[tokio::test]
async fn async_hydration_invalidates_unversioned_creation_time_change() {
    check_hydration(true, "creation_time").await;
}

#[tokio::test]
async fn sync_hydration_invalidates_unversioned_size_change() {
    check_hydration(false, "size").await;
}

#[tokio::test]
async fn async_hydration_invalidates_unversioned_size_change() {
    check_hydration(true, "size").await;
}

async fn check_hydration(asynchronous: bool, change: &'static str) {
    let server = MockServer::start().await;
    let body = br#"{"member":true,"source":"delegate"}"#.to_vec();
    let sha = Sha256::digest(&body)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    let blob_path = format!("/v1/dynamic_config_value/{sha}");
    let specs = json!({
        "time":1, "has_updates":true, "feature_gates":{}, "layer_configs":{},
        "experiment_to_layer":{},
        "condition_map":{"member":{"type":"unit_id", "operator":"in_segment_list", "targetValue":"members", "idType":"userID"}},
        "dynamic_configs":{
            "parent":{"type":"dynamic_config", "entity":"dynamic_config", "enabled":true,
                "salt":"parent", "idType":"userID", "version":1, "defaultValue":{"member":false},
                "rules":[{"name":"member", "id":"member-only", "salt":"member", "idType":"userID",
                    "conditions":["member"], "passPercentage":100, "configDelegate":"delegate", "returnValue":{"member":true}}]},
            "delegate":{"type":"dynamic_config", "entity":"dynamic_config", "enabled":true,
                "salt":"delegate", "idType":"userID", "version":1, "rules":[], "loadMode":"lazy",
                "defaultValue":{"value":blob_path}, "remoteConfigMetadata":{"sha256":sha,
                    "byteLength":body.len(), "contentType":"application/json", "compression":"none"}}
        }
    });
    let row = json!({"name":"members", "lookupMode":"remote", "creationTime":1,
        "size":10, "url":format!("{}/unused", server.uri())});
    let manifest = json!({"members":row, "unrelated":row});
    Mock::given(path("/specs"))
        .respond_with(ResponseTemplate::new(200).set_body_json(&specs))
        .mount(&server)
        .await;
    Mock::given(path("/v1/get_id_lists"))
        .respond_with(ResponseTemplate::new(200).set_body_json(&manifest))
        .mount(&server)
        .await;
    let included = Arc::new(AtomicBool::new(true));
    Mock::given(method("POST"))
        .and(path("/v1/id_list_membership"))
        .respond_with({
            let included = Arc::clone(&included);
            move |_: &wiremock::Request| {
                ResponseTemplate::new(200)
                    .set_body_json(json!({"is_member":included.load(Ordering::Acquire)}))
            }
        })
        .mount(&server)
        .await;
    let events = Arc::new(Events::default());
    let sdk = Statsig::new(
        "secret-list-identity",
        Some(Arc::new(StatsigOptions {
            specs_url: Some(format!("{}/specs", server.uri())),
            id_lists_url: Some(format!("{}/v1/get_id_lists", server.uri())),
            remote_config_value_source_url: Some(format!("{}/specs", server.uri())),
            experimental_flags: Some(["remote_id_lists".into()].into()),
            enable_lazy_load_dc_to_lazy_load: Some(true),
            event_logging_adapter: Some(events.clone()),
            disable_disk_access: Some(true),
            disable_country_lookup: Some(true),
            disable_remote_telemetry: Some(true),
            ..Default::default()
        })),
    );
    sdk.initialize().await.unwrap();
    let resolver = Arc::clone(sdk.remote_id_list_resolver.as_ref().unwrap());
    Mock::given(method("GET"))
        .and(path(&blob_path))
        .respond_with(move |_: &wiremock::Request| {
            // The selected member rule has already returned true. Publish the
            // manifest change before completing its cold delegate's response.
            let mut surviving = manifest.clone();
            match change {
                "creation_time" => surviving["members"]["creationTime"] = json!(2),
                "size" => surviving["members"]["size"] = json!(11),
                "unrelated" => {
                    surviving.as_object_mut().unwrap().remove("unrelated");
                }
                "recreated" => resolver.observe_manifest_poll(Some(&Default::default()), None),
                "local_then_remote" => {
                    let mut local = manifest.clone();
                    local["members"]["lookupMode"] = json!("local");
                    resolver
                        .observe_manifest_poll(Some(&serde_json::from_value(local).unwrap()), None);
                }
                "expired" => resolver.revisions.expire(),
                _ => {}
            }
            resolver.observe_manifest_poll(Some(&serde_json::from_value(surviving).unwrap()), None);
            included.store(false, Ordering::Release);
            ResponseTemplate::new(200)
                .insert_header("content-type", "application/json")
                .set_body_bytes(body.clone())
        })
        .expect(1)
        .mount(&server)
        .await;
    let user = StatsigUser::with_user_id("member");
    let first = if asynchronous {
        sdk.get_dynamic_config_async(&user, "parent").await
    } else {
        sdk.get_dynamic_config(&user, "parent")
    };
    let survives = matches!(change, "unchanged" | "unrelated");
    assert_eq!(
        first.value["member"],
        json!(survives),
        "{asynchronous} {change}: {:?}",
        first.details
    );
    sdk.flush_events().await;
    let exposures = events
        .0
        .lock()
        .iter()
        .filter(|event| event["eventName"] == "statsig::config_exposure")
        .cloned()
        .collect::<Vec<_>>();
    assert_eq!(exposures.len(), 1);
    if !survives {
        assert_ne!(exposures[0]["metadata"]["ruleID"], "member-only");
        assert_ne!(first.rule_id, "member-only");
    }
    // The answer is never reusable by the next getter, even if its identity survived.
    let next = sdk.get_dynamic_config_async(&user, "parent").await;
    assert_eq!(next.value["member"], json!(false));
    sdk.shutdown().await.unwrap();
}
