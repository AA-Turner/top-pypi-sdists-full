#![cfg(all(feature = "testing", not(feature = "custom_network_provider")))]

mod utils;

use serde_json::{Value, json};
use statsig_rust::{OPS_STATS, ObservabilityClient, Statsig, StatsigUser};
use std::{
    collections::{HashMap, HashSet},
    sync::{Arc, Condvar, Mutex},
    time::Duration,
};
use utils::{
    lazy_dynamic_configs::{Blob, CONFIG_NAME, SDK_KEY, dcs, mount_dcs, options_for},
    mock_observability_client::MockObservabilityClient,
};
use wiremock::{
    Mock, MockServer, Request, ResponseTemplate,
    matchers::{method, path},
};

const METRIC: &str = "statsig.sdk.lazy_dynamic_config_load.get_dynamic_config_async_ms";
const ENABLE: &str = "enable_lazy_dynamic_config_load_timings";
const DISABLE: &str = "disable_lazy_dynamic_config_load_timings";
const HELD_WAIT: Duration = Duration::from_millis(40);

type Sample = (f64, HashMap<String, String>);

fn sdk_with_metrics(
    server: &MockServer,
    lazy: bool,
    flags: Option<&[&str]>,
) -> (Statsig, Arc<MockObservabilityClient>) {
    let observer = Arc::new(MockObservabilityClient::new());
    let observer_trait: Arc<dyn ObservabilityClient> = observer.clone();
    let mut options = options_for(server);
    let opts = Arc::make_mut(&mut options);
    opts.sdk_instance_id = Some(format!("async-getter-metrics-{}", uuid::Uuid::new_v4()));
    opts.enable_lazy_load_dc_to_lazy_load = Some(lazy);
    opts.experimental_flags = flags.map(|flags| {
        flags
            .iter()
            .map(|flag| (*flag).to_owned())
            .collect::<HashSet<_>>()
    });
    opts.observability_client = Some(Arc::downgrade(&observer_trait));
    (Statsig::new(SDK_KEY, Some(options)), observer)
}

fn inline_config(value: Value) -> Value {
    let mut config = Blob::new(value.clone()).config(Some("eager"), 1);
    config
        .as_object_mut()
        .unwrap()
        .remove("remoteConfigMetadata");
    config["defaultValue"] = value;
    config
}

// The barrier uses the same OpsStats queue as the getter. Once the observer sees
// it, all preceding samples (including accidental duplicates) have been delivered.
async fn samples(sdk: &Statsig, observer: &MockObservabilityClient) -> Vec<Sample> {
    let marker = format!("getter_metrics_test_barrier_{}", uuid::Uuid::new_v4());
    OPS_STATS
        .get_for_instance(sdk.options.sdk_instance_id.as_ref().unwrap())
        .log_event_request_uncompressed_body_size_bytes(0, marker.clone(), None);
    tokio::time::timeout(Duration::from_secs(5), async {
        loop {
            if observer
                .dist_calls
                .lock()
                .unwrap()
                .iter()
                .any(|(name, _, tags)| {
                    name == "statsig.sdk.log_event_request_uncompressed_body_size_bytes"
                        && tags.as_ref().and_then(|tags| tags.get("flush_type")) == Some(&marker)
                })
            {
                break;
            }
            tokio::time::sleep(Duration::from_millis(1)).await;
        }
    })
    .await
    .unwrap();
    observer
        .dist_calls
        .lock()
        .unwrap()
        .iter()
        .filter(|(name, _, _)| name == METRIC)
        .map(|(_, elapsed, tags)| (*elapsed, tags.clone().unwrap()))
        .collect()
}

fn assert_sample(sample: &Sample, mode: &str, path: &str, outcome: &str) {
    assert!(sample.0.is_finite() && sample.0 >= 0.0);
    assert_eq!(sample.1.get("mode").map(String::as_str), Some(mode));
    assert_eq!(sample.1.get("path").map(String::as_str), Some(path));
    assert_eq!(sample.1.get("outcome").map(String::as_str), Some(outcome));
    assert!(sample.1.contains_key("sdk_type"));
    assert!(sample.1.contains_key("sdk_version"));
    assert_eq!(sample.1.len(), 5, "getter tags must remain bounded");
}

struct ResponseGate(Arc<(Mutex<bool>, Condvar)>);

impl ResponseGate {
    fn new() -> Self {
        Self(Arc::new((Mutex::new(false), Condvar::new())))
    }

