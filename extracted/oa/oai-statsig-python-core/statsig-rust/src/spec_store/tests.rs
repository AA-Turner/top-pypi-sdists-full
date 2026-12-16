use super::*;
use crate::evaluation::dynamic_value::DynamicValue;

fn store_with_emitter(emitter: Arc<SdkEventEmitter>) -> SpecStore {
    SpecStore::new(
        "sdk-config-events",
        "sdk-config-events".into(),
        StatsigRuntime::get_runtime(),
        emitter,
        None,
    )
}

#[test]
fn omitted_sdk_configs_revoke_the_last_populated_event_only_on_a_full_update() {
    let events = Arc::new(Mutex::new(Vec::new()));
    let received = Arc::clone(&events);
    let emitter = Arc::new(SdkEventEmitter::default());
    emitter.subscribe_internal(SdkEvent::INTERNAL_SDK_CONFIGS_UPDATED, move |event| {
        if let SdkEvent::InternalSdkConfigsUpdated { sdk_configs } = event {
            received.lock().push(sdk_configs.len());
        }
        true
    });
    let store = store_with_emitter(emitter);
    let emit = |sdk_configs, is_delta| {
        let specs = Arc::new(SpecsResponseFull {
            sdk_configs,
            ..Default::default()
        });
        store.pending_events.lock().stage_controls(&specs, is_delta);
        store.emit_pending_events();
        std::mem::take(&mut *events.lock())
    };

    assert!(emit(None, false).is_empty());
    let populated = HashMap::from([("setting".into(), DynamicValue::from(true))]);
    assert_eq!(emit(Some(populated), false), [1]);
    assert!(emit(None, true).is_empty());
    assert_eq!(emit(None, false), [0]);
    assert!(emit(None, false).is_empty());
    assert_eq!(emit(Some(HashMap::new()), true), [0]);
    assert!(emit(None, false).is_empty());
}

#[test]
fn pending_partial_updates_keep_the_last_complete_specs_and_only_wire_controls() {
    let emitter = Arc::new(SdkEventEmitter::default());
    let results = Arc::new(Mutex::new(Vec::new()));
    let received = Arc::clone(&results);
    emitter.subscribe(SdkEvent::ALL, move |event| match event {
        SdkEvent::SpecsUpdated { values, .. } => received.lock().push(values.time),
        SdkEvent::InternalSdkConfigsUpdated { sdk_configs } => {
            received
                .lock()
                .push(sdk_configs["setting"].int_value.unwrap() as u64);
        }
        _ => {}
    });
    let store = store_with_emitter(emitter);
    let mut events = store.pending_events.lock();
    let initial = SpecStoreData::default();
    events.stage_mmap_bootstrap(&initial);
    let complete = SpecUpdateNotification {
        source: SpecsSource::Network,
        source_api: None,
        values: Arc::new(SpecsResponseFull {
            time: 10,
            ..Default::default()
        }),
    };
    events.stage(
        &complete,
        SpecUpdateOrigin::Response { is_delta: false },
        true,
    );

    for (time, origin) in [
        (20, SpecUpdateOrigin::Response { is_delta: true }),
        (30, SpecUpdateOrigin::BlobRepair),
    ] {
        let notification = SpecUpdateNotification {
            source: SpecsSource::Network,
            source_api: None,
            values: Arc::new(SpecsResponseFull {
                time,
                sdk_configs: Some(HashMap::from([(
                    "setting".into(),
                    DynamicValue::from_i64(time as i64),
                )])),
                ..Default::default()
            }),
        };
        events.stage(&notification, origin, false);
    }
    drop(events);
    store.emit_pending_events();
    assert_eq!(*results.lock(), [10, 20]);
}
