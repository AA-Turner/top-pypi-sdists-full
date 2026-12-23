use std::sync::Arc;

use super::{Condition, InternedString};

fn decode(wire: &str) -> Condition {
    serde_json::from_str(wire).unwrap()
}

#[test]
fn condition_wire_fields_keep_their_names_order_and_nulls() {
    for wire in [
        r#"{"type":"public","targetValue":null,"operator":null,"field":null,"additionalValues":null,"idType":"userID","checksum":null}"#,
        r#"{"type":"user_field","targetValue":"CA","operator":"eq","field":"country","additionalValues":{},"idType":"userID","checksum":"1234"}"#,
        r#"{"type":"user_bucket","targetValue":null,"operator":"lt","field":null,"additionalValues":{"salt":"seed"},"idType":"stableID","checksum":"8"}"#,
    ] {
        assert_eq!(serde_json::to_string(&decode(wire)).unwrap(), wire);
    }
}

#[test]
fn known_pair_shares_metadata_across_different_operands_and_checksums() {
    let a = decode(
        r#"{"type":"user_field","operator":"eq","targetValue":"CA","field":"country","idType":"userID","checksum":"1"}"#,
    );
    let b = decode(
        r#"{"type":"user_field","operator":"eq","targetValue":"fr","field":"locale","idType":"stableID","checksum":"2"}"#,
    );
    assert!(Arc::ptr_eq(&a.metadata, &b.metadata));
    assert_ne!(a.target_value, b.target_value);
    assert_ne!(a.field, b.field);
    assert_ne!(a.id_type, b.id_type);
    assert_ne!(a.checksum, b.checksum);

    let other_op = decode(r#"{"type":"user_field","operator":"neq","idType":"userID"}"#);
    let other_type = decode(r#"{"type":"unit_id","operator":"eq","idType":"userID"}"#);
    assert!(!Arc::ptr_eq(&a.metadata, &other_op.metadata));
    assert!(!Arc::ptr_eq(&a.metadata, &other_type.metadata));
}

#[test]
fn absent_and_empty_additional_values_use_distinct_entries() {
    let absent = decode(r#"{"type":"public","idType":"userID"}"#);
    let null =
        decode(r#"{"type":"public","operator":null,"additionalValues":null,"idType":"userID"}"#);
    let empty_wire = r#"{"type":"public","additionalValues":{},"idType":"userID"}"#;
    let mut empty = decode(empty_wire);
    assert!(Arc::ptr_eq(&absent.metadata, &null.metadata));
    let original = decode(empty_wire);
    assert!(Arc::ptr_eq(&empty.metadata, &original.metadata));
    assert!(!Arc::ptr_eq(&absent.metadata, &empty.metadata));
    assert!(absent.additional_values.is_none());
    assert!(!absent.has_same_targeting(&empty));

    empty.additional_values = None;
    assert!(empty.has_same_targeting(&absent));
    assert!(original.additional_values.as_ref().unwrap().is_empty());
    assert!(Arc::ptr_eq(
        &original.metadata,
        &decode(empty_wire).metadata
    ));
}

#[test]
fn unknown_names_keep_their_spelling_and_are_not_cached() {
    for wire in [
        r#"{"type":"user_field","operator":"future_OP","idType":"userID"}"#,
        r#"{"type":"user_field","operator":"","idType":"userID"}"#,
        r#"{"type":"future_Type","operator":"eq","idType":"userID"}"#,
    ] {
        let condition = decode(wire);
        let original: serde_json::Value = serde_json::from_str(wire).unwrap();
        let encoded = serde_json::to_value(&condition).unwrap();
        assert_eq!(encoded["type"], original["type"]);
        assert_eq!(encoded["operator"], original["operator"]);
        let weak = Arc::downgrade(&condition.metadata);
        drop(condition);
        assert!(weak.upgrade().is_none());
    }
}

#[test]
fn bucket_salts_are_isolated_across_decodes_and_clones() {
    let wire = r#"{"type":"user_bucket","operator":"lt","additionalValues":{"salt":"one"},"idType":"userID"}"#;
    let original = decode(wire);
    let other = decode(&wire.replace("one", "two"));
    assert!(!Arc::ptr_eq(&original.metadata, &other.metadata));
    assert!(!original.has_same_targeting(&other));

    let mut changed = original.clone();
    assert!(Arc::ptr_eq(&original.metadata, &changed.metadata));
    changed.additional_values.as_mut().unwrap().insert(
        InternedString::from_str_ref("salt"),
        InternedString::from_str_ref("two"),
    );
    assert!(!Arc::ptr_eq(&original.metadata, &changed.metadata));
    assert_eq!(changed, other);
    assert_eq!(original, decode(wire));
    let weak = Arc::downgrade(&original.metadata);
    drop(original);
    assert!(weak.upgrade().is_none());
}