    async fn mount(&self, blob: &Blob, server: &MockServer) {
        let gate = Arc::clone(&self.0);
        let body = blob.body.clone();
        Mock::given(method("GET"))
            .and(path(blob.path.clone()))
            .respond_with(move |_: &Request| {
                let (released, changed) = gate.as_ref();
                let (_released, timeout) = changed
                    .wait_timeout_while(released.lock().unwrap(), Duration::from_secs(5), |open| {
                        !*open
                    })
                    .unwrap();
                assert!(!timeout.timed_out(), "test did not release the response");
                ResponseTemplate::new(200)
                    .insert_header("content-type", "application/json")
                    .set_body_bytes(body.clone())
            })
            .mount(server)
            .await;
    }

    fn release(&self) {
        *self.0.0.lock().unwrap() = true;
        self.0.1.notify_all();
    }
}

impl Drop for ResponseGate {
    fn drop(&mut self) {
        self.release();
    }
}

#[tokio::test]
async fn shared_cold_getters_emit_once_each_and_ready_success_is_suppressed() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({}));
    let gate = ResponseGate::new();
    gate.mount(&blob, &server).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let (sdk, observer) = sdk_with_metrics(&server, true, None);
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("shared-cold");
    let mut first = Box::pin(sdk.get_dynamic_config_async(&user, CONFIG_NAME));
    let mut second =
        Box::pin(sdk.get_dynamic_config_with_options_async(&user, CONFIG_NAME, Default::default()));
    assert!(futures::poll!(first.as_mut()).is_pending());
    assert!(futures::poll!(second.as_mut()).is_pending());
    tokio::time::sleep(HELD_WAIT).await;
    gate.release();
    let (first, second) = tokio::join!(first, second);
    assert!(first.value.is_empty() && second.value.is_empty());
    assert!(first.details.reason.ends_with(":Recognized"));
    let warm = sdk.get_dynamic_config_async(&user, CONFIG_NAME).await;
    assert_eq!(warm.value, first.value);
    let observed = samples(&sdk, &observer).await;
    assert_eq!(observed.len(), 2);
    for sample in &observed {
        assert_sample(sample, "lazy", "waited", "success");
        assert!(sample.0 >= HELD_WAIT.as_secs_f64() * 1000.0);
    }
    assert_eq!(blob.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn explicit_disable_suppresses_getter_samples_even_with_enable_flag() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": true}));
    blob.mount(&server, Duration::ZERO).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let cases: &[Option<&[&str]>] = &[Some(&[DISABLE]), Some(&[ENABLE, DISABLE])];
    for &flags in cases {
        let (sdk, observer) = sdk_with_metrics(&server, true, flags);
        sdk.initialize().await.unwrap();
        let user = StatsigUser::with_user_id("disabled-timings");
        assert_eq!(
            sdk.get_dynamic_config_async(&user, CONFIG_NAME).await.value["answer"],
            true
        );
        sdk.get_dynamic_config_async(&user, "missing_config").await;
        #[cfg(feature = "ffi-support")]
        sdk.use_raw_dynamic_config_with_options_async(
            &user,
            "missing_config",
            Default::default(),
            |raw| {
                assert!(raw.details.reason.ends_with(":Unrecognized"));
            },
        )
        .await;
        assert!(
            samples(&sdk, &observer).await.is_empty(),
            "flags: {flags:?}"
        );
        sdk.shutdown().await.unwrap();
    }
}

