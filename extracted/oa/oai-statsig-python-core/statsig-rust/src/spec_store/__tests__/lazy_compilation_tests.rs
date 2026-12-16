use super::*;
use crate::{StatsigRuntime, sdk_event_emitter::SdkEventEmitter, spec_store::SpecStoreData};

#[test]
fn lazy_refresh_retires_compiled_source_after_the_last_reader() {
    let mut store = SpecStore::new(
        "test-lazy-refresh",
        "test".into(),
        StatsigRuntime::get_runtime(),
        Arc::new(SdkEventEmitter::default()),
        None,
    );
    store.compile_evaluation = true;
    let name = InternedString::from_str_ref("config");
    let make = |version| {
        serde_json::json!({
            "type":"dynamic_config", "entity":"dynamic_config", "salt":"s", "enabled":true,
            "version":version, "idType":"userID", "rules":[], "defaultValue":{"a":version}
        })
    };
    let resolved = |v| ResolvedConfig {
        pointer: SpecPointer::from_spec(serde_json::from_value(make(v)).unwrap()),
        verified: Arc::default(),
    };
    let slot = DeferredConfig::from_json(&make(2).to_string()).unwrap();
    assert!(
        slot.fallback
            .set((resolved(1), ConditionMap::default()))
            .is_ok()
    );
    assert!(slot.resolved.set(resolved(2)).is_ok());
    let mut values = SpecsResponseFull::default();
    values
        .dynamic_configs
        .insert(name.clone(), SpecPointer::from_deferred(slot));
    let snapshot = Arc::new(values);
    let weak = Arc::downgrade(&snapshot);
    store.publish_data(SpecStoreData {
        snapshot,
        ..Default::default()
    });
    let reader = store.load_data();
    assert!(Arc::ptr_eq(
        reader.compiled.as_ref().unwrap().source(),
        &reader.snapshot
    ));
    let old = reader.snapshot.dynamic_configs.get(&name).unwrap();
    assert!(
        store
            .publish_refreshed_dynamic_config(&name, old.deferred().unwrap())
            .unwrap()
    );
    let current = store.load_data();
    assert!(Arc::ptr_eq(
        current.compiled.as_ref().unwrap().source(),
        &current.snapshot
    ));
    assert_eq!(old.evaluation_view().0.version(), Some(1));
    assert_eq!(
        current
            .snapshot
            .dynamic_configs
            .get(&name)
            .unwrap()
            .evaluation_view()
            .0
            .version(),
        Some(2)
    );
    drop(reader);
    assert!(weak.upgrade().is_none());
}
