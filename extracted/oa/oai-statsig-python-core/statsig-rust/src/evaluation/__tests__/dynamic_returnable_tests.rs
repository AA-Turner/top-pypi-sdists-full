use crate::{evaluation::dynamic_returnable::DynamicReturnable, interned_values::InternedStore};
use serial_test::serial;
use std::collections::HashMap;

#[test]
fn archived_object_equality_rejects_extra_owned_keys() {
    use crate::evaluation::{dynamic_returnable::DynamicReturnableValue, rkyv_value::RkyvValue};
    use rkyv::rancor::Error;

    let mut values = HashMap::from([("a".to_owned(), RkyvValue::Bool(true))]);
    let bytes = Box::leak(Box::new(rkyv::to_bytes::<Error>(&values).unwrap()));
    let archived = DynamicReturnableValue::JsonArchived(rkyv::access::<_, Error>(bytes).unwrap());
    assert_eq!(
        archived,
        DynamicReturnableValue::JsonPointer(values.clone().into())
    );

    values.insert("b".to_owned(), RkyvValue::Null);
    let owned = DynamicReturnableValue::JsonPointer(values.into());
    assert_ne!(archived, owned);
    assert_ne!(owned, archived);
}

#[test]
#[serial]
fn test_jsonify_object_two_ways() {
    let raw = r#"{"test":{"key":"value"}}"#;

    let deserialized: HashMap<String, DynamicReturnable> = serde_json::from_str(raw).unwrap();
    let serialized = serde_json::to_string(&deserialized).unwrap();

    assert_eq!(raw, serialized);
}

#[test]
#[serial]
fn test_jsonify_bool_two_ways() {
    let raw = r#"{"test":true}"#;

    let deserialized: HashMap<String, DynamicReturnable> = serde_json::from_str(raw).unwrap();
    let serialized = serde_json::to_string(&deserialized).unwrap();

    assert_eq!(raw, serialized);
}

#[test]
#[serial]
fn test_memoization_from_json_object() {
    let raw = r#"{"once":{"key":"value"},"twice":{"key":"value"}}"#;

    let deserialized: HashMap<String, DynamicReturnable> = serde_json::from_str(raw).unwrap();

    assert_eq!(get_memo_len(), 1);

    drop(deserialized);

    assert_eq!(get_memo_len(), 0);
}

#[test]
#[serial]
fn test_memoization_from_json_bool() {
    let raw = r#"{"once":true,"twice":true}"#;

    let deserialized: HashMap<String, DynamicReturnable> = serde_json::from_str(raw).unwrap();
    let value = deserialized.get("once").unwrap();
    assert_eq!(value.get_bool(), Some(true));

    assert_eq!(get_memo_len(), 0, "Bools are not memoized");
}

#[test]
#[serial]
fn test_stable_hash_ignores_object_order() {
    let first = serde_json::from_str::<DynamicReturnable>(
        r#"{"first":1,"nested":{"alpha":true,"beta":false}}"#,
    )
    .unwrap();
    let second = serde_json::from_str::<DynamicReturnable>(
        r#"{"nested":{"beta":false,"alpha":true},"first":1}"#,
    )
    .unwrap();

    assert_eq!(first.get_stable_hash(), second.get_stable_hash());
}

#[test]
#[serial]
fn test_stable_hash_preserves_array_order() {
    let first = serde_json::from_str::<DynamicReturnable>(r#"{"values":[1,2]}"#).unwrap();
    let second = serde_json::from_str::<DynamicReturnable>(r#"{"values":[2,1]}"#).unwrap();

    assert_ne!(first.get_stable_hash(), second.get_stable_hash());
}

fn get_memo_len() -> usize {
    InternedStore::get_memoized_len().1
}