#[tokio::test]
async fn eager_inline_success_does_not_emit_a_getter_sample() {
    let server = MockServer::builder().start().await;
    mount_dcs(&server, dcs([(CONFIG_NAME, inline_config(json!({})))], 1)).await;
    let (sdk, observer) = sdk_with_metrics(&server, false, None);
    sdk.initialize().await.unwrap();
    let value = sdk
        .get_dynamic_config_async(&StatsigUser::with_user_id("eager"), CONFIG_NAME)
        .await;
    assert!(value.value.is_empty());
    assert!(value.details.reason.ends_with(":Recognized"));
    assert!(samples(&sdk, &observer).await.is_empty());
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn unavailable_missing_and_uninitialized_results_are_not_successes() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "verified"}));
    Mock::given(method("GET"))
        .and(path(blob.path.clone()))
        .respond_with(
            ResponseTemplate::new(200)
                .insert_header("content-type", "application/json")
                .set_body_string("{}"),
        )
        .mount(&server)
        .await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let (sdk, observer) = sdk_with_metrics(&server, true, Some(&[ENABLE]));
    let user = StatsigUser::with_user_id("not-successful");
    sdk.get_dynamic_config_async(&user, CONFIG_NAME).await;
    sdk.initialize().await.unwrap();
    sdk.get_dynamic_config_async(&user, "missing_config").await;
    let failed = sdk.get_dynamic_config_async(&user, CONFIG_NAME).await;
    assert!(failed.details.is_blob_unavailable());
    let observed = samples(&sdk, &observer).await;
    assert_eq!(observed.len(), 3);
    assert_sample(&observed[0], "lazy", "ready", "uninitialized");
    assert_sample(&observed[1], "lazy", "ready", "unrecognized");
    assert_sample(&observed[2], "lazy", "waited", "unavailable");
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn selected_delegate_resolution_is_included_in_one_outer_getter_sample() {
    let server = MockServer::builder().start().await;
    let selected = Blob::new(json!({"answer": "delegate"}));
    let gate = ResponseGate::new();
    gate.mount(&selected, &server).await;
    let mut parent = inline_config(json!({"answer": "parent"}));
    parent["rules"] = json!([{
        "name": "delegate", "id": "delegate", "salt": "delegate", "idType": "userID",
        "passPercentage": 100, "conditions": [], "returnValue": {}, "configDelegate": "selected"
    }]);
    mount_dcs(
        &server,
        dcs(
            [
                (CONFIG_NAME, parent),
                ("selected", selected.config(Some("lazy"), 1)),
            ],
            1,
        ),
    )
    .await;
    let (sdk, observer) = sdk_with_metrics(&server, true, Some(&[ENABLE]));
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("delegated");
    let mut getter = Box::pin(sdk.get_dynamic_config_async(&user, CONFIG_NAME));
    assert!(futures::poll!(getter.as_mut()).is_pending());
    tokio::time::sleep(HELD_WAIT).await;
    gate.release();
    assert_eq!(getter.await.value["answer"], "delegate");
    let observed = samples(&sdk, &observer).await;
    assert_eq!(observed.len(), 1);
    assert_sample(&observed[0], "lazy", "waited", "success");
    assert!(observed[0].0 >= HELD_WAIT.as_secs_f64() * 1000.0);
    assert_eq!(selected.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn cancelled_getters_emit_once_and_leave_the_shared_job_running() {
    let server = MockServer::builder().start().await;
    let blob = Blob::new(json!({"answer": "survived"}));
    let gate = ResponseGate::new();
    gate.mount(&blob, &server).await;
    mount_dcs(
        &server,
        dcs([(CONFIG_NAME, blob.config(Some("lazy"), 1))], 1),
    )
    .await;
    let (sdk, observer) = sdk_with_metrics(&server, true, Some(&[ENABLE]));
    sdk.initialize().await.unwrap();
    let user = StatsigUser::with_user_id("cancelled");
    drop(sdk.get_dynamic_config_async(&user, CONFIG_NAME)); // Never polled: no invocation started.
    assert!(samples(&sdk, &observer).await.is_empty());
    let mut getter = Box::pin(sdk.get_dynamic_config_async(&user, CONFIG_NAME));
    assert!(futures::poll!(getter.as_mut()).is_pending());
    drop(getter);
    let observed = samples(&sdk, &observer).await;
    assert_eq!(observed.len(), 1);
    assert_sample(&observed[0], "lazy", "waited", "cancelled");
    gate.release();
    sdk.get_context()
        .spec_store
        .resolve_dynamic_config_for_testing(CONFIG_NAME)
        .await
        .unwrap();
    assert_eq!(blob.requests(&server).await, 1);
    assert_eq!(
        sdk.get_dynamic_config_async(&user, CONFIG_NAME).await.value["answer"],
        "survived"
    );
    let observed = samples(&sdk, &observer).await;
    assert_eq!(observed.len(), 1);
    assert_sample(&observed[0], "lazy", "waited", "cancelled");
    sdk.shutdown().await.unwrap();
}

#[tokio::test]
async fn whole_getter_duration_includes_waiting_for_job_admission() {
    let server = MockServer::builder().start().await;
    let names = [
        "one", "two", "three", "four", "five", "six", "seven", "eight",
    ];
    let gate = ResponseGate::new();
    let mut configs = Vec::new();
    for name in names {
        let blob = Blob::new(json!({"answer": name}));
        gate.mount(&blob, &server).await;
        configs.push((name, blob.config(Some("lazy"), 1)));
    }
    let queued_blob = Blob::new(json!({"answer": "queued"}));
    queued_blob.mount(&server, Duration::ZERO).await;
    configs.push((CONFIG_NAME, queued_blob.config(Some("lazy"), 1)));
    mount_dcs(&server, dcs(configs, 1)).await;
    let (sdk, observer) = sdk_with_metrics(&server, true, Some(&[ENABLE]));
    sdk.initialize().await.unwrap();
    let store = sdk.get_context().spec_store;
    let mut jobs = Vec::new();
    for name in names {
        let store = Arc::clone(&store);
        jobs.push(tokio::spawn(async move {
            store
                .resolve_dynamic_config_for_testing(name)
                .await
                .unwrap();
        }));
    }
    let started_jobs = || {
        observer
            .increment_calls
            .lock()
            .unwrap()
            .iter()
            .filter(|(name, _, tags)| {
                name == "statsig.sdk.lazy_dynamic_config.count"
                    && tags
                        .as_ref()
                        .and_then(|tags| tags.get("outcome"))
                        .is_some_and(|value| value == "job_started")
            })
            .count()
    };
    tokio::time::timeout(Duration::from_secs(5), async {
        loop {
            if started_jobs() == names.len() {
                break;
            }
            tokio::time::sleep(Duration::from_millis(1)).await;
        }
    })
    .await
    .unwrap();
    let user = StatsigUser::with_user_id("queued");
    let mut getter = Box::pin(sdk.get_dynamic_config_async(&user, CONFIG_NAME));
    assert!(futures::poll!(getter.as_mut()).is_pending());
    tokio::time::sleep(HELD_WAIT).await;
    // Flush telemetry before checking that the ninth load has not started.
    assert!(samples(&sdk, &observer).await.is_empty());
    assert_eq!(started_jobs(), names.len());
    gate.release();
    assert_eq!(getter.await.value["answer"], "queued");
    for job in jobs {
        job.await.unwrap();
    }
    let observed = samples(&sdk, &observer).await;
    assert_eq!(observed.len(), 1);
    assert_sample(&observed[0], "lazy", "waited", "success");
    assert!(observed[0].0 >= HELD_WAIT.as_secs_f64() * 1000.0);
    assert_eq!(queued_blob.requests(&server).await, 1);
    sdk.shutdown().await.unwrap();
}

#[cfg(feature = "ffi-support")]
#[tokio::test]
async fn raw_getters_time_cold_conversion_and_suppress_ready_success() {
    use statsig_rust::user::StatsigUserInternal;
    for lazy in [false, true] {
        let server = MockServer::builder().start().await;
        let blob = Blob::new(json!({"answer": "raw"}));
        let config = if lazy {
            blob.mount(&server, Duration::ZERO).await;
            blob.config(Some("lazy"), 1)
        } else {
            inline_config(json!({"answer": "raw"}))
        };
        mount_dcs(&server, dcs([(CONFIG_NAME, config)], 1)).await;
        let (sdk, observer) = sdk_with_metrics(&server, lazy, None);
        sdk.initialize().await.unwrap();
        let user = StatsigUser::with_user_id("raw");
        let callback = |raw: &statsig_rust::statsig_types_raw::DynamicConfigRaw<'_>| {
            std::thread::sleep(HELD_WAIT);
            raw.value.unwrap().get_json().unwrap()["answer"].clone()
        };
        let result = sdk
            .use_raw_dynamic_config_with_options_async(
                &user,
                CONFIG_NAME,
                Default::default(),
                callback,
            )
            .await;
        assert_eq!(result, "raw");
        let internal = StatsigUserInternal::new(&user, Some(&sdk));
        let result = sdk
            .use_raw_dynamic_config_with_options_for_internal_user_async(
                &internal,
                CONFIG_NAME,
                Default::default(),
                callback,
            )
            .await;
        assert_eq!(result, "raw");
        let observed = samples(&sdk, &observer).await;
        assert_eq!(observed.len(), usize::from(lazy));
        for sample in &observed {
            assert_sample(sample, "lazy", "waited", "success");
            assert!(sample.0 >= HELD_WAIT.as_secs_f64() * 1000.0);
        }
        assert_eq!(blob.requests(&server).await, usize::from(lazy));
        sdk.shutdown().await.unwrap();
    }
}
